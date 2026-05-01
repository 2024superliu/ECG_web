# ECG自动诊断系统

基于规则引擎的ECG信号自动分析与诊断系统，支持心电图上传、信号预处理、波形检测、特征提取和智能诊断。

## 功能模块

### 1. 信号预处理
- 基线漂移去除（高通滤波 0.5Hz）
- 工频干扰抑制（50/60Hz陷波滤波）
- 高频噪声去除（低通滤波 40Hz）
- 信号质量评估（SQI）：自动评分0-100

### 2. 波形检测
- Pan-Tompkins QRS检测算法
- R波峰值定位
- 异常心搏检测（室早、房早）
- ST段偏移检测

### 3. 特征提取
- 时域特征：RR间期、PR间期、QRS时限、QT/QTc间期、ST段偏移
- HRV分析：SDNN、RMSSD、pNN50
- 形态特征：R波振幅、Q波深度、T波振幅

### 4. 规则引擎诊断
- 心率异常：窦性心动过缓/过速
- 心律失常：心房颤动、早搏
- 传导异常：束支阻滞、室内传导延迟
- ST-T改变：ST段压低/抬高
- 复极异常：QT间期延长/缩短
- 支持多标签诊断（可同时输出多种诊断）

### 5. 可视化
- Canvas高性能ECG波形渲染
- R波峰值标注（红色）
- 异常心搏标注（橙色）
- 缩放和滚动浏览

## 技术栈

| 模块 | 技术 |
|------|------|
| 前端 | React 18 + Vite + Tailwind CSS |
| 后端 | Python FastAPI |
| 信号处理 | NumPy + SciPy |
| 可视化 | HTML5 Canvas |
| 图标 | Lucide React |

## 快速启动

### 环境要求
- Python 3.9+
- Node.js 18+

### 方式一：一键启动（Windows）
```
双击 start.bat
```

### 方式二：手动启动

**启动后端：**
```bash
cd backend
pip install -r requirements.txt
python main.py
```

**启动前端：**
```bash
cd frontend
npm install
npm run dev
```

**访问系统：**
- 前端界面：http://localhost:5173
- 后端API：http://localhost:8000
- API文档：http://localhost:8000/docs

## 示例数据

系统内置6种ECG模拟数据：
- 正常窦性心律（72bpm）
- 心房颤动（RR间期不规则）
- 室性早搏（宽QRS早搏）
- 窦性心动过缓（45bpm）
- 窦性心动过速（130bpm）
- 左束支阻滞（宽QRS）

## API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/samples` | GET | 获取可用示例列表 |
| `/api/samples/generate` | POST | 生成指定类型示例数据 |
| `/api/upload` | POST | 上传ECG文件（CSV/TXT） |
| `/api/preprocess` | POST | 信号预处理 |
| `/api/analyze` | POST | 完整分析流程 |
| `/api/history` | GET | 获取分析历史 |
| `/api/history/{id}` | GET | 获取历史详情 |
| `/api/stats` | GET | 获取统计信息 |

## 项目结构

```
ECG_web/
├── backend/
│   ├── main.py                 # FastAPI主程序
│   ├── requirements.txt        # Python依赖
│   └── core/
│       ├── __init__.py
│       ├── preprocessing.py    # 信号预处理
│       ├── qrs_detection.py    # QRS检测（Pan-Tompkins）
│       ├── feature_extraction.py # 特征提取
│       ├── diagnosis.py        # 规则引擎诊断
│       └── sample_data.py      # 示例数据生成
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx             # 主应用+路由
│       ├── index.css           # 全局样式
│       ├── utils/
│       │   └── api.js          # API调用封装
│       └── pages/
│           ├── Dashboard.jsx   # 首页仪表盘
│           ├── UploadPage.jsx  # 上传与数据选择
│           ├── Analysis.jsx    # 诊断结果+ECG查看器
│           └── HistoryPage.jsx # 历史记录
├── start.bat                   # Windows一键启动
└── README.md
```

## 注意事项

1. 本系统为MVP演示版本，使用规则引擎进行诊断，非医疗级AI
2. 诊断结果仅供参考，不构成医疗诊断依据
3. 示例数据为合成数据，用于演示系统功能
4. 生产环境需接入真实ML模型并经过临床验证
