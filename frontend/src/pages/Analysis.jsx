import React, { useEffect, useRef, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity, AlertTriangle, CheckCircle, Heart, ArrowLeft,
  Download, ZoomIn, ZoomOut, Maximize2, Clock, Stethoscope,
  TrendingUp, Info, ChevronDown, ChevronUp, FileText
} from 'lucide-react'

export default function Analysis() {
  const navigate = useNavigate()
  const [result, setResult] = useState(null)
  const [rawData, setRawData] = useState(null)

  useEffect(() => {
    const stored = sessionStorage.getItem('ecg_analysis_result')
    const raw = sessionStorage.getItem('ecg_raw_data')
    if (stored) setResult(JSON.parse(stored))
    if (raw) setRawData(JSON.parse(raw))
  }, [])

  if (!result) {
    return (
      <div className="flex flex-col items-center justify-center py-20 animate-fade-in">
        <Activity className="w-16 h-16 text-gray-700 mb-4" />
        <h2 className="text-xl font-semibold text-white mb-2">暂无分析结果</h2>
        <p className="text-gray-500 text-sm mb-6">请先上传ECG数据进行分析</p>
        <button onClick={() => navigate('/upload')} className="btn-primary">前往上传</button>
      </div>
    )
  }

  const diag = result.diagnosis
  const features = result.features
  const hr = result.heart_rate
  const waveform = result.waveform
  const patient = result.patient_info
  const overall = diag.overall

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/upload')} className="p-2 rounded-lg hover:bg-gray-800 transition-colors">
            <ArrowLeft className="w-5 h-5 text-gray-400" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-white">诊断结果</h1>
            <p className="text-gray-500 text-sm">
              {patient?.name || '未知'} · {new Date(result.timestamp).toLocaleString('zh-CN')} · 分析ID: {result.analysis_id}
            </p>
          </div>
        </div>
        <button onClick={() => window.print()} className="btn-secondary flex items-center gap-2 text-sm">
          <Download className="w-4 h-4" />
          导出报告
        </button>
      </div>

      {/* Overall Assessment */}
      <div className={`card border-l-4 ${
        overall.risk_level === '高' ? 'border-l-red-500' :
        overall.risk_level === '中' ? 'border-l-amber-500' : 'border-l-green-500'
      }`}>
        <div className="flex items-start gap-4">
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 ${
            overall.risk_level === '高' ? 'bg-red-500/20' :
            overall.risk_level === '中' ? 'bg-amber-500/20' : 'bg-green-500/20'
          }`}>
            {overall.risk_level === '高' ? <AlertTriangle className="w-6 h-6 text-red-400" /> :
             overall.risk_level === '中' ? <AlertTriangle className="w-6 h-6 text-amber-400" /> :
             <CheckCircle className="w-6 h-6 text-green-400" />}
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <h2 className="text-lg font-semibold text-white">综合评估</h2>
              <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full ${
                overall.risk_level === '高' ? 'bg-red-500/20 text-red-400' :
                overall.risk_level === '中' ? 'bg-amber-500/20 text-amber-400' : 'bg-green-500/20 text-green-400'
              }`}>
                {overall.risk_level}风险
              </span>
            </div>
            <p className="text-sm text-gray-300">{overall.conclusion}</p>
            <p className="text-xs text-gray-500 mt-1">{overall.summary}</p>
          </div>
        </div>
      </div>

      {/* ECG Waveform Viewer */}
      <div className="card p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Activity className="w-4 h-4 text-primary-400" />
            ECG波形 · 预处理后
          </h2>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">采样率: {waveform.fs}Hz</span>
            <span className="text-xs text-gray-500">R波: {waveform.r_peaks?.length || 0}个</span>
          </div>
        </div>
        <ECGCanvas
          signal={waveform.processed_signal}
          rPeaks={waveform.r_peaks}
          abnormalBeats={waveform.abnormal_beats}
        />
        <div className="flex items-center gap-4 mt-2 text-[11px] text-gray-600">
          <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-green-500 inline-block rounded"></span>ECG信号</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 bg-red-500 rounded-full inline-block"></span>R波峰值</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 bg-amber-500 rounded-full inline-block"></span>异常心搏</span>
        </div>
      </div>

      {/* Diagnosis List */}
      <div className="card">
        <h2 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <Stethoscope className="w-4 h-4 text-primary-400" />
          诊断详情
        </h2>
        <div className="space-y-3">
          {diag.diagnoses.map((d, i) => (
            <DiagnosisCard key={i} diagnosis={d} />
          ))}
        </div>
      </div>

      {/* Feature Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Heart Rate */}
        <div className="card">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Heart className="w-4 h-4 text-red-400" />
            心率信息
          </h3>
          <div className="space-y-2">
            <FeatureRow label="平均心率" value={`${hr.average} bpm`} />
            <FeatureRow label="最低心率" value={`${hr.min} bpm`} />
            <FeatureRow label="最高心率" value={`${hr.max} bpm`} />
            <FeatureRow label="R波数量" value={`${hr.instantaneous?.length || 0}个`} />
          </div>
        </div>

        {/* Time Domain Features */}
        <div className="card">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Clock className="w-4 h-4 text-blue-400" />
            间期测量
          </h3>
          <div className="space-y-2">
            <FeatureRow label="PR间期" value={features.time_domain?.mean_pr ? `${features.time_domain.mean_pr} ms` : '-'} />
            <FeatureRow label="QRS时限" value={features.time_domain?.mean_qrs ? `${features.time_domain.mean_qrs} ms` : '-'} />
            <FeatureRow label="QT间期" value={features.time_domain?.mean_qt ? `${features.time_domain.mean_qt} ms` : '-'} />
            <FeatureRow label="QTc" value={features.time_domain?.qtc ? `${features.time_domain.qtc} ms` : '-'} />
            <FeatureRow label="ST偏移" value={features.time_domain?.st_deviation !== undefined ? `${features.time_domain.st_deviation}%` : '-'} />
          </div>
        </div>

        {/* HRV Features */}
        <div className="card">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-purple-400" />
            HRV分析
          </h3>
          <div className="space-y-2">
            <FeatureRow label="SDNN" value={features.hrv?.sdnn ? `${features.hrv.sdnn} ms` : '-'} />
            <FeatureRow label="RMSSD" value={features.hrv?.rmssd ? `${features.hrv.rmssd} ms` : '-'} />
            <FeatureRow label="pNN50" value={features.hrv?.pnn50 ? `${features.hrv.pnn50}%` : '-'} />
            <FeatureRow label="平均RR" value={features.hrv?.mean_rr ? `${features.hrv.mean_rr} ms` : '-'} />
          </div>
        </div>
      </div>

      {/* Preprocessing Info */}
      <div className="card">
        <h2 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
          <Info className="w-4 h-4 text-cyan-400" />
          预处理信息
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-3">
          <div className="p-3 rounded-xl bg-gray-800/30">
            <div className="text-xs text-gray-500">原始信号质量</div>
            <div className="flex items-center gap-2 mt-1">
              <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden">
                <div className={`h-full rounded-full ${
                  result.preprocessing.original_sqi.score >= 80 ? 'bg-green-500' :
                  result.preprocessing.original_sqi.score >= 60 ? 'bg-amber-500' : 'bg-red-500'
                }`} style={{width: `${result.preprocessing.original_sqi.score}%`}}></div>
              </div>
              <span className="text-sm font-medium text-white">{result.preprocessing.original_sqi.score}分</span>
            </div>
            <div className="text-xs text-gray-600 mt-1">等级: {result.preprocessing.original_sqi.grade}</div>
          </div>
          <div className="p-3 rounded-xl bg-gray-800/30">
            <div className="text-xs text-gray-500">预处理后质量</div>
            <div className="flex items-center gap-2 mt-1">
              <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden">
                <div className={`h-full rounded-full ${
                  result.preprocessing.processed_sqi.score >= 80 ? 'bg-green-500' :
                  result.preprocessing.processed_sqi.score >= 60 ? 'bg-amber-500' : 'bg-red-500'
                }`} style={{width: `${result.preprocessing.processed_sqi.score}%`}}></div>
              </div>
              <span className="text-sm font-medium text-white">{result.preprocessing.processed_sqi.score}分</span>
            </div>
            <div className="text-xs text-gray-600 mt-1">等级: {result.preprocessing.processed_sqi.grade}</div>
          </div>
        </div>
        <div className="text-xs text-gray-500">
          处理步骤: {result.preprocessing.steps.join(' → ')}
        </div>
      </div>
    </div>
  )
}

function DiagnosisCard({ diagnosis: d }) {
  const [expanded, setExpanded] = useState(false)
  const severityColors = {
    '重': { bg: 'bg-red-500/10', border: 'border-red-500/30', text: 'text-red-400', badge: 'bg-red-500/20 text-red-400' },
    '中': { bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400', badge: 'bg-amber-500/20 text-amber-400' },
    '轻': { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-400', badge: 'bg-blue-500/20 text-blue-400' },
    '无': { bg: 'bg-green-500/10', border: 'border-green-500/30', text: 'text-green-400', badge: 'bg-green-500/20 text-green-400' },
  }
  const colors = severityColors[d.severity] || severityColors['轻']

  return (
    <div className={`rounded-xl border ${colors.bg} ${colors.border} overflow-hidden`}>
      <div
        className="flex items-center justify-between p-4 cursor-pointer hover:bg-white/[0.02] transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          <div className={`w-8 h-8 rounded-lg ${colors.bg} flex items-center justify-center`}>
            {d.severity === '重' ? <AlertTriangle className={`w-4 h-4 ${colors.text}`} /> :
             d.severity === '无' ? <CheckCircle className={`w-4 h-4 ${colors.text}`} /> :
             <Activity className={`w-4 h-4 ${colors.text}`} />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-white">{d.name}</span>
              <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full ${colors.badge}`}>
                {d.severity}
              </span>
              <span className="text-[10px] text-gray-500 bg-gray-800 px-2 py-0.5 rounded-full">
                {d.category}
              </span>
            </div>
            <p className="text-xs text-gray-400 mt-0.5">{d.description}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">置信度 {(d.confidence * 100).toFixed(0)}%</span>
          {expanded ? <ChevronUp className="w-4 h-4 text-gray-500" /> : <ChevronDown className="w-4 h-4 text-gray-500" />}
        </div>
      </div>
      {expanded && (
        <div className="px-4 pb-4 border-t border-white/5 pt-3 space-y-2">
          <div className="flex items-start gap-2 text-xs">
            <span className="text-gray-500 flex-shrink-0">诊断依据:</span>
            <span className="text-gray-300">{d.evidence}</span>
          </div>
          <div className="flex items-start gap-2 text-xs">
            <span className="text-gray-500 flex-shrink-0">临床建议:</span>
            <span className="text-gray-300">{d.recommendation}</span>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-gray-500">置信度:</span>
            <div className="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden max-w-[200px]">
              <div className="h-full bg-primary-500 rounded-full" style={{width: `${d.confidence * 100}%`}}></div>
            </div>
            <span className="text-gray-400">{(d.confidence * 100).toFixed(1)}%</span>
          </div>
        </div>
      )}
    </div>
  )
}

function FeatureRow({ label, value }) {
  return (
    <div className="flex items-center justify-between text-xs">
      <span className="text-gray-500">{label}</span>
      <span className="text-gray-300 font-medium">{value}</span>
    </div>
  )
}

function ECGCanvas({ signal, rPeaks = [], abnormalBeats = [] }) {
  const canvasRef = useRef(null)
  const containerRef = useRef(null)
  const [zoom, setZoom] = useState(1)
  const [offset, setOffset] = useState(0)

  const draw = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas || !signal || signal.length === 0) return

    const container = containerRef.current
    const w = container ? container.offsetWidth : 800
    canvas.width = w * 2
    canvas.height = 260 * 2
    canvas.style.width = w + 'px'
    canvas.style.height = '260px'

    const ctx = canvas.getContext('2d')
    ctx.scale(2, 2)
    const h = 260

    ctx.clearRect(0, 0, w, h)

    // Background
    ctx.fillStyle = '#0a0e17'
    ctx.fillRect(0, 0, w, h)

    // Grid
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.06)'
    ctx.lineWidth = 0.5
    for (let y = 0; y < h; y += 20) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke()
    }
    for (let x = 0; x < w; x += 20) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke()
    }
    // Major grid
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.12)'
    ctx.lineWidth = 0.5
    for (let y = 0; y < h; y += 100) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke()
    }
    for (let x = 0; x < w; x += 100) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke()
    }

    // Calculate visible range
    const visiblePoints = Math.floor(signal.length / zoom)
    const startIdx = Math.floor(offset * (signal.length - visiblePoints))
    const endIdx = Math.min(startIdx + visiblePoints, signal.length)

    const visibleSignal = signal.slice(startIdx, endIdx)

    if (visibleSignal.length === 0) return

    const min = Math.min(...visibleSignal)
    const max = Math.max(...visibleSignal)
    const range = max - min || 1
    const padding = 20
    const plotH = h - padding * 2

    // Draw ECG signal
    ctx.beginPath()
    ctx.strokeStyle = '#22c55e'
    ctx.lineWidth = 1.5
    ctx.shadowColor = '#22c55e'
    ctx.shadowBlur = 3

    for (let i = 0; i < visibleSignal.length; i++) {
      const x = (i / visibleSignal.length) * w
      const y = padding + plotH - ((visibleSignal[i] - min) / range) * plotH
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()
    ctx.shadowBlur = 0

    // Draw R peaks
    const abnormalSet = new Set(abnormalBeats.map(b => b.index))

    rPeaks.forEach(rp => {
      if (rp < startIdx || rp >= endIdx) return
      const localIdx = rp - startIdx
      const x = (localIdx / visibleSignal.length) * w
      const y = padding + plotH - ((signal[rp] - min) / range) * plotH

      if (abnormalSet.has(rp)) {
        // Abnormal beat
        ctx.beginPath()
        ctx.fillStyle = 'rgba(245, 158, 11, 0.8)'
        ctx.arc(x, y, 4, 0, Math.PI * 2)
        ctx.fill()
      } else {
        // Normal R peak
        ctx.beginPath()
        ctx.fillStyle = 'rgba(239, 68, 68, 0.7)'
        ctx.arc(x, y, 3, 0, Math.PI * 2)
        ctx.fill()
      }
    })

    // Draw R peak labels (every Nth peak)
    const labelInterval = Math.max(1, Math.floor(rPeaks.length / 15))
    ctx.font = '9px sans-serif'
    ctx.fillStyle = 'rgba(239, 68, 68, 0.6)'
    rPeaks.forEach((rp, idx) => {
      if (idx % labelInterval !== 0) return
      if (rp < startIdx || rp >= endIdx) return
      const localIdx = rp - startIdx
      const x = (localIdx / visibleSignal.length) * w
      const y = padding + plotH - ((signal[rp] - min) / range) * plotH
      ctx.fillText(`R${idx + 1}`, x - 6, y - 8)
    })

  }, [signal, rPeaks, abnormalBeats, zoom, offset])

  useEffect(() => {
    draw()
  }, [draw])

  useEffect(() => {
    const handleResize = () => draw()
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [draw])

  return (
    <div ref={containerRef} className="relative">
      <canvas ref={canvasRef} className="w-full rounded-xl border border-gray-800" />
      <div className="absolute top-2 right-2 flex items-center gap-1">
        <button onClick={() => setZoom(z => Math.min(z * 1.5, 10))} className="p-1.5 rounded-lg bg-gray-900/80 border border-gray-700 hover:bg-gray-800 transition-colors" title="放大">
          <ZoomIn className="w-3.5 h-3.5 text-gray-400" />
        </button>
        <button onClick={() => setZoom(z => Math.max(z / 1.5, 1))} className="p-1.5 rounded-lg bg-gray-900/80 border border-gray-700 hover:bg-gray-800 transition-colors" title="缩小">
          <ZoomOut className="w-3.5 h-3.5 text-gray-400" />
        </button>
        <button onClick={() => { setZoom(1); setOffset(0); }} className="p-1.5 rounded-lg bg-gray-900/80 border border-gray-700 hover:bg-gray-800 transition-colors" title="重置">
          <Maximize2 className="w-3.5 h-3.5 text-gray-400" />
        </button>
      </div>
      {zoom > 1 && (
        <div className="absolute bottom-2 left-2 right-2">
          <input
            type="range"
            min={0}
            max={100}
            value={offset * 100}
            onChange={e => setOffset(parseInt(e.target.value) / 100)}
            className="w-full h-1 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
          />
        </div>
      )}
    </div>
  )
}
