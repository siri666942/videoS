const API_BASE = ''

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('videoS_token')
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  }
  const response = await fetch(`${API_BASE}${endpoint}`, { ...options, headers })
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(err.detail || '请求失败')
  }
  return response.json()
}

export async function apiUpload(endpoint, formData) {
  const token = localStorage.getItem('videoS_token')
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const response = await fetch(`${API_BASE}${endpoint}`, {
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
