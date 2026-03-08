import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import SearchTab from '../components/SearchTab'
import UploadTab from '../components/UploadTab'
import StatsTab from '../components/StatsTab'
import SettingsTab from '../components/SettingsTab'
import Sidebar from '../components/Layout/Sidebar'
import MainHeader from '../components/Layout/MainHeader'
import { motion, AnimatePresence } from 'framer-motion'

const tabs = [
  { id: 'search', label: '智能搜索', component: SearchTab },
  { id: 'upload', label: '上传构建', component: UploadTab },
  { id: 'stats', label: '统计概览', component: StatsTab },
  { id: 'settings', label: '系统设置', component: SettingsTab },
]

export default function Main() {
  const { user, logout } = useAuth()
  const [tab, setTab] = useState('search')

  const TabComponent = tabs.find((t) => t.id === tab)?.component

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar currentTab={tab} onTabChange={setTab} onLogout={logout} />
      <div className="flex flex-1 flex-col min-w-0">
        <MainHeader username={user?.username} />
        <main className="flex-1 overflow-auto p-6">
          <AnimatePresence mode="wait">
            {TabComponent && (
              <motion.div
                key={tab}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.2 }}
              >
                <TabComponent onStatsRefresh={() => setTab('stats')} />
              </motion.div>
            )}
          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}
