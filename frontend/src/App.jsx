import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import { useApiConfig } from './context/ApiConfigContext'
import Login from './pages/Login'
import Register from './pages/Register'
import Main from './pages/Main'
import Monitor from './pages/Monitor'
import ServerConfig from './pages/ServerConfig'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="loading-screen">加载中...</div>
  if (!user) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  const { needServerConfig } = useApiConfig()

  return (
    <Routes>
      <Route path="/server-config" element={<ServerConfig />} />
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
                <Main />
              </ProtectedRoute>
            }
          />
          <Route
            path="/monitor"
            element={
              <ProtectedRoute>
                <Monitor />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </>
      )}
    </Routes>
  )
}
