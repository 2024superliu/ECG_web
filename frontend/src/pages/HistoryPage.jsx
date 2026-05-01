import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { History, AlertTriangle, CheckCircle, Clock, ChevronRight, Trash2 } from 'lucide-react'
import { getHistory, getHistoryDetail } from '../utils/api'

export default function HistoryPage() {
  const navigate = useNavigate()
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadHistory()
  }, [])

  const loadHistory = async () => {
    setLoading(true)
    try {
      const data = await getHistory()
      setHistory(data.history || [])
    } catch (e) {
      console.error('Failed to load history:', e)
    }
    setLoading(false)
  }

  const handleViewDetail = async (id) => {
    try {
      const result = await getHistoryDetail(id)
      sessionStorage.setItem('ecg_analysis_result', JSON.stringify(result))
      navigate('/analysis')
    } catch (e) {
      console.error('Failed to load detail:', e)
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">历史记录</h1>
        <p className="text-gray-500 text-sm mt-1">查看所有历史ECG分析记录</p>
      </div>

      {loading ? (
        <div className="card flex items-center justify-center py-12">
          <div className="w-8 h-8 border-2 border-primary-600/20 border-t-primary-500 rounded-full animate-spin"></div>
        </div>
      ) : history.length === 0 ? (
        <div className="card flex flex-col items-center justify-center py-16">
          <History className="w-16 h-16 text-gray-700 mb-4" />
          <h2 className="text-lg font-semibold text-white mb-2">暂无记录</h2>
          <p className="text-gray-500 text-sm mb-6">开始分析ECG数据后，记录将显示在这里</p>
          <button onClick={() => navigate('/upload')} className="btn-primary">开始分析</button>
        </div>
      ) : (
        <div className="space-y-3">
          {history.map(item => (
            <div
              key={item.id}
              onClick={() => handleViewDetail(item.id)}
              className="card-hover cursor-pointer group"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                    item.risk_level === '高' ? 'bg-red-500/10' :
                    item.risk_level === '中' ? 'bg-amber-500/10' : 'bg-green-500/10'
                  }`}>
                    {item.risk_level === '高' ? <AlertTriangle className="w-5 h-5 text-red-400" /> :
                     item.risk_level === '中' ? <AlertTriangle className="w-5 h-5 text-amber-400" /> :
                     <CheckCircle className="w-5 h-5 text-green-400" />}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-white">{item.patient_name}</span>
                      <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full ${
                        item.risk_level === '高' ? 'bg-red-500/20 text-red-400' :
                        item.risk_level === '中' ? 'bg-amber-500/20 text-amber-400' : 'bg-green-500/20 text-green-400'
                      }`}>
                        {item.risk_level}风险
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-1 max-w-lg truncate">{item.diagnosis_summary}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="flex items-center gap-1 text-xs text-gray-500">
                      <Clock className="w-3 h-3" />
                      {new Date(item.timestamp).toLocaleString('zh-CN')}
                    </div>
                    <div className="text-[10px] text-gray-600 mt-0.5">ID: {item.id}</div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-gray-600 group-hover:text-primary-400 transition-colors" />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
