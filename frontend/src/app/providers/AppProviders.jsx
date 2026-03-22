import { BrowserRouter } from 'react-router-dom'
import { ApiConfigProvider } from '@/app/providers/ApiConfigProvider'
import { AuthProvider } from '@/features/auth/context/AuthContext'

export function AppProviders({ children }) {
  return (
    <BrowserRouter>
      <ApiConfigProvider>
        <AuthProvider>{children}</AuthProvider>
      </ApiConfigProvider>
    </BrowserRouter>
  )
}
