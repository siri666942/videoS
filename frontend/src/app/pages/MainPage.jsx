import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuth } from '@/features/auth/context/AuthContext'
import SearchTab from '@/features/search/components/SearchTab'
import UploadTab from '@/features/upload/components/UploadTab'
import StatsTab from '@/features/stats/components/StatsTab'
import SettingsTab from '@/features/settings/components/SettingsTab'
import Sidebar from '@/shared/layout/Sidebar'
import MainHeader from '@/shared/layout/MainHeader'

const tabs = [
  { id: 'search', label: '智能搜索', component: SearchTab },
  { id: 'upload', label: '上传构建', component: UploadTab },
  { id: 'stats', label: '统计概览', component: StatsTab },
  { id: 'settings', label: '系统设置', component: SettingsTab },
]

export default function MainPage() {
  const { user, logout } = useAuth()
  const [tab, setTab] = useState('search')

  const TabComponent = tabs.find((t) => t.id === tab)?.component

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar currentTab={tab} onTabChange={setTab} onLogout={logout} />
      <div className="flex min-w-0 flex-1 flex-col">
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
