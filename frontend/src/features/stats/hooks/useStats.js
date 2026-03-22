import { useEffect, useState } from 'react'
import { clearIndex, getStats } from '@/shared/api/contentService'

export function useStats() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadStats = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getStats()
      setStats(data)
    } catch (err) {
      setError(err.message)
      setStats(null)
    } finally {
      setLoading(false)
    }
  }

  const removeAll = async () => {
    await clearIndex()
    await loadStats()
  }

  useEffect(() => {
    loadStats()
  }, [])

  return { stats, loading, error, loadStats, removeAll }
}
