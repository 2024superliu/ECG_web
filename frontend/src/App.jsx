import React, { useState } from 'react'
import { BrowserRouter, Routes, Route, NavLink, useLocation } from 'react-router-dom'
import { Activity, Upload, BarChart3, History, Heart, FileText, Menu, X } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import UploadPage from './pages/UploadPage'
import Analysis from './pages/Analysis'
import HistoryPage from './pages/HistoryPage'

const navItems = [
  { path: '/', label: '首页概览', icon: BarChart3 },
  { path: '/upload', label: '上传分析', icon: Upload },
  { path: '/analysis', label: '诊断结果', icon: Activity },
  { path: '/history', label: '历史记录', icon: History },
]

function Sidebar({ collapsed, setCollapsed }) {
  const location = useLocation()

  return (
    <aside className={`fixed left-0 top-0 h-full z-50 transition-all duration-300 ${collapsed ? 'w-[72px]' : 'w-64'} bg-gray-900/80 backdrop-blur-xl border-r border-gray-800 flex flex-col`}>
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 h-16 border-b border-gray-800">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-500 to-pink-600 flex items-center justify-center flex-shrink-0">
          <Heart className="w-5 h-5 text-white" />
        </div>
        {!collapsed && (
          <div className="overflow-hidden">
            <h1 className="text-lg font-bold text-white leading-tight">ECG诊断</h1>
            <p className="text-[10px] text-gray-500 leading-tight">智能心电分析系统</p>
          </div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="ml-auto text-gray-500 hover:text-white transition-colors"
        >
          {collapsed ? <Menu className="w-5 h-5" /> : <X className="w-5 h-5" />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-3 space-y-1">
        {navItems.map(item => {
          const Icon = item.icon
          const isActive = location.pathname === item.path
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 group ${
                isActive
                  ? 'bg-primary-600/20 text-primary-400 border border-primary-500/30'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800/50 border border-transparent'
              }`}
              title={collapsed ? item.label : undefined}
            >
              <Icon className={`w-5 h-5 flex-shrink-0 ${isActive ? 'text-primary-400' : 'text-gray-500 group-hover:text-white'}`} />
              {!collapsed && <span className="text-sm font-medium">{item.label}</span>}
            </NavLink>
          )
        })}
      </nav>

      {/* Footer */}
      {!collapsed && (
        <div className="px-5 py-4 border-t border-gray-800">
          <div className="flex items-center gap-2 text-xs text-gray-600">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
            <span>系统运行中</span>
          </div>
          <p className="text-[10px] text-gray-700 mt-1">v1.0.0 · 规则引擎</p>
        </div>
      )}
    </aside>
  )
}

function PageRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/upload" element={<UploadPage />} />
      <Route path="/analysis" element={<Analysis />} />
      <Route path="/history" element={<HistoryPage />} />
    </Routes>
  )
}

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-950 ecg-grid-bg">
        <Sidebar collapsed={sidebarCollapsed} setCollapsed={setSidebarCollapsed} />
        <main className={`transition-all duration-300 ${sidebarCollapsed ? 'ml-[72px]' : 'ml-64'}`}>
          <div className="p-6 max-w-[1400px] mx-auto">
            <PageRoutes />
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}
