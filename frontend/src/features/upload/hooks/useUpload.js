import { useState } from 'react'
import { getTaskStatus, uploadVideo } from '@/shared/api/contentService'

export function useUpload(onCompleted) {
  const [progress, setProgress] = useState(0)
  const [progressText, setProgressText] = useState('')
  const [showProgress, setShowProgress] = useState(false)
  const [error, setError] = useState('')

  const pollTaskStatus = async (taskId) => {
    const maxPolls = 600
    let polls = 0
    while (polls < maxPolls) {
      const status = await getTaskStatus(taskId)
      setProgress(status.progress ?? 0)
      setProgressText(status.message ?? '')
      if (status.status === 'completed') return
      if (status.status === 'failed') throw new Error(status.message)
      await new Promise((r) => setTimeout(r, 1000))
      polls++
    }
    throw new Error('处理超时')
  }

  const submitUpload = async ({ file, useAudio, useVisual }) => {
    if (!file) return
    setShowProgress(true)
    setProgress(0)
    setProgressText('正在上传...')
    setError('')
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('use_audio', useAudio)
      formData.append('use_visual', useVisual)
      const { task_id, task_ids } = await uploadVideo(formData)
      const activeTaskId = task_id || task_ids?.[0]
      if (!activeTaskId) throw new Error('上传成功但未返回任务 ID')
      await pollTaskStatus(activeTaskId)
      onCompleted?.()
      return true
    } catch (err) {
      setProgressText(`错误: ${err.message}`)
      setError(err.message)
      return false
    }
  }

  return {
    progress,
    progressText,
    showProgress,
    error,
    setError,
    submitUpload,
  }
}
