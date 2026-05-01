"""
ECG规则引擎诊断模块
基于提取的特征进行临床诊断
支持多标签分类：可同时输出多种诊断结果
"""
import numpy as np


def diagnose_ecg(features, r_peaks, ecg_signal, fs=500):
    """
    综合诊断引擎
    输入：提取的特征、R波峰值位置、原始信号、采样率
    输出：诊断列表、严重程度、建议
    """
    diagnoses = []
    signal = np.array(ecg_signal, dtype=float)

    # ========== 1. 心率异常 ==========
    mean_hr = features.get("mean_hr", 0)
    min_hr = features.get("min_hr", 0)
    max_hr = features.get("max_hr", 0)

    if mean_hr > 0:
        if mean_hr < 60:
            diagnoses.append({
                "category": "心率异常",
                "name": "窦性心动过缓",
                "severity": "中",
                "confidence": min(0.95, 0.7 + (60 - mean_hr) / 60),
                "description": f"平均心率 {mean_hr} bpm，低于正常范围(60-100 bpm)",
                "evidence": f"平均心率 = {mean_hr} bpm",
                "recommendation": "建议结合临床症状评估，必要时行Holter检查"
            })
        elif mean_hr > 100:
            severity = "轻" if mean_hr < 120 else ("中" if mean_hr < 150 else "重")
            diagnoses.append({
                "category": "心率异常",
                "name": "窦性心动过速",
                "severity": severity,
                "confidence": min(0.95, 0.7 + (mean_hr - 100) / 100),
                "description": f"平均心率 {mean_hr} bpm，高于正常范围(60-100 bpm)",
                "evidence": f"平均心率 = {mean_hr} bpm",
                "recommendation": "排除生理性原因（运动、紧张、发热），必要时进一步检查"
            })

    if min_hr < 40 and len(r_peaks) > 5:
        diagnoses.append({
            "category": "心率异常",
            "name": "严重心动过缓",
            "severity": "重",
            "confidence": 0.85,
            "description": f"最低心率 {min_hr} bpm，存在严重心动过缓",
            "evidence": f"最低心率 = {min_hr} bpm",
            "recommendation": "建议立即就医，评估是否需要起搏器治疗"
        })

    # ========== 2. 心律不齐 ==========
    std_hr = features.get("std_hr", 0)
    rr_cv = features.get("std_rr", 0) / max(features.get("mean_rr", 1), 1)

    if rr_cv > 0.15 and len(r_peaks) > 10:
        # 检查是否为房颤
        if _detect_afib_pattern(features, r_peaks, signal, fs):
            diagnoses.append({
                "category": "心律失常",
                "name": "心房颤动（房颤）",
                "severity": "中",
                "confidence": 0.82,
                "description": "RR间期绝对不规则，提示心房颤动",
                "evidence": f"RR间期变异系数 = {round(rr_cv*100, 1)}%，SDNN = {features.get('sdnn', 0)} ms",
                "recommendation": "建议行12导联心电图确认，评估CHA2DS2-VASc评分"
            })
        else:
            diagnoses.append({
                "category": "心律失常",
                "name": "心律不齐",
                "severity": "轻",
                "confidence": 0.75,
                "description": f"心率变异较大（变异系数 {round(rr_cv*100, 1)}%），存在心律不齐",
                "evidence": f"RR间期变异系数 = {round(rr_cv*100, 1)}%",
                "recommendation": "建议进一步行动态心电图检查"
            })

    # ========== 3. 传导异常 ==========
    qrs_mean = features.get("mean_qrs", 0)
    if qrs_mean > 120:
        # 宽QRS
        if _detect_bundle_branch_block(features, signal, r_peaks, fs):
            block_type = _determine_block_type(features, signal, r_peaks, fs)
            diagnoses.append({
                "category": "传导异常",
                "name": block_type["name"],
                "severity": block_type["severity"],
                "confidence": block_type["confidence"],
                "description": f"QRS波群增宽（{qrs_mean} ms），{block_type['description']}",
                "evidence": f"QRS时限 = {qrs_mean} ms",
                "recommendation": block_type["recommendation"]
            })
        else:
            diagnoses.append({
                "category": "传导异常",
                "name": "室内传导延迟",
                "severity": "轻",
                "confidence": 0.70,
                "description": f"QRS波群增宽（{qrs_mean} ms），提示室内传导延迟",
                "evidence": f"QRS时限 = {qrs_mean} ms",
                "recommendation": "建议定期随访心电图"
            })

    # ========== 4. ST-T异常 ==========
    st_dev = features.get("mean_st_deviation", 0)
    if st_dev < -15:
        severity = "重" if st_dev < -25 else "中"
        diagnoses.append({
            "category": "ST-T改变",
            "name": "ST段压低",
            "severity": severity,
            "confidence": min(0.90, 0.7 + abs(st_dev) / 100),
            "description": f"ST段平均压低 {abs(st_dev):.1f}%，提示心肌缺血可能",
            "evidence": f"ST段偏移 = {st_dev:.1f}%",
            "recommendation": "建议结合临床症状，必要时行运动负荷试验或冠脉造影"
        })
    elif st_dev > 15:
        severity = "重" if st_dev > 25 else "中"
        diagnoses.append({
            "category": "ST-T改变",
            "name": "ST段抬高",
            "severity": severity,
            "confidence": min(0.90, 0.7 + abs(st_dev) / 100),
            "description": f"ST段平均抬高 {st_dev:.1f}%，需排除急性心肌损伤",
            "evidence": f"ST段偏移 = {st_dev:.1f}%",
            "recommendation": "⚠️ 如伴胸痛症状，建议立即就医排除急性心肌梗死"
        })

    # QT/QTc异常
    qtc = features.get("qtc", 0)
    if qtc > 470:
        severity = "中" if qtc < 500 else "重"
        diagnoses.append({
            "category": "复极异常",
            "name": "QT间期延长" if qtc < 500 else "QT间期显著延长",
            "severity": severity,
            "confidence": min(0.88, 0.65 + (qtc - 470) / 200),
            "description": f"校正QT间期 {qtc} ms（正常<470ms），增加心律失常风险",
            "evidence": f"QTc = {qtc} ms",
            "recommendation": "建议排查药物因素、电解质异常，避免使用延长QT间期药物"
        })
    elif qtc < 340 and qtc > 0:
        diagnoses.append({
            "category": "复极异常",
            "name": "QT间期缩短",
            "severity": "轻",
            "confidence": 0.70,
            "description": f"校正QT间期 {qtc} ms（正常340-470ms）",
            "evidence": f"QTc = {qtc} ms",
            "recommendation": "建议进一步评估"
        })

    # ========== 5. 早搏检测 ==========
    beat_abnormalities = _detect_early_beats(features, r_peaks, signal, fs)
    if beat_abnormalities:
        diagnoses.extend(beat_abnormalities)

    # ========== 6. 电轴偏移 ==========
    axis_info = _estimate_axis(features, signal, r_peaks, fs)
    if axis_info:
        diagnoses.append(axis_info)

    # ========== 7. 正常心电图判定 ==========
    if len(diagnoses) == 0:
        diagnoses.append({
            "category": "正常",
            "name": "窦性心律",
            "severity": "无",
            "confidence": 0.90,
            "description": "心电图各波形参数在正常范围内，未见明显异常",
            "evidence": f"心率 = {mean_hr} bpm，QRS = {qrs_mean} ms",
            "recommendation": "心电图正常，建议常规体检随访"
        })

    # ========== 8. 综合评估 ==========
    overall = _generate_overall_assessment(diagnoses, features)

    return {
        "diagnoses": diagnoses,
        "overall": overall,
        "feature_summary": {
            "heart_rate": mean_hr,
            "qrs_duration": qrs_mean,
            "qt_interval": features.get("mean_qt", 0),
            "qtc": qtc,
            "pr_interval": features.get("mean_pr", 0),
            "st_deviation": st_dev,
            "rr_variability": round(rr_cv * 100, 1)
        }
    }


def _detect_afib_pattern(features, r_peaks, signal, fs):
    """房颤模式检测"""
    rr_intervals = features.get("rr_intervals", [])
    if len(rr_intervals) < 10:
        return False

    rr = np.array(rr_intervals)

    # 房颤特征：RR间期绝对不规则
    # 1. RR间期标准差 > 50ms
    if np.std(rr) < 50:
        return False

    # 2. 没有规律的P波模式（简化：RR间期变化率大）
    cv = np.std(rr) / np.mean(rr)
    if cv > 0.2:
        # 3. 无长间歇（排除窦性心律不齐）
        short_rr = rr[rr < np.mean(rr) * 0.8]
        long_rr = rr[rr > np.mean(rr) * 1.2]
        if len(short_rr) > 2 and len(long_rr) > 2:
            return True

    return False


def _detect_bundle_branch_block(features, signal, r_peaks, fs):
    """束支阻滞检测"""
    qrs_mean = features.get("mean_qrs", 0)
    return qrs_mean > 120


def _determine_block_type(features, signal, r_peaks, fs):
    """确定束支阻滞类型"""
    # 简化判断：基于V1导联位置（这里是单导联模拟）
    qrs_mean = features.get("mean_qrs", 0)

    # 基于R波形态的简化判断
    r_amp = features.get("r_amplitude_mean", 0)
    s_depth = features.get("s_depth_mean", 0)

    if qrs_mean > 140:
        return {
            "name": "完全性束支阻滞",
            "severity": "中",
            "confidence": 0.75,
            "description": f"QRS时限 {qrs_mean} ms（>140ms），提示完全性束支阻滞",
            "recommendation": "建议行12导联心电图明确阻滞类型，评估心功能"
        }
    else:
        return {
            "name": "不完全性束支阻滞",
            "severity": "轻",
            "confidence": 0.70,
            "description": f"QRS时限 {qrs_mean} ms（120-140ms），提示不完全性束支阻滞",
            "recommendation": "建议定期随访"
        }


def _detect_early_beats(features, r_peaks, signal, fs):
    """早搏检测"""
    diagnoses = []
    rr_intervals = np.array(features.get("rr_intervals", []))

    if len(rr_intervals) < 5:
        return diagnoses

    mean_rr = np.mean(rr_intervals)
    premature_count = 0
    pvc_count = 0

    for i in range(len(rr_intervals)):
        if rr_intervals[i] < mean_rr * 0.75:
            premature_count += 1
            # 检查是否有代偿间歇（后面的间期长）
            if i + 1 < len(rr_intervals) and rr_intervals[i+1] > mean_rr * 1.2:
                # 判断是室早还是房早
                # 简化：通过QRS宽度判断
                if features.get("mean_qrs", 100) > 120:
                    pvc_count += 1

    total_beats = len(r_peaks)
    if premature_count > 0:
        freq = premature_count / total_beats * 100
        if pvc_count > 0:
            diagnoses.append({
                "category": "心律失常",
                "name": "室性早搏",
                "severity": "轻" if freq < 10 else "中",
                "confidence": 0.78,
                "description": f"检测到 {pvc_count} 个宽QRS早搏，占总心搏 {freq:.1f}%",
                "evidence": f"早搏数 = {premature_count}，其中宽QRS = {pvc_count}",
                "recommendation": "偶发室早可随访，频发（>10%）建议进一步评估"
            })
        else:
            diagnoses.append({
                "category": "心律失常",
                "name": "房性早搏",
                "severity": "轻" if freq < 10 else "中",
                "confidence": 0.72,
                "description": f"检测到 {premature_count} 个早搏，占总心搏 {freq:.1f}%",
                "evidence": f"早搏数 = {premature_count}",
                "recommendation": "偶发房早多为良性，频发建议Holter检查"
            })

    return diagnoses


def _estimate_axis(features, signal, r_peaks, fs):
    """电轴估计（简化版）"""
    # 在单导联中，电轴偏移信息有限
    # 基于R波振幅变化做粗略估计
    if len(r_peaks) < 5:
        return None

    r_amplitudes = np.array(signal[r_peaks])
    # 检查是否有低电压
    if np.mean(np.abs(r_amplitudes)) < 0.1:
        return {
            "category": "其他异常",
            "name": "低电压",
            "severity": "轻",
            "confidence": 0.65,
            "description": "R波振幅偏低，建议结合临床评估",
            "evidence": f"平均R波振幅 = {round(float(np.mean(np.abs(r_amplitudes))), 4)} mV",
            "recommendation": "排除心包积液、肺气肿等影响因素"
        }

    return None


def _generate_overall_assessment(diagnoses, features):
    """生成综合评估"""
    severity_order = {"重": 3, "中": 2, "轻": 1, "无": 0}
    max_severity = max(diagnoses, key=lambda d: severity_order.get(d["severity"], 0))

    categories = set(d["category"] for d in diagnoses)
    abnormal_count = len([d for d in diagnoses if d["severity"] != "无"])

    if abnormal_count == 0:
        conclusion = "心电图正常，窦性心律，各波形参数在正常范围内。"
        risk_level = "低"
    elif max_severity["severity"] == "重":
        conclusion = f"发现{abnormal_count}项异常，其中存在严重异常（{max_severity['name']}），建议尽快就医。"
        risk_level = "高"
    elif max_severity["severity"] == "中":
        conclusion = f"发现{abnormal_count}项异常，主要为{max_severity['name']}，建议进一步检查。"
        risk_level = "中"
    else:
        conclusion = f"发现{abnormal_count}项轻微异常，{max_severity['name']}，建议定期随访。"
        risk_level = "低-中"

    return {
        "conclusion": conclusion,
        "risk_level": risk_level,
        "abnormal_count": abnormal_count,
        "max_severity": max_severity["severity"],
        "categories": list(categories),
        "summary": f"共发现 {abnormal_count} 项异常，涉及 {len(categories)} 个类别"
    }
