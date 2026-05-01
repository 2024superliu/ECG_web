"""
QRS复合波检测模块
- Pan-Tompkins算法实现
- R波峰值检测
- 心率计算
"""
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks


def pan_tompkins_detector(ecg_signal, fs=500):
    """
    Pan-Tompkins QRS检测算法
    步骤：带通滤波 → 微分 → 平方 → 移动平均 → 自适应阈值
    """
    signal = np.array(ecg_signal, dtype=float)

    # 1. 带通滤波 (5-15 Hz)
    nyq = 0.5 * fs
    low = 5.0 / nyq
    high = 15.0 / nyq
    b, a = butter(1, [low, high], btype='band')
    filtered = filtfilt(b, a, signal)

    # 2. 微分
    diff_signal = np.diff(filtered)
    diff_signal = np.append(diff_signal, diff_signal[-1])

    # 3. 平方
    squared = diff_signal ** 2

    # 4. 移动平均（窗口 150ms）
    window_size = int(0.150 * fs)
    if window_size < 1:
        window_size = 1
    kernel = np.ones(window_size) / window_size
    integrated = np.convolve(squared, kernel, mode='same')

    # 5. 自适应阈值检测
    r_peaks = adaptive_threshold_detection(integrated, fs)

    return r_peaks


def adaptive_threshold_detection(signal, fs=500):
    """自适应阈值R波检测"""
    # 参数初始化
    threshold = 0.0
    spki = 0.0  # 信号峰值估计（噪声+信号）
    npki = 0.0  # 噪声峰值估计
    r_peaks = []

    # 最小R-R间期（200ms，对应300bpm）
    min_rr = int(0.200 * fs)
    # 回搜窗口（160ms）
    refractory = int(0.160 * fs)

    prev_peak_idx = 0

    for i in range(len(signal)):
        if i < 2:
            continue

        # 检测局部峰值
        if signal[i] > signal[i-1] and signal[i] >= signal[i+1] if i+1 < len(signal) else False:

            # 不应期内忽略
            if len(r_peaks) > 0 and (i - r_peaks[-1]) < refractory:
                continue

            peak_val = signal[i]

            # 首次检测或阈值自适应调整
            if len(r_peaks) == 0 and i > fs:
                # 用前1秒数据初始化阈值
                init_segment = signal[:i]
                spki = np.max(init_segment) * 0.25 if len(init_segment) > 0 else peak_val * 0.25
                npki = np.mean(init_segment) * 0.5 if len(init_segment) > 0 else peak_val * 0.1
                threshold = npki + 0.25 * (spki - npki)

            if peak_val > threshold:
                r_peaks.append(i)
                spki = 0.125 * peak_val + 0.875 * spki
                prev_peak_idx = i
            else:
                npki = 0.125 * peak_val + 0.875 * npki

            threshold = npki + 0.25 * (spki - npki)

    # 最小R-R间期过滤
    if len(r_peaks) < 2:
        return r_peaks

    filtered_peaks = [r_peaks[0]]
    for i in range(1, len(r_peaks)):
        if r_peaks[i] - filtered_peaks[-1] >= min_rr:
            filtered_peaks.append(r_peaks[i])

    return filtered_peaks


def calculate_heart_rate(r_peaks, fs=500):
    """根据R波峰值计算心率"""
    if len(r_peaks) < 2:
        return {"instantaneous": [], "average": 0, "min": 0, "max": 0}

    rr_intervals = np.diff(r_peaks) / fs  # 转换为秒
    instantaneous_hr = 60.0 / rr_intervals  # 转换为bpm

    return {
        "instantaneous": instantaneous_hr.tolist(),
        "average": round(float(np.mean(instantaneous_hr)), 1),
        "min": round(float(np.min(instantaneous_hr)), 1),
        "max": round(float(np.max(instantaneous_hr)), 1),
        "rr_intervals": rr_intervals.tolist()
    }


def detect_abnormal_beats(ecg_signal, r_peaks, fs=500):
    """
    异常心搏检测
    基于形态学特征判断早搏等异常
    """
    signal = np.array(ecg_signal, dtype=float)
    abnormalities = []

    if len(r_peaks) < 3:
        return abnormalities

    rr_intervals = np.diff(r_peaks) / fs
    mean_rr = np.mean(rr_intervals)
    std_rr = np.std(rr_intervals)

    for i in range(len(r_peaks)):
        beat_info = {
            "index": r_peaks[i],
            "type": "normal",
            "confidence": 0.9
        }

        # 检查早搏：当前RR间期显著短于平均
        if i > 0 and i < len(r_peaks) - 1:
            prev_rr = (r_peaks[i] - r_peaks[i-1]) / fs
            next_rr = (r_peaks[i+1] - r_peaks[i]) / fs

            # 早搏检测：前面间期短，后面有代偿间歇
            if prev_rr < mean_rr * 0.75 and next_rr > mean_rr * 1.2:
                # 检查QRS宽度
                qrs_start = max(0, r_peaks[i] - int(0.04 * fs))
                qrs_end = min(len(signal), r_peaks[i] + int(0.08 * fs))
                qrs_segment = signal[qrs_start:r_peaks[i]]
                if len(qrs_segment) > 0:
                    # 宽QRS = 室早，窄QRS = 室上早
                    qrs_width = qrs_end - qrs_start
                    if qrs_width > 0.12 * fs:
                        beat_info["type"] = "PVC"  # 室性早搏
                        beat_info["description"] = "宽QRS早搏，提示室性早搏"
                    else:
                        beat_info["type"] = "PAC"  # 室上性早搏
                        beat_info["description"] = "窄QRS早搏，提示房性早搏"
                    beat_info["confidence"] = 0.75

        # 检测ST段异常
        if beat_info["type"] == "normal":
            st_start = r_peaks[i] + int(0.08 * fs)
            st_end = r_peaks[i] + int(0.16 * fs)
            if st_end < len(signal):
                st_segment = signal[st_start:st_end]
                st_mean = np.mean(st_segment)
                r_peak_val = signal[r_peaks[i]]
                # ST偏移超过R波幅度的10%
                if r_peak_val != 0:
                    st_deviation = st_mean / abs(r_peak_val)
                    if st_deviation < -0.1:
                        beat_info["st_deviation"] = "压低"
                        beat_info["st_value"] = round(float(st_deviation * 100), 1)
                    elif st_deviation > 0.1:
                        beat_info["st_deviation"] = "抬高"
                        beat_info["st_value"] = round(float(st_deviation * 100), 1)

        abnormalities.append(beat_info)

    return abnormalities
