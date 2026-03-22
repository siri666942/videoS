import { useState } from 'react'
import { getFullUrl } from '@/shared/api/client'
import { getVideoAccess, searchContent } from '@/shared/api/contentService'

export function useSearch(initialTopK = 10) {
  const [query, setQuery] = useState('')
  const [topK, setTopK] = useState(initialTopK)
  const [status, setStatus] = useState('')
  const [statusType, setStatusType] = useState('info')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)

  const performSearch = async (q = query) => {
    const searchQuery = (typeof q === 'string' ? q : query).trim()
    if (!searchQuery) {
      setStatus('请输入搜索内容')
      setStatusType('error')
      return
    }
    setQuery(searchQuery)
    setLoading(true)
    setStatus('')
    setResults([])
    try {
      const res = await searchContent(searchQuery, topK)
      if (res.success) {
        setStatus(res.message)
        setStatusType('success')
        setResults(res.results || [])
      } else {
        setStatus(res.message)
        setStatusType('error')
      }
    } catch (err) {
      setStatus(err.message)
      setStatusType('error')
      setResults([])
    } finally {
      setLoading(false)
    }
  }

  const fetchVideoUrl = async (videoName) => {
    const res = await getVideoAccess(videoName)
    if (!res.success) throw new Error('无法获取视频地址')
    return getFullUrl(res.video_url)
  }

  return {
    query,
    setQuery,
    topK,
    setTopK,
    status,
    statusType,
    results,
    loading,
    performSearch,
    fetchVideoUrl,
  }
}
