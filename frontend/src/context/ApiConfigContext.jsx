import { createContext, useContext, useState, useEffect } from 'react'
import { getApiBase } from '../api/client'

const ApiConfigContext = createContext(null)

/** 检测是否在 Tauri 桌面环境（需配置 apiBase 才能请求接口） */
export function isTauriEnv() {
  return typeof window !== 'undefined' && (window.__TAURI__ || window.__TAURI_INTERNALS__)
}

export function ApiConfigProvider({ children }) {
  const [apiBase, setApiBaseState] = useState(() => getApiBase())

  const setApiBase = (value) => {
    const trimmed = (value || '').trim().replace(/\/$/, '')
    if (trimmed) {
      localStorage.setItem('videoS_apiBase', trimmed)
    } else {
      localStorage.removeItem('videoS_apiBase')
    }
    setApiBaseState(trimmed)
  }

  useEffect(() => {
    setApiBaseState(getApiBase())
  }, [])

  /** 桌面环境下未配置 apiBase 时需引导用户填写 */
  const needServerConfig = isTauriEnv() && !apiBase

  const value = { apiBase, setApiBase, needServerConfig }
  return (
    <ApiConfigContext.Provider value={value}>
      {children}
    </ApiConfigContext.Provider>
  )
}

export function useApiConfig() {
  const ctx = useContext(ApiConfigContext)
  if (!ctx) throw new Error('useApiConfig must be used within ApiConfigProvider')
  return ctx
}
