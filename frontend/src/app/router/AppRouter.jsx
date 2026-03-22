import { Navigate, Route, Routes } from 'react-router-dom'
import { useApiConfig } from '@/app/providers/ApiConfigProvider'
import MainPage from '@/app/pages/MainPage'
import { useAuth } from '@/features/auth/context/AuthContext'
import Login from '@/features/auth/pages/Login'
import Register from '@/features/auth/pages/Register'
import MonitorPage from '@/features/monitor/pages/MonitorPage'
import ServerConfigPage from '@/features/system/pages/ServerConfigPage'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="loading-screen">加载中...</div>
  if (!user) return <Navigate to="/login" replace />
  return children
}

export function AppRouter() {
  const { needServerConfig } = useApiConfig()

  return (
    <Routes>
      <Route path="/server-config" element={<ServerConfigPage />} />
      {needServerConfig ? (
        <Route path="*" element={<Navigate to="/server-config" replace />} />
      ) : (
        <>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <MainPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/monitor"
            element={
              <ProtectedRoute>
                <MonitorPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </>
      )}
    </Routes>
  )
}
