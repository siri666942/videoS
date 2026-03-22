import { TOKEN_KEY } from '@/config'
import { getRuntimeApiBase } from '@/shared/lib/runtime-config'

export function getApiBase() {
  return getRuntimeApiBase()
}

export function getFullUrl(path) {
  if (!path || typeof path !== 'string') return path
  if (path.startsWith('http://') || path.startsWith('https://')) return path
  const base = getApiBase()
  if (!base) return path
  return `${base}${path.startsWith('/') ? path : `/${path}`}`
}

function buildUrl(endpoint) {
  const base = getApiBase()
  return base ? `${base}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}` : endpoint
}

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY)
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  }
  const response = await fetch(buildUrl(endpoint), { ...options, headers })
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(err.detail || '请求失败')
  }
  return response.json()
}

export async function apiAdmin(endpoint, options = {}) {
  const path = endpoint.startsWith('/api/admin') ? endpoint : `/api/admin/${endpoint.replace(/^\//, '')}`
  return apiRequest(path, options)
}

export async function apiUpload(endpoint, formData) {
  const token = localStorage.getItem(TOKEN_KEY)
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const response = await fetch(buildUrl(endpoint), {
    method: 'POST',
    body: formData,
    headers,
  })
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(err.detail || '请求失败')
  }
  return response.json()
}
