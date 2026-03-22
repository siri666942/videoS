import { createContext, useContext, useEffect, useState } from 'react'
import {
  getRuntimeApiBase,
  isTauriEnv,
  setStoredApiBase,
} from '@/shared/lib/runtime-config'

const ApiConfigContext = createContext(null)

export function ApiConfigProvider({ children }) {
  const [apiBase, setApiBaseState] = useState(() => getRuntimeApiBase())

  const refreshApiBase = () => {
    setApiBaseState(getRuntimeApiBase())
  }

  const setApiBase = (value) => {
    setStoredApiBase(value)
    refreshApiBase()
  }

  useEffect(() => {
    refreshApiBase()
  }, [])

  const needServerConfig = isTauriEnv() && !apiBase

  return (
    <ApiConfigContext.Provider value={{ apiBase, setApiBase, needServerConfig }}>
      {children}
    </ApiConfigContext.Provider>
  )
}

export function useApiConfig() {
  const ctx = useContext(ApiConfigContext)
  if (!ctx) throw new Error('useApiConfig must be used within ApiConfigProvider')
  return ctx
}
