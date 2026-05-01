"""
ECG模拟数据生成器
用于演示和测试，生成多种类型的ECG信号
"""
import numpy as np


def generate_normal_ecg(duration=10, fs=500, heart_rate=72):
    """
    生成正常窦性心律ECG信号
    """
    t = np.arange(0, duration, 1/fs)
    signal = np.zeros_like(t)

    rr_interval = 60.0 / heart_rate  # 秒
    n_beats = int(duration / rr_interval)

    for i in range(n_beats):
        beat_start = i * rr_interval
        beat_center = beat_start + 0.1  # R波在心跳开始后100ms

        # P波
        p_center = beat_start + 0.04
        p_wave = 0.15 * np.exp(-((t - p_center) ** 2) / (2 * (0.015 ** 2)))

        # QRS复合波
        q_center = beat_center - 0.02
        r_center = beat_center
        s_center = beat_center + 0.02

        q_wave = -0.1 * np.exp(-((t - q_center) ** 2) / (2 * (0.005 ** 2)))
        r_wave = 1.0 * np.exp(-((t - r_center) ** 2) / (2 * (0.004 ** 2)))
        s_wave = -0.2 * np.exp(-((t - s_center) ** 2) / (2 * (0.005 ** 2)))

        # T波
        t_center = beat_start + 0.25
        t_wave = 0.3 * np.exp(-((t - t_center) ** 2) / (2 * (0.025 ** 2)))

        signal += p_wave + q_wave + r_wave + s_wave + t_wave

    # 添加轻微噪声
    noise = np.random.normal(0, 0.02, len(t))
    signal += noise

    return t.tolist(), signal.tolist(), fs


def generate_afib_ecg(duration=10, fs=500):
    """
    生成心房颤动ECG信号
    特征：RR间期绝对不规则，无P波
    """
    t = np.arange(0, duration, 1/fs)
    signal = np.zeros_like(t)

    # 不规则的RR间期
    base_rr = 0.8  # 基础RR间期
    current_time = 0

    while current_time < duration:
        # 随机RR间期（房颤特征：完全不规则）
        rr = base_rr * (0.5 + np.random.random())
        r_time = current_time + rr * 0.3  # R波位置

        if r_time >= duration:
            break

        # 无P波（房颤特征）
        # QRS复合波
        q_time = r_time - 0.02
        s_time = r_time + 0.02

        q_wave = -0.08 * np.exp(-((t - q_time) ** 2) / (2 * (0.005 ** 2)))
        r_wave = 0.9 * np.exp(-((t - r_time) ** 2) / (2 * (0.004 ** 2)))
        s_wave = -0.15 * np.exp(-((t - s_time) ** 2) / (2 * (0.005 ** 2)))

        # T波
        t_wave_time = r_time + 0.18
        t_wave = 0.25 * np.exp(-((t - t_wave_time) ** 2) / (2 * (0.025 ** 2)))

        # 细小f波（房颤特征）
        f_wave = 0.03 * np.sin(2 * np.pi * 7 * t + np.random.random() * 2 * np.pi)

        signal += q_wave + r_wave + s_wave + t_wave + f_wave
        current_time += rr

    noise = np.random.normal(0, 0.015, len(t))
    signal += noise

    return t.tolist(), signal.tolist(), fs


def generate_pvc_ecg(duration=10, fs=500, pvc_frequency=0.2):
    """
    生成含室性早搏的ECG信号
    """
    t = np.arange(0, duration, 1/fs)
    signal = np.zeros_like(t)

    rr_interval = 0.8
    current_time = 0
    beat_count = 0

    while current_time < duration:
        is_pvc = np.random.random() < pvc_frequency

        if is_pvc:
            # 室性早搏：宽QRS，提前出现，代偿间歇
            r_time = current_time + 0.05

            if r_time >= duration:
                break

            # 宽QRS
            r_wave = 1.2 * np.exp(-((t - r_time) ** 2) / (2 * (0.012 ** 2)))
            s_wave = -0.3 * np.exp(-((t - (r_time + 0.06)) ** 2) / (2 * (0.01 ** 2)))

            # 无P波，T波倒置
            t_wave_time = r_time + 0.3
            t_wave = -0.2 * np.exp(-((t - t_wave_time) ** 2) / (2 * (0.03 ** 2)))

            signal += r_wave + s_wave + t_wave

            # 代偿间歇
            current_time += rr_interval * 1.6
        else:
            # 正常心跳
            p_center = current_time + 0.04
            r_time = current_time + 0.1
            t_center = current_time + 0.25

            p_wave = 0.15 * np.exp(-((t - p_center) ** 2) / (2 * (0.015 ** 2)))
            r_wave = 1.0 * np.exp(-((t - r_time) ** 2) / (2 * (0.004 ** 2)))
            q_wave = -0.1 * np.exp(-((t - (r_time - 0.02)) ** 2) / (2 * (0.005 ** 2)))
            s_wave = -0.2 * np.exp(-((t - (r_time + 0.02)) ** 2) / (2 * (0.005 ** 2)))
            t_wave = 0.3 * np.exp(-((t - t_center) ** 2) / (2 * (0.025 ** 2)))

            signal += p_wave + q_wave + r_wave + s_wave + t_wave
            current_time += rr_interval

        beat_count += 1

    noise = np.random.normal(0, 0.02, len(t))
    signal += noise

    return t.tolist(), signal.tolist(), fs


def generate_bradycardia_ecg(duration=10, fs=500, heart_rate=45):
    """生成心动过缓ECG"""
    return generate_normal_ecg(duration, fs, heart_rate)


def generate_tachycardia_ecg(duration=10, fs=500, heart_rate=130):
    """生成心动过速ECG"""
    return generate_normal_ecg(duration, fs, heart_rate)


def generate_lbbb_ecg(duration=10, fs=500, heart_rate=75):
    """生成左束支阻滞ECG"""
    t = np.arange(0, duration, 1/fs)
    signal = np.zeros_like(t)

    rr_interval = 60.0 / heart_rate
    n_beats = int(duration / rr_interval)

    for i in range(n_beats):
        beat_start = i * rr_interval
        beat_center = beat_start + 0.1

        # 无P波或P波异常
        p_center = beat_start + 0.04
        p_wave = 0.1 * np.exp(-((t - p_center) ** 2) / (2 * (0.018 ** 2)))

        # 宽QRS（>120ms），切迹
        r_center = beat_center
        r_wave = 1.0 * np.exp(-((t - r_center) ** 2) / (2 * (0.012 ** 2)))

        # 宽S波
        s_center = beat_center + 0.06
        s_wave = -0.3 * np.exp(-((t - s_center) ** 2) / (2 * (0.012 ** 2)))

        # ST-T改变
        t_center = beat_start + 0.3
        t_wave = -0.15 * np.exp(-((t - t_center) ** 2) / (2 * (0.03 ** 2)))

        signal += p_wave + r_wave + s_wave + t_wave

    noise = np.random.normal(0, 0.02, len(t))
    signal += noise

    return t.tolist(), signal.tolist(), fs


SAMPLE_TYPES = {
    "normal": {"name": "正常窦性心律", "generator": generate_normal_ecg, "description": "心率72bpm的正常ECG"},
    "afib": {"name": "心房颤动", "generator": generate_afib_ecg, "description": "RR间期绝对不规则，无P波"},
    "pvc": {"name": "室性早搏", "generator": generate_pvc_ecg, "description": "含宽QRS早搏的ECG"},
    "bradycardia": {"name": "窦性心动过缓", "generator": generate_bradycardia_ecg, "description": "心率45bpm"},
    "tachycardia": {"name": "窦性心动过速", "generator": generate_tachycardia_ecg, "description": "心率130bpm"},
    "lbbb": {"name": "左束支阻滞", "generator": generate_lbbb_ecg, "description": "宽QRS，切迹，ST-T改变"},
}


def get_sample_data(sample_type="normal"):
    """获取示例数据"""
    if sample_type not in SAMPLE_TYPES:
        sample_type = "normal"

    info = SAMPLE_TYPES[sample_type]
    t, signal, fs = info["generator"]()

    return {
        "time": t,
        "signal": signal,
        "fs": fs,
        "type": sample_type,
        "name": info["name"],
        "description": info["description"],
        "duration": t[-1] if t else 0,
        "num_points": len(signal)
    }


def get_available_samples():
    """获取所有可用的示例数据列表"""
    return [
        {"id": k, "name": v["name"], "description": v["description"]}
        for k, v in SAMPLE_TYPES.items()
    ]
