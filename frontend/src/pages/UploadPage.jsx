import React, { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, Play, Loader2, AlertCircle, CheckCircle, ChevronDown, ServerOff, Wifi, Activity } from 'lucide-react'
import { fetchSamples, generateSample, uploadFile, analyzeECG } from '../utils/api'

export default function UploadPage() {
  const navigate = useNavigate()
  const [samples, setSamples] = useState([])
  const [selectedSample, setSelectedSample] = useState('normal')
  const [patientName, setPatientName] = useState('')
  const [patientAge, setPatientAge] = useState('')
  const [patientGender, setPatientGender] = useState('')
  const [loading, setLoading] = useState(false)
  const [step, setStep] = useState('select')
  const [ecgData, setEcgData] = useState(null)
  const [error, setError] = useState('')
  const [backendOnline, setBackendOnline] = useState(true)

  // 多导联相关
  const [allLeads, setAllLeads] = useState({})
  const [leadNames, setLeadNames] = useState([])
  const [selectedLead, setSelectedLead] = useState('')
  const [numLeads, setNumLeads] = useState(1)

  useEffect(() => {
    // 检查后端是否在线
    fetch('/api/health')
      .then(r => r.json())
      .then(() => {
        setBackendOnline(true)
        return fetchSamples()
      })
      .then(d => setSamples(d.samples || []))
      .catch(() => {
        setBackendOnline(false)
        setError('后端服务未启动，请先运行: cd backend && python main.py')
      })
  }, [])

  const handleLoadSample = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await generateSample(selectedSample)
      setEcgData(data)
      setAllLeads({ 'I': data.signal })
      setLeadNames(['I'])
      setSelectedLead('I')
      setNumLeads(1)
      setStep('preview')
    } catch (e) {
      setError('生成示例数据失败：' + e.message)
    }
    setLoading(false)
  }

  const handleFileUpload = async (e) => {
    const files = e.target.files
    if (!files || files.length === 0) return

    setLoading(true)
    setError('')

    try {
      const file = files[0]
      const filename = file.name.toLowerCase()

      if (filename.endsWith('.dat') || filename.endsWith('.hea')) {
        // WFDB格式：需要.dat和.hea配对
        let datFile = null
        let heaFile = null

        for (const f of files) {
          if (f.name.toLowerCase().endsWith('.dat')) datFile = f
          if (f.name.toLowerCase().endsWith('.hea')) heaFile = f
        }

        if (!heaFile) {
          setError('WFDB格式需要.hea头文件，请同时选择.dat和.hea文件')
          setLoading(false)
          return
        }

        const formData = new FormData()
        formData.append('file', heaFile)
        if (datFile) formData.append('dat_file', datFile)

        const res = await fetch('/api/upload', { method: 'POST', body: formData })
        if (!res.ok) {
          const err = await res.json()
          throw new Error(err.detail || '上传失败')
        }
        const data = await res.json()
        processUploadedData(data, file.name)
      } else {
        // 普通文本格式
        const data = await uploadFile(file)
        processUploadedData(data, file.name)
      }
    } catch (err) {
      setError('文件上传失败：' + (err.message || '未知错误'))
    }
    setLoading(false)
    e.target.value = ''
  }

  const processUploadedData = (data, filename) => {
    if (data.leads) {
      // 多导联数据
      setAllLeads(data.leads)
      setLeadNames(data.lead_names || Object.keys(data.leads))
      setNumLeads(data.num_leads || Object.keys(data.leads).length)

      // 默认选择第I导联或第一个可用导联
      const defaultLead = data.lead_names?.[0] || Object.keys(data.leads)[0]
      setSelectedLead(defaultLead)

      setEcgData({
        signal: data.leads[defaultLead],
        fs: data.fs || 500,
        filename,
        total_points: data.num_points,
        duration: data.duration,
        num_leads: data.num_leads,
        lead_names: data.lead_names,
        warning: data.warning,
      })
    } else if (data.signal) {
      // 单导联数据
      setAllLeads({ 'I': data.signal })
      setLeadNames(['I'])
      setSelectedLead('I')
      setNumLeads(1)

      setEcgData({
        signal: data.signal,
        fs: data.fs || 500,
        filename,
        total_points: data.total_points || data.signal.length,
      })
    }
    setStep('preview')
  }

  const handleLeadChange = (lead) => {
    setSelectedLead(lead)
    if (allLeads[lead]) {
      setEcgData(prev => ({
        ...prev,
        signal: allLeads[lead],
      }))
    }
  }

  const handleAnalyze = async () => {
    if (!ecgData?.signal) return
    setStep('analyzing')
    setLoading(true)
    setError('')
    try {
      const result = await analyzeECG({
        signal: ecgData.signal,
        fs: ecgData.fs || 500,
        patientName,
        patientAge: patientAge ? parseInt(patientAge) : null,
        patientGender,
        leadName: selectedLead,
      })
      sessionStorage.setItem('ecg_analysis_result', JSON.stringify(result))
      sessionStorage.setItem('ecg_raw_data', JSON.stringify(ecgData))
      setStep('done')
      setTimeout(() => navigate('/analysis'), 1200)
    } catch (e) {
      setError('分析失败：' + e.message)
      setStep('preview')
    }
    setLoading(false)
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">上传与分析</h1>
        <p className="text-gray-500 text-sm mt-1">上传ECG数据或选择示例数据进行智能诊断</p>
      </div>

      {/* Backend offline warning */}
      {!backendOnline && (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-red-500/10 border border-red-500/30">
          <ServerOff className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm text-red-400 font-medium">后端服务未启动</p>
            <p className="text-xs text-red-400/70 mt-1">请在终端中运行以下命令启动后端：</p>
            <code className="block mt-2 px-3 py-2 bg-black/30 rounded-lg text-xs text-red-300 font-mono">
              cd backend && pip install -r requirements.txt && python main.py
            </code>
          </div>
        </div>
      )}

      {/* Step Indicator */}
      <div className="flex items-center gap-2 text-sm">
        {[
          { key: 'select', label: '选择数据' },
          { key: 'preview', label: '预览确认' },
          { key: 'analyzing', label: '分析中' },
          { key: 'done', label: '完成' },
        ].map((s, i) => (
          <React.Fragment key={s.key}>
            <div className={`flex items-center gap-1.5 px-3 py-1 rounded-full ${
              step === s.key ? 'bg-primary-600/20 text-primary-400 border border-primary-500/30' :
              ['preview','analyzing','done'].indexOf(step) > ['select','preview','analyzing','done'].indexOf(s.key)
                ? 'bg-green-600/20 text-green-400 border border-green-500/30'
                : 'bg-gray-800/50 text-gray-500 border border-gray-800'
            }`}>
              {['preview','analyzing','done'].indexOf(step) > ['select','preview','analyzing','done'].indexOf(s.key)
                ? <CheckCircle className="w-3.5 h-3.5" />
                : <span className="w-4 text-center">{i + 1}</span>}
              <span>{s.label}</span>
            </div>
            {i < 3 && <div className="w-6 h-px bg-gray-700"></div>}
          </React.Fragment>
        ))}
      </div>

      {/* Step 1: Data Selection */}
      {step === 'select' && (
        <div className="space-y-4">
          {/* Sample Data */}
          <div className="card">
            <h2 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
              <Play className="w-4 h-4 text-primary-400" />
              示例数据
            </h2>
            <p className="text-sm text-gray-500 mb-4">选择预设的心电图类型快速体验系统功能</p>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-4">
              {samples.map(s => (
                <button
                  key={s.id}
                  onClick={() => setSelectedSample(s.id)}
                  className={`p-3 rounded-xl border text-left transition-all ${
                    selectedSample === s.id
                      ? 'border-primary-500 bg-primary-600/10 shadow-lg shadow-primary-500/10'
                      : 'border-gray-800 bg-gray-800/30 hover:border-gray-700'
                  }`}
                >
                  <div className="text-sm font-medium text-white">{s.name}</div>
                  <div className="text-xs text-gray-500 mt-1">{s.description}</div>
                </button>
              ))}
            </div>
            <button onClick={handleLoadSample} disabled={loading || !backendOnline} className="btn-primary w-full flex items-center justify-center gap-2">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              加载示例数据
            </button>
          </div>

          {/* File Upload */}
          <div className="card">
            <h2 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
              <FileText className="w-4 h-4 text-green-400" />
              文件上传
            </h2>

            {/* Format guide */}
            <div className="mb-4 p-3 rounded-xl bg-gray-800/30 border border-gray-800">
              <p className="text-xs text-gray-400 font-medium mb-2">支持的文件格式：</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs text-gray-500">
                <div className="flex items-start gap-2">
                  <span className="text-green-400 mt-0.5">-</span>
                  <div>
                    <span className="text-gray-300">CSV / TXT / TSV</span>
                    <span> — 单导联或多导联文本数据</span>
                    <p className="text-gray-600 mt-0.5">每行一个数据点，或逗号/制表符分隔多列</p>
                  </div>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-blue-400 mt-0.5">-</span>
                  <div>
                    <span className="text-gray-300">WFDB (.dat + .hea)</span>
                    <span> — PTB-XL等标准格式</span>
                    <p className="text-gray-600 mt-0.5">12导联二进制数据 + 头文件，需同时选择两个文件</p>
                  </div>
                </div>
              </div>
            </div>

            <label className="flex flex-col items-center justify-center w-full h-36 border-2 border-dashed border-gray-700 rounded-xl cursor-pointer hover:border-primary-500/50 hover:bg-primary-600/5 transition-all">
              <Upload className="w-8 h-8 text-gray-600 mb-2" />
              <span className="text-sm text-gray-500">点击选择文件</span>
              <span className="text-xs text-gray-600 mt-1">支持单文件或批量选择(.dat+.hea)</span>
              <input
                type="file"
                accept=".csv,.txt,.tsv,.dat,.hea"
                multiple
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>
          </div>
        </div>
      )}

      {/* Step 2: Preview */}
      {step === 'preview' && ecgData && (
        <div className="space-y-4">
          {/* Multi-lead selector */}
          {numLeads > 1 && (
            <div className="card">
              <h2 className="text-base font-semibold text-white mb-3">导联选择</h2>
              <p className="text-xs text-gray-500 mb-3">共 {numLeads} 个导联，请选择要分析的导联</p>
              <div className="flex flex-wrap gap-2">
                {leadNames.map(name => (
                  <button
                    key={name}
                    onClick={() => handleLeadChange(name)}
                    className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                      selectedLead === name
                        ? 'bg-primary-600 text-white'
                        : 'bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-white'
                    }`}
                  >
                    {name}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Patient Info */}
          <div className="card">
            <h2 className="text-base font-semibold text-white mb-3">患者信息（可选）</h2>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="text-xs text-gray-500 mb-1 block">姓名</label>
                <input
                  type="text"
                  value={patientName}
                  onChange={e => setPatientName(e.target.value)}
                  placeholder="输入姓名"
                  className="input-field w-full text-sm"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">年龄</label>
                <input
                  type="number"
                  value={patientAge}
                  onChange={e => setPatientAge(e.target.value)}
                  placeholder="年龄"
                  className="input-field w-full text-sm"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">性别</label>
                <select
                  value={patientGender}
                  onChange={e => setPatientGender(e.target.value)}
                  className="input-field w-full text-sm"
                >
                  <option value="">未选择</option>
                  <option value="男">男</option>
                  <option value="女">女</option>
                </select>
              </div>
            </div>
          </div>

          {/* Data Preview */}
          <div className="card">
            <h2 className="text-base font-semibold text-white mb-3">数据预览</h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
              <div className="p-3 rounded-xl bg-gray-800/30 border border-gray-800">
                <div className="text-xs text-gray-500">数据源</div>
                <div className="text-sm font-medium text-white mt-1 truncate">{ecgData.filename || ecgData.name || '示例数据'}</div>
              </div>
              <div className="p-3 rounded-xl bg-gray-800/30 border border-gray-800">
                <div className="text-xs text-gray-500">采样率</div>
                <div className="text-sm font-medium text-white mt-1">{ecgData.fs} Hz</div>
              </div>
              <div className="p-3 rounded-xl bg-gray-800/30 border border-gray-800">
                <div className="text-xs text-gray-500">数据点数</div>
                <div className="text-sm font-medium text-white mt-1">{(ecgData.total_points || ecgData.signal?.length || 0).toLocaleString()}</div>
              </div>
              <div className="p-3 rounded-xl bg-gray-800/30 border border-gray-800">
                <div className="text-xs text-gray-500">导联</div>
                <div className="text-sm font-medium text-white mt-1">{numLeads > 1 ? `${numLeads}导联 · ${selectedLead}` : '单导联'}</div>
              </div>
            </div>

            {ecgData.warning && (
              <div className="flex items-center gap-2 p-2 mb-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-400">
                <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
                {ecgData.warning}
              </div>
            )}

            {/* Mini waveform preview */}
            <div className="h-32 rounded-xl bg-gray-950 border border-gray-800 overflow-hidden p-2">
              <MiniWaveform signal={ecgData.signal} />
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex gap-3">
            <button onClick={() => { setStep('select'); setEcgData(null); setAllLeads({}); }} className="btn-secondary flex-1">
              返回重新选择
            </button>
            <button onClick={handleAnalyze} disabled={loading} className="btn-primary flex-1 flex items-center justify-center gap-2">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
              开始智能分析
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Analyzing */}
      {step === 'analyzing' && (
        <div className="card flex flex-col items-center justify-center py-16">
          <div className="relative">
            <div className="w-20 h-20 rounded-full border-4 border-primary-600/20 border-t-primary-500 animate-spin"></div>
            <Activity className="w-8 h-8 text-primary-400 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
          </div>
          <h2 className="text-lg font-semibold text-white mt-6">AI分析中...</h2>
          <p className="text-sm text-gray-500 mt-2">正在进行信号预处理、QRS检测、特征提取与智能诊断</p>
          <div className="flex items-center gap-6 mt-6 text-xs text-gray-600">
            <span className="flex items-center gap-1"><CheckCircle className="w-3 h-3 text-green-500" />信号预处理</span>
            <span className="flex items-center gap-1"><CheckCircle className="w-3 h-3 text-green-500" />QRS检测</span>
            <span className="flex items-center gap-1"><Loader2 className="w-3 h-3 text-primary-400 animate-spin" />特征提取</span>
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full border border-gray-600"></span>诊断分析</span>
          </div>
        </div>
      )}

      {/* Step 4: Done */}
      {step === 'done' && (
        <div className="card flex flex-col items-center justify-center py-16">
          <div className="w-16 h-16 rounded-full bg-green-500/20 flex items-center justify-center mb-4">
            <CheckCircle className="w-8 h-8 text-green-400" />
          </div>
          <h2 className="text-lg font-semibold text-white">分析完成</h2>
          <p className="text-sm text-gray-500 mt-2">正在跳转到诊断结果页面...</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}
    </div>
  )
}

function MiniWaveform({ signal }) {
  if (!signal || signal.length === 0) return null

  const canvasRef = React.useRef(null)

  React.useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    const w = canvas.width = canvas.offsetWidth * 2
    const h = canvas.height = canvas.offsetHeight * 2

    ctx.clearRect(0, 0, w, h)

    const min = Math.min(...signal)
    const max = Math.max(...signal)
    const range = max - min || 1

    // Draw grid
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.08)'
    ctx.lineWidth = 1
    for (let y = 0; y < h; y += 20) {
      ctx.beginPath()
      ctx.moveTo(0, y)
      ctx.lineTo(w, y)
      ctx.stroke()
    }

    // Draw signal
    ctx.beginPath()
    ctx.strokeStyle = '#22c55e'
    ctx.lineWidth = 1.5
    ctx.shadowColor = '#22c55e'
    ctx.shadowBlur = 4

    const displayStep = Math.max(1, Math.floor(signal.length / 2000))

    for (let i = 0; i < signal.length; i += displayStep) {
      const x = (i / signal.length) * w
      const y = h - ((signal[i] - min) / range) * (h - 10) - 5
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()
  }, [signal])

  return <canvas ref={canvasRef} className="w-full h-full" style={{ imageRendering: 'auto' }} />
}
