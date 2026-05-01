"""
ECG特征提取模块
- 时域特征：RR间期、PR间期、QRS时限、QT/QTc间期、ST段偏移
- 心率变异性 (HRV) 分析
- 形态特征提取
"""
import numpy as np
from scipy.signal import find_peaks


def extract_time_domain_features(ecg_signal, r_peaks, fs=500):
    """
    提取时域特征
    """
    signal = np.array(ecg_signal, dtype=float)
    features = {}

    if len(r_peaks) < 2:
        return features

    # RR间期
    rr_intervals = np.diff(r_peaks) / fs * 1000  # 毫秒
    features["rr_intervals"] = rr_intervals.tolist()
    features["mean_rr"] = round(float(np.mean(rr_intervals)), 2)
    features["std_rr"] = round(float(np.std(rr_intervals)), 2)
    features["min_rr"] = round(float(np.min(rr_intervals)), 2)
    features["max_rr"] = round(float(np.max(rr_intervals)), 2)

    # 心率
    hr = 60000.0 / rr_intervals  # bpm
    features["mean_hr"] = round(float(np.mean(hr)), 1)
    features["min_hr"] = round(float(np.min(hr)), 1)
    features["max_hr"] = round(float(np.max(hr)), 1)
    features["std_hr"] = round(float(np.std(hr)), 1)

    # PR间期估计（基于R波前的波形）
    pr_intervals = []
    for rp in r_peaks:
        # 搜索R波前200-360ms范围寻找P波
        search_start = max(0, rp - int(0.36 * fs))
        search_end = max(0, rp - int(0.08 * fs))
        if search_end <= search_start:
            continue
        segment = signal[search_start:search_end]
        if len(segment) > 0:
            # 简化PR估计：P波起点到Q波起点
            local_min = np.argmin(segment)
            p_wave_start = search_start
            q_wave_pos = search_start + local_min
            pr = (q_wave_pos - p_wave_start) / fs * 1000
            if 80 < pr < 400:
                pr_intervals.append(pr)

    if pr_intervals:
        features["mean_pr"] = round(float(np.mean(pr_intervals)), 2)
        features["pr_intervals"] = [round(x, 2) for x in pr_intervals]

    # QRS时限估计
    qrs_durations = []
    for rp in r_peaks:
        search_start = max(0, rp - int(0.04 * fs))
        search_end = min(len(signal), rp + int(0.08 * fs))
        segment = signal[search_start:search_end]
        if len(segment) > 0:
            # QRS宽度：峰值两侧降到20%以下的距离
            peak_val = signal[rp]
            threshold_20 = peak_val * 0.2
            left = search_start
            right = search_end - 1
            for j in range(rp, search_start, -1):
                if abs(signal[j]) < abs(threshold_20):
                    left = j
                    break
            for j in range(rp, search_end):
                if abs(signal[j]) < abs(threshold_20):
                    right = j
                    break
            qrs_width = (right - left) / fs * 1000
            if 20 < qrs_width < 200:
                qrs_durations.append(qrs_width)

    if qrs_durations:
        features["mean_qrs"] = round(float(np.mean(qrs_durations)), 2)
        features["qrs_durations"] = [round(x, 2) for x in qrs_durations]

    # QT间期和QTc估计
    qt_intervals = []
    for rp in r_peaks:
        # T波搜索：QRS后150-500ms范围
        t_start = rp + int(0.15 * fs)
        t_end = min(len(signal), rp + int(0.50 * fs))
        if t_end <= t_start or t_end >= len(signal):
            continue
        segment = signal[t_start:t_end]
        if len(segment) > 0:
            t_peak_idx = t_start + np.argmax(segment)
            qt = (t_peak_idx - rp) / fs * 1000
            if 200 < qt < 700:
                qt_intervals.append(qt)

    if qt_intervals:
        features["mean_qt"] = round(float(np.mean(qt_intervals)), 2)
        features["qt_intervals"] = [round(x, 2) for x in qt_intervals]
        # Bazett公式计算QTc
        mean_rr_sec = features["mean_rr"] / 1000
        if mean_rr_sec > 0:
            qtc = features["mean_qt"] / np.sqrt(mean_rr_sec)
            features["qtc"] = round(float(qtc), 2)

    # ST段偏移
    st_deviations = []
    for rp in r_peaks:
        st_start = rp + int(0.08 * fs)
        st_end = rp + int(0.16 * fs)
        if st_end < len(signal):
            st_segment = signal[st_start:st_end]
            st_mean = np.mean(st_segment)
            r_val = abs(signal[rp])
            if r_val > 0:
                deviation = st_mean / r_val * 100
                st_deviations.append(round(float(deviation), 2))

    if st_deviations:
        features["mean_st_deviation"] = round(float(np.mean(st_deviations)), 2)
        features["st_deviations"] = st_deviations

    return features


def extract_hrv_features(rr_intervals_ms):
    """
    心率变异性 (HRV) 分析
    """
    if len(rr_intervals_ms) < 4:
        return {}

    rr = np.array(rr_intervals_ms)
    diff_rr = np.diff(rr)
    features = {}

    # 时域HRV指标
    features["sdnn"] = round(float(np.std(rr, ddof=1)), 2)  # RR间期标准差
    features["mean_rr"] = round(float(np.mean(rr)), 2)
    features["median_rr"] = round(float(np.median(rr)), 2)
    features["rmssd"] = round(float(np.sqrt(np.mean(diff_rr ** 2))), 2)  # 相邻RR差值的均方根
    features["pnn50"] = round(float(np.sum(np.abs(diff_rr) > 50) / len(diff_rr) * 100), 2)  # 相邻差值>50ms的比例
    features["sdsd"] = round(float(np.std(diff_rr, ddof=1)), 2)

    # HRV三角指数（简化版）
    hist, _ = np.histogram(rr, bins=max(5, int((np.max(rr) - np.min(rr)) / 7.8125)))
    if np.sum(hist) > 0:
        features["triangular_index"] = round(float(np.sum(hist) / max(1, np.max(hist))), 2)

    return features


def extract_morphological_features(ecg_signal, r_peaks, fs=500):
    """
    形态特征提取
    """
    signal = np.array(ecg_signal, dtype=float)
    features = {}

    if len(r_peaks) == 0:
        return features

    # R波振幅
    r_amplitudes = signal[r_peaks]
    features["r_amplitude_mean"] = round(float(np.mean(r_amplitudes)), 4)
    features["r_amplitude_std"] = round(float(np.std(r_amplitudes)), 4)

    # Q波深度（R波前第一个局部最小值）
    q_depths = []
    for rp in r_peaks:
        search_start = max(0, rp - int(0.04 * fs))
        segment = signal[search_start:rp]
        if len(segment) > 0:
            q_depths.append(float(np.min(segment)))
    if q_depths:
        features["q_depth_mean"] = round(float(np.mean(q_depths)), 4)

    # S波深度（R波后第一个局部最小值）
    s_depths = []
    for rp in r_peaks:
        search_end = min(len(signal), rp + int(0.06 * fs))
        segment = signal[rp:search_end]
        if len(segment) > 0:
            s_depths.append(float(np.min(segment)))
    if s_depths:
        features["s_depth_mean"] = round(float(np.mean(s_depths)), 4)

    # T波振幅
    t_amplitudes = []
    for rp in r_peaks:
        t_start = rp + int(0.15 * fs)
        t_end = min(len(signal), rp + int(0.45 * fs))
        if t_end > t_start:
            segment = signal[t_start:t_end]
            if len(segment) > 0:
                t_amplitudes.append(float(np.max(segment)))
    if t_amplitudes:
        features["t_amplitude_mean"] = round(float(np.mean(t_amplitudes)), 4)

    return features
