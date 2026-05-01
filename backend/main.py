"""
ECG自动诊断系统 - 后端API
FastAPI服务器，提供信号处理、诊断和报告生成接口
支持格式：CSV/TXT、WFDB(.dat/.hea)、PTB-XL
"""
import os
import json
import uuid
import struct
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import numpy as np

from core.preprocessing import preprocess_pipeline, assess_signal_quality
from core.qrs_detection import pan_tompkins_detector, calculate_heart_rate, detect_abnormal_beats
from core.feature_extraction import (
    extract_time_domain_features,
    extract_hrv_features,
    extract_morphological_features,
)
from core.diagnosis import diagnose_ecg
from core.sample_data import get_sample_data, get_available_samples

# ============ App Setup ============
app = FastAPI(title="ECG自动诊断系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 内存存储（MVP阶段）
analysis_history = {}


# ============ Models ============
class SampleRequest(BaseModel):
    sample_type: str = "normal"


class AnalyzeRequest(BaseModel):
    signal: List[float]
    fs: int = 500
    powerline_freq: float = 50.0
    patient_name: Optional[str] = ""
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = ""
    lead_name: Optional[str] = ""


# ============ 文件格式解析 ============

def parse_csv_txt(content: bytes):
    """解析CSV/TXT文本格式"""
    text = content.decode("utf-8", errors="ignore")
    lines = text.strip().split("\n")

    signals = []
    fs = 500
    lead_names = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        # 跳过注释行
        if line.startswith("#"):
            # 尝试从注释中提取采样率
            if "sampling" in line.lower() or "fs" in line.lower():
                for part in line.split():
                    try:
                        val = float(part.replace(",", ""))
                        if 100 <= val <= 10000:
                            fs = int(val)
                    except ValueError:
                        pass
            continue
        if line.lower().startswith("time") or line.lower().startswith("sample"):
            # 可能是表头，尝试提取导联名
            parts = line.replace(",", "\t").split("\t")
            if len(parts) > 1:
                lead_names = [p.strip() for p in parts[1:] if p.strip()]
            continue

        parts = line.replace(",", "\t").split("\t")
        try:
            if len(parts) >= 2:
                # 多列：第一列是时间/序号，后面是各导联数据
                row = [float(p) for p in parts[1:] if p.strip()]
                signals.append(row)
            elif len(parts) == 1:
                signals.append([float(parts[0])])
        except ValueError:
            continue

    if not signals:
        raise HTTPException(status_code=400, detail="无法解析文件内容，请检查格式")

    # 判断是单导联还是多导联
    num_leads = len(signals[0])
    if num_leads == 1:
        flat_signal = [s[0] for s in signals]
        return {
            "leads": {"I": flat_signal},
            "lead_names": ["I"],
            "fs": fs,
            "num_leads": 1,
            "num_points": len(signals),
        }
    else:
        # 多导联：转置为 {导联名: [数据点]}
        leads = {}
        for li in range(num_leads):
            name = lead_names[li] if li < len(lead_names) else f"Lead_{li+1}"
            leads[name] = [row[li] for row in signals]
        return {
            "leads": leads,
            "lead_names": list(leads.keys()),
            "fs": fs,
            "num_leads": num_leads,
            "num_points": len(signals),
        }


def parse_wfdb(dat_bytes: bytes, hea_text: str, filename_base: str):
    """
    解析WFDB格式 (.dat + .hea)
    PTB-XL使用此格式
    .hea头文件格式（WFDB标准）：
    第1行: record_name num_channels sampling_freq num_samples [duration ...]
    第2行起: sig_name file_name fmt gain baseline units adc_resolution ...
    """
    lines = hea_text.strip().split("\n")
    if not lines:
        raise HTTPException(status_code=400, detail="hea文件为空")

    # 解析第1行：记录头
    header = lines[0].strip().split()
    if len(header) < 3:
        raise HTTPException(status_code=400, detail="hea文件格式错误：第1行缺少必要字段")
    num_leads = int(header[1])
    fs = int(float(header[2]))

    # 解析各导联信息（第2行起）
    lead_info = []
    for i in range(1, min(num_leads + 1, len(lines))):
        parts = lines[i].strip().split()
        if len(parts) < 6:
            continue
        # 解析gain字段，可能格式如 "200/mV" 或 "1000" 或 "200.0"
        gain_str = parts[2]
        try:
            if "/" in gain_str:
                gain = float(gain_str.split("/")[0])
            else:
                gain = float(gain_str)
        except (ValueError, IndexError):
            gain = 1.0
        if gain == 0:
            gain = 1.0

        # 解析baseline
        try:
            baseline_str = parts[3]
            if baseline_str.startswith("("):
                baseline = 0
            else:
                baseline = int(float(baseline_str))
        except (ValueError, IndexError):
            baseline = 0

        lead_info.append({
            "name": parts[0],
            "gain": gain,
            "baseline": baseline,
        })

    # 解析.dat二进制数据（16-bit有符号整数，交错存储）
    bytes_per_sample = 2
    total_samples = len(dat_bytes) // (bytes_per_sample * num_leads)

    if total_samples == 0:
        raise HTTPException(status_code=400, detail="dat文件数据为空")

    raw_data = np.frombuffer(dat_bytes, dtype=np.int16)
    if raw_data.size < num_leads:
        raise HTTPException(status_code=400, detail=f"dat文件数据不足：需要至少{num_leads}个采样点")
    raw_data = raw_data.reshape(total_samples, num_leads)

    # 转换为实际电压值（mV）
    leads = {}
    lead_names = []
    for li in range(num_leads):
        info = lead_info[li] if li < len(lead_info) else {"name": f"Lead_{li+1}", "gain": 1.0, "baseline": 0}
        gain = info["gain"]
        lead_signal = (raw_data[:, li].astype(float) - info["baseline"]) / gain
        leads[info["name"]] = lead_signal.tolist()
        lead_names.append(info["name"])

    return {
        "leads": leads,
        "lead_names": lead_names,
        "fs": fs,
        "num_leads": num_leads,
        "num_points": total_samples,
        "duration": round(total_samples / fs, 2),
    }


def parse_wfdb_with_library(dat_path: str, hea_path: str):
    """使用wfdb库解析（备用方案）"""
    import wfdb
    record = wfdb.rdrecord(hea_path.replace(".hea", ""))
    fs = record.fs
    signal = record.p_signal  # shape: (samples, leads)
    lead_names = record.sig_name

    leads = {}
    for i, name in enumerate(lead_names):
        leads[name] = signal[:, i].tolist()

    return {
        "leads": leads,
        "lead_names": lead_names,
        "fs": fs,
        "num_leads": len(lead_names),
        "num_points": signal.shape[0],
        "duration": round(signal.shape[0] / fs, 2),
    }


# ============ Routes ============
@app.get("/")
def root():
    return {"message": "ECG自动诊断系统 API v1.0", "status": "running", "status_check": True}


@app.get("/api/health")
def health_check():
    """健康检查，前端用来判断后端是否在线"""
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/samples")
def list_samples():
    """获取可用的示例ECG数据"""
    return {"samples": get_available_samples()}


@app.post("/api/samples/generate")
def generate_sample(req: SampleRequest):
    """生成指定类型的示例ECG数据"""
    data = get_sample_data(req.sample_type)
    step = max(1, len(data["signal"]) // 2000)
    return {
        "time": data["time"][::step],
        "signal": data["signal"][::step],
        "fs": data["fs"],
        "type": data["type"],
        "name": data["name"],
        "description": data["description"],
        "duration": round(data["duration"], 2),
        "num_points": len(data["signal"]),
        "returned_points": len(data["signal"][::step]),
        "downsample_factor": step,
    }


@app.post("/api/upload")
async def upload_ecg(
    file: UploadFile = File(...),
    dat_file: Optional[UploadFile] = File(None),
):
    """
    上传ECG数据文件
    支持格式：
    - CSV/TXT：每行一个或多个数据点，逗号/制表符分隔
    - WFDB：同时上传.dat和.hea文件（PTB-XL格式）
    """
    try:
        filename = file.filename.lower()
        content = await file.read()

        # 判断文件类型
        if filename.endswith(".hea"):
            # WFDB header文件 - 保存到临时目录再解析
            hea_text = content.decode("utf-8", errors="ignore")
            if dat_file:
                dat_content = await dat_file.read()
                # 保存到临时目录供wfdb库读取
                tmpdir = tempfile.mkdtemp()
                try:
                    base_name = file.filename.replace(".hea", "")
                    hea_path = os.path.join(tmpdir, base_name + ".hea")
                    dat_path = os.path.join(tmpdir, base_name + ".dat")
                    with open(hea_path, "w", encoding="utf-8") as f:
                        f.write(hea_text)
                    with open(dat_path, "wb") as f:
                        f.write(dat_content)
                    try:
                        result = parse_wfdb_with_library(dat_path, hea_path)
                    except Exception as e:
                        result = parse_wfdb(dat_content, hea_text, filename)
                finally:
                    import shutil
                    shutil.rmtree(tmpdir, ignore_errors=True)
            else:
                raise HTTPException(status_code=400, detail="WFDB格式需要同时上传.dat文件")
            return result

        elif filename.endswith(".dat"):
            # 单独上传.dat文件 - 尝试解析为16-bit整数
            raw_data = np.frombuffer(content, dtype=np.int16)
            if len(raw_data) == 0:
                raise HTTPException(status_code=400, detail="dat文件为空")
            # 尝试12导联（PTB-XL标准）
            if len(raw_data) % 12 == 0:
                num_leads = 12
            elif len(raw_data) % 8 == 0:
                num_leads = 8
            elif len(raw_data) % 6 == 0:
                num_leads = 6
            else:
                num_leads = 1

            total_samples = len(raw_data) // num_leads
            raw_reshaped = raw_data.reshape(total_samples, num_leads)

            leads = {}
            lead_names = []
            standard_names_12 = ["I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"]
            for li in range(num_leads):
                name = standard_names_12[li] if li < len(standard_names_12) else f"Lead_{li+1}"
                leads[name] = raw_reshaped[:, li].astype(float).tolist()
                lead_names.append(name)

            return {
                "leads": leads,
                "lead_names": lead_names,
                "fs": 500,
                "num_leads": num_leads,
                "num_points": total_samples,
                "duration": round(total_samples / 500, 2),
                "warning": "未提供.hea头文件，使用默认采样率500Hz和增益参数",
            }

        elif filename.endswith(".csv") or filename.endswith(".txt") or filename.endswith(".tsv"):
            # 文本格式
            result = parse_csv_txt(content)
            return result

        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {filename}。支持: .csv .txt .tsv .dat .hea"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")


@app.post("/api/analyze")
def analyze_ecg(req: AnalyzeRequest):
    """
    完整ECG分析：预处理 → QRS检测 → 特征提取 → 诊断
    """
    signal = np.array(req.signal)
    analysis_id = str(uuid.uuid4())[:8]

    # 1. 预处理
    preprocessing_result = preprocess_pipeline(signal, fs=req.fs, powerline_freq=req.powerline_freq)
    processed_signal = np.array(preprocessing_result["processed_signal"])

    # 2. QRS检测
    r_peaks = pan_tompkins_detector(processed_signal, fs=req.fs)

    # 3. 心率计算
    hr_info = calculate_heart_rate(r_peaks, fs=req.fs)

    # 4. 异常心搏检测
    beat_abnormalities = detect_abnormal_beats(processed_signal, r_peaks, fs=req.fs)

    # 5. 特征提取
    time_features = extract_time_domain_features(processed_signal, r_peaks, fs=req.fs)
    hrv_features = extract_hrv_features(time_features.get("rr_intervals", []))
    morph_features = extract_morphological_features(processed_signal, r_peaks, fs=req.fs)

    # 合并所有特征
    all_features = {**time_features, **hrv_features, **morph_features}

    # 6. 诊断
    diagnosis_result = diagnose_ecg(all_features, r_peaks, processed_signal, fs=req.fs)

    # 降采样信号用于前端显示
    step = max(1, len(req.signal) // 2000)

    # 7. 异常心搏在下采样后的位置映射
    abnormal_beats_display = []
    for ab in beat_abnormalities:
        mapped_idx = ab["index"] // step
        if 0 <= mapped_idx < len(req.signal):
            abnormal_beats_display.append({
                "index": mapped_idx,
                "type": ab["type"],
                "confidence": ab.get("confidence", 0),
                "description": ab.get("description", ""),
            })

    # 8. R波峰值在下采样后的位置映射
    r_peaks_display = [rp // step for rp in r_peaks if rp // step < len(req.signal)]

    # 9. 组装完整结果
    result = {
        "analysis_id": analysis_id,
        "timestamp": datetime.now().isoformat(),
        "patient_info": {
            "name": req.patient_name or "未知",
            "age": req.patient_age,
            "gender": req.patient_gender or "未知",
        },
        "preprocessing": {
            "original_sqi": preprocessing_result["original_sqi"],
            "processed_sqi": preprocessing_result["processed_sqi"],
            "steps": preprocessing_result["processing_steps"],
        },
        "waveform": {
            "original_signal": req.signal[::step],
            "processed_signal": preprocessing_result["processed_signal"][::step],
            "r_peaks": r_peaks_display,
            "abnormal_beats": abnormal_beats_display,
            "fs": req.fs,
            "downsample_factor": step,
        },
        "heart_rate": hr_info,
        "features": {
            "time_domain": {k: v for k, v in time_features.items()
                           if k not in ("rr_intervals", "qt_intervals", "pr_intervals",
                                        "qrs_durations", "st_deviations")},
            "hrv": hrv_features,
            "morphological": morph_features,
        },
        "diagnosis": diagnosis_result,
    }

    # 保存到历史记录
    analysis_history[analysis_id] = {
        "id": analysis_id,
        "timestamp": result["timestamp"],
        "patient_name": req.patient_name or "未知",
        "diagnosis_summary": diagnosis_result["overall"]["conclusion"],
        "risk_level": diagnosis_result["overall"]["risk_level"],
        "full_result": result,
    }

    return result


@app.get("/api/history")
def get_history():
    """获取分析历史"""
    items = sorted(
        analysis_history.values(),
        key=lambda x: x["timestamp"],
        reverse=True,
    )
    return {"history": [
        {"id": i["id"], "timestamp": i["timestamp"], "patient_name": i["patient_name"],
         "diagnosis_summary": i["diagnosis_summary"], "risk_level": i["risk_level"]}
        for i in items
    ]}


@app.get("/api/history/{analysis_id}")
def get_history_detail(analysis_id: str):
    """获取历史分析详情"""
    if analysis_id not in analysis_history:
        raise HTTPException(status_code=404, detail="分析记录不存在")
    return analysis_history[analysis_id]["full_result"]


@app.get("/api/stats")
def get_stats():
    """获取系统统计信息"""
    total = len(analysis_history)
    abnormal = sum(
        1 for h in analysis_history.values()
        if h["risk_level"] in ["中", "高"]
    )
    return {
        "total_analyses": total,
        "abnormal_cases": abnormal,
        "normal_cases": total - abnormal,
        "abnormal_rate": round(abnormal / max(total, 1) * 100, 1),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
