import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Activity, AlertTriangle, CheckCircle, TrendingUp, Upload, Heart, Zap, BarChart3 } from 'lucide-react'
import { getStats, getHistory } from '../utils/api'

export default function Dashboard() {
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [recent, setRecent] = useState([])

  useEffect(() => {
    getStats().then(setStats).catch(() => {})
    getHistory().then(d => setRecent(d.history?.slice(0, 5) || [])).catch(() => {})
  }, [])

  const statCards = [
    { label: '总分析数', value: stats?.total_analyses ?? 0, icon: BarChart3, color: 'from-blue-500 to-cyan-500', bg: 'bg-blue-500/10' },
    { label: '异常检出', value: stats?.abnormal_cases ?? 0, icon: AlertTriangle, color: 'from-amber-500 to-orange-500', bg: 'bg-amber-500/10' },
    { label: '正常心电', value: stats?.normal_cases ?? 0, icon: CheckCircle, color: 'from-green-500 to-emerald-500', bg: 'bg-green-500/10' },
    { label: '异常率', value: `${stats?.abnormal_rate ?? 0}%`, icon: TrendingUp, color: 'from-purple-500 to-pink-500', bg: 'bg-purple-500/10' },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">系统概览</h1>
          <p className="text-gray-500 text-sm mt-1">ECG自动诊断系统 · 实时监控</p>
        </div>
        <button onClick={() => navigate('/upload')} className="btn-primary flex items-center gap-2">
          <Upload className="w-4 h-4" />
          开始分析
        </button>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, i) => {
          const Icon = card.icon
          return (
            <div key={i} className="card-hover group cursor-default">
              <div className="flex items-center justify-between mb-3">
                <div className={`w-10 h-10 rounded-xl ${card.bg} flex items-center justify-center`}>
                  <Icon className={`w-5 h-5 bg-gradient-to-r ${card.color} bg-clip-text`} style={{color: '#fff'}} />
                </div>
              </div>
              <div className="text-2xl font-bold text-white mb-1">{card.value}</div>
              <div className="text-sm text-gray-500">{card.label}</div>
            </div>
          )
        })}
      </div>

      {/* Quick Actions */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4">快速操作</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button onClick={() => navigate('/upload')} className="flex items-center gap-4 p-4 rounded-xl bg-gradient-to-r from-primary-600/10 to-primary-500/5 border border-primary-500/20 hover:border-primary-500/50 transition-all group">
            <div className="w-12 h-12 rounded-xl bg-primary-600/20 flex items-center justify-center group-hover:bg-primary-600/30 transition-colors">
              <Upload className="w-6 h-6 text-primary-400" />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">上传ECG数据</div>
              <div className="text-xs text-gray-500">支持CSV/TXT文件或在线生成</div>
            </div>
          </button>

          <button onClick={() => navigate('/analysis')} className="flex items-center gap-4 p-4 rounded-xl bg-gradient-to-r from-green-600/10 to-green-500/5 border border-green-500/20 hover:border-green-500/50 transition-all group">
            <div className="w-12 h-12 rounded-xl bg-green-600/20 flex items-center justify-center group-hover:bg-green-600/30 transition-colors">
              <Activity className="w-6 h-6 text-green-400" />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">查看诊断结果</div>
              <div className="text-xs text-gray-500">波形标注与AI诊断详情</div>
            </div>
          </button>

          <button onClick={() => navigate('/history')} className="flex items-center gap-4 p-4 rounded-xl bg-gradient-to-r from-purple-600/10 to-purple-500/5 border border-purple-500/20 hover:border-purple-500/50 transition-all group">
            <div className="w-12 h-12 rounded-xl bg-purple-600/20 flex items-center justify-center group-hover:bg-purple-600/30 transition-colors">
              <Heart className="w-6 h-6 text-purple-400" />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">历史记录</div>
              <div className="text-xs text-gray-500">查看过去的分析与诊断</div>
            </div>
          </button>
        </div>
      </div>

      {/* Recent Analysis */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">最近分析</h2>
          {recent.length > 0 && (
            <button onClick={() => navigate('/history')} className="text-sm text-primary-400 hover:text-primary-300 transition-colors">
              查看全部 →
            </button>
          )}
        </div>

        {recent.length === 0 ? (
          <div className="text-center py-12">
            <Zap className="w-12 h-12 text-gray-700 mx-auto mb-3" />
            <p className="text-gray-500 text-sm">暂无分析记录</p>
            <p className="text-gray-600 text-xs mt-1">上传ECG数据开始第一次分析</p>
          </div>
        ) : (
          <div className="space-y-3">
            {recent.map(item => (
              <div key={item.id} className="flex items-center justify-between p-3 rounded-xl bg-gray-800/30 border border-gray-800 hover:border-gray-700 transition-all">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${
                    item.risk_level === '高' ? 'bg-red-500' :
                    item.risk_level === '中' ? 'bg-amber-500' : 'bg-green-500'
                  }`}></div>
                  <div>
                    <div className="text-sm text-white">{item.patient_name}</div>
                    <div className="text-xs text-gray-500">{new Date(item.timestamp).toLocaleString('zh-CN')}</div>
                  </div>
                </div>
                <div className="text-right">
                  <div className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                    item.risk_level === '高' ? 'bg-red-500/20 text-red-400' :
                    item.risk_level === '中' ? 'bg-amber-500/20 text-amber-400' : 'bg-green-500/20 text-green-400'
                  }`}>
                    {item.risk_level}风险
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Feature Overview */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4">系统功能</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { icon: '🔬', title: '信号预处理', desc: '滤波、去噪、质量评估' },
            { icon: '💓', title: 'QRS检测', desc: 'Pan-Tompkins算法' },
            { icon: '🧠', title: 'AI诊断', desc: '规则引擎+特征分析' },
            { icon: '📊', title: 'HRV分析', desc: '心率变异性评估' },
            { icon: '📋', title: '自动报告', desc: '结构化诊断报告' },
            { icon: '⚡', title: '实时分析', desc: '秒级完成全量分析' },
            { icon: '🎯', title: '多标签诊断', desc: '支持多种异常共存' },
            { icon: '🔒', title: '数据安全', desc: '本地处理，隐私保护' },
          ].map((item, i) => (
            <div key={i} className="p-3 rounded-xl bg-gray-800/30 border border-gray-800 text-center">
              <div className="text-2xl mb-2">{item.icon}</div>
              <div className="text-sm font-medium text-white">{item.title}</div>
              <div className="text-[11px] text-gray-500 mt-0.5">{item.desc}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
