/** 获取 API 根地址：优先 localStorage（桌面 App 用户配置），其次构建时 VITE_API_BASE，默认 '' 兼容网页版 */
export function getApiBase() {
  const stored = localStorage.getItem('videoS_apiBase')
  if (stored != null && stored.trim() !== '') return stored.trim().replace(/\/$/, '')
  const env = import.meta.env.VITE_API_BASE
  return (typeof env === 'string' && env.trim() !== '') ? env.trim().replace(/\/$/, '') : ''
}

/** 将相对路径转为完整 URL（用于视频流、下载等） */
export function getFullUrl(path) {
  if (!path || typeof path !== 'string') return path
  if (path.startsWith('http://') || path.startsWith('https://')) return path
  const base = getApiBase()
  if (!base) return path
  return `${base}${path.startsWith('/') ? path : '/' + path}`
}

export async function apiRequest(endpoint, options = {}) {
  const base = getApiBase()
  const url = base ? `${base}${endpoint.startsWith('/') ? endpoint : '/' + endpoint}` : endpoint
  const token = localStorage.getItem('videoS_token')
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  }
  const response = await fetch(url, { ...options, headers })
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(err.detail || '请求失败')
  }
  return response.json()
}

/** 监控后台 API（需登录） */
export async function apiAdmin(endpoint, options = {}) {
  const path = endpoint.startsWith('/api/admin') ? endpoint : `/api/admin/${endpoint.replace(/^\//, '')}`
  return apiRequest(path, options)
}

export async function apiUpload(endpoint, formData) {
  const base = getApiBase()
  const url = base ? `${base}${endpoint.startsWith('/') ? endpoint : '/' + endpoint}` : endpoint
  const token = localStorage.getItem('videoS_token')
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const response = await fetch(url, {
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
