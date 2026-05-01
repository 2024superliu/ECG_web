"""
ECG信号预处理模块
- 基线漂移去除（高通滤波）
- 工频干扰抑制（50/60Hz陷波）
- 肌电/高频噪声去除（低通滤波）
- 信号质量评估
"""
import numpy as np
from scipy.signal import butter, filtfilt, iirnotch, welch


def bandpass_filter(signal, lowcut=0.5, highcut=40.0, fs=500, order=4):
    """带通滤波：保留0.5-40Hz的ECG信号"""
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(order, [low, high], btype='band')
    return filtfilt(b, a, signal)


def remove_baseline_wander(signal, fs=500):
    """基线漂移去除：高通滤波 0.5Hz"""
    nyq = 0.5 * fs
    cutoff = 0.5 / nyq
    b, a = butter(2, cutoff, btype='high')
    return filtfilt(b, a, signal)


def remove_powerline_noise(signal, fs=500, freq=50.0):
    """工频干扰去除：50Hz陷波滤波"""
    quality = 30.0
    b, a = iirnotch(freq, quality, fs)
    return filtfilt(b, a, signal)


def remove_high_freq_noise(signal, fs=500, cutoff=40.0):
    """高频噪声去除：低通滤波"""
    nyq = 0.5 * fs
    normalized_cutoff = cutoff / nyq
    b, a = butter(4, normalized_cutoff, btype='low')
    return filtfilt(b, a, signal)


def normalize_signal(signal):
    """信号归一化到 [-1, 1]"""
    max_val = np.max(np.abs(signal))
    if max_val == 0:
        return signal
    return signal / max_val


def assess_signal_quality(signal, fs=500):
    """
    信号质量评估 (SQI)
    返回质量评分 0-100 和质量等级
    """
    score = 100.0
    issues = []

    # 1. 检查信号是否为空或常数
    if np.std(signal) < 1e-6:
        return {"score": 0, "grade": "差", "issues": ["信号为空或常数"]}

    # 2. 检查幅值范围（正常ECG约0.1-3mV）
    amplitude_range = np.max(signal) - np.min(signal)
    if amplitude_range < 0.05:
        score -= 20
        issues.append("信号幅值过低")
    elif amplitude_range > 10:
        score -= 15
        issues.append("信号幅值异常偏高")

    # 3. 检查基线漂移（通过低频能量占比）
    freqs, psd = welch(signal, fs=fs, nperseg=min(1024, len(signal)))
    total_power = np.sum(psd)
    if total_power > 0:
        low_freq_mask = freqs < 0.5
        low_freq_power = np.sum(psd[low_freq_mask])
        low_freq_ratio = low_freq_power / total_power
        if low_freq_ratio > 0.5:
            score -= 25
            issues.append("基线漂移严重")

    # 4. 检查噪声水平（高频能量）
    if total_power > 0:
        high_freq_mask = freqs > 40
        high_freq_power = np.sum(psd[high_freq_mask])
        high_freq_ratio = high_freq_power / total_power
        if high_freq_ratio > 0.3:
            score -= 20
            issues.append("高频噪声过大")

    # 5. 检查信号连续性（突变检测）
    diff_signal = np.abs(np.diff(signal))
    median_diff = np.median(diff_signal)
    if median_diff > 0:
        spike_ratio = np.sum(diff_signal > 10 * median_diff) / len(diff_signal)
        if spike_ratio > 0.05:
            score -= 15
            issues.append("存在大量突变/伪影")

    # 6. 检查采样点缺失
    if len(signal) < fs * 2:
        score -= 10
        issues.append("信号时长不足（<2秒）")

    score = max(0, min(100, score))

    if score >= 80:
        grade = "优"
    elif score >= 60:
        grade = "良"
    elif score >= 40:
        grade = "中"
    else:
        grade = "差"

    return {
        "score": round(score, 1),
        "grade": grade,
        "issues": issues if issues else ["无明显问题"]
    }


def preprocess_pipeline(signal, fs=500, powerline_freq=50.0):
    """
    完整预处理流水线
    返回预处理后的信号和处理信息
    """
    # 评估原始信号质量
    original_sqi = assess_signal_quality(signal, fs)

    # 1. 去除基线漂移
    processed = remove_baseline_wander(signal, fs)

    # 2. 去除工频干扰
    processed = remove_powerline_noise(processed, fs, powerline_freq)

    # 3. 去除高频噪声
    processed = remove_high_freq_noise(processed, fs)

    # 4. 归一化
    processed = normalize_signal(processed)

    # 评估预处理后信号质量
    processed_sqi = assess_signal_quality(processed, fs)

    return {
        "processed_signal": processed.tolist(),
        "original_sqi": original_sqi,
        "processed_sqi": processed_sqi,
        "processing_steps": [
            "基线漂移去除（高通0.5Hz）",
            "工频干扰抑制（{}Hz陷波）".format(int(powerline_freq)),
            "高频噪声去除（低通40Hz）",
            "信号归一化"
        ]
    }
