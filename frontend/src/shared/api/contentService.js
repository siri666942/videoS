import { apiRequest, apiUpload } from './client'

export function searchContent(query, topK) {
  return apiRequest('/api/search', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: topK }),
  })
}

export function uploadVideo(formData) {
  return apiUpload('/api/upload', formData)
}

export function getTaskStatus(taskId) {
  return apiRequest(`/api/task/${taskId}`)
}

export function getStats() {
  return apiRequest('/api/stats')
}

export function clearIndex() {
  return apiRequest('/api/index', { method: 'DELETE' })
}

export function getVideoAccess(videoName) {
  return apiRequest(`/api/video/${encodeURIComponent(videoName)}`)
}

export async function exportClip(videoName, startTime, endTime) {
  const formData = new FormData()
  formData.append('video_name', videoName)
  formData.append('start_time', startTime)
  formData.append('end_time', endTime)
  return apiUpload('/api/export-clip', formData)
}
