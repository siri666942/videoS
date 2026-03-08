import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Search, Play, Download, Sparkles } from 'lucide-react'
import { apiRequest } from '../api/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardFooter, CardHeader } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog'
import { cn } from '@/lib/utils'

const QUICK_TAGS = [
  { label: '#户外', query: '户外风景' },
  { label: '#会议', query: '会议、人在讲话' },
  { label: '#产品展示', query: '产品展示' },
]

function formatTime(seconds) {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

function getContentTypeLabel(type) {
  const labels = { audio: '语音', visual: '画面', combined: '综合' }
  return labels[type] || type
}

function VideoPreview({ videoUrl, startTime, endTime }) {
  const [videoReady, setVideoReady] = useState(false)
  const handleLoadedMetadata = (e) => {
    e.target.currentTime = startTime
  }
  return (
    <div className="relative min-h-[200px] w-full overflow-hidden rounded-lg bg-muted">
      {!videoReady && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-muted">
          <div className="video-loading-spinner" />
          <p className="text-sm text-muted-foreground">视频加载中...</p>
        </div>
      )}
      <video
        src={videoUrl}
        controls
        autoPlay
        preload="metadata"
        onLoadedMetadata={handleLoadedMetadata}
        onCanPlay={() => setVideoReady(true)}
        className="w-full rounded-lg"
      />
    </div>
  )
}

export default function SearchTab() {
  const [query, setQuery] = useState('')
  const [topK, setTopK] = useState(10)
  const [status, setStatus] = useState('')
  const [statusType, setStatusType] = useState('info')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [modal, setModal] = useState(null)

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
      const res = await apiRequest('/api/search', {
        method: 'POST',
        body: JSON.stringify({ query: searchQuery, top_k: topK }),
      })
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

  const applyQuickTag = (item) => {
    setQuery(item.query)
    performSearch(item.query)
  }

  const previewClip = (videoName, startTime, endTime, text) => {
    setModal({ loading: true, videoName, startTime, endTime, text })
    apiRequest(`/api/video/${encodeURIComponent(videoName)}`)
      .then((res) => {
        if (res.success) {
          const base = window.location.origin
          const videoUrl = res.video_url.startsWith('http') ? res.video_url : base + res.video_url
          setModal((prev) => (prev ? { ...prev, loading: false, videoUrl } : null))
        }
      })
      .catch((err) => {
        setModal(null)
        alert(`无法预览: ${err.message}`)
      })
  }

  const exportClip = async (videoName, startTime, endTime) => {
    try {
      const formData = new FormData()
      formData.append('video_name', videoName)
      formData.append('start_time', startTime)
      formData.append('end_time', endTime)
      const token = localStorage.getItem('videoS_token')
      const res = await fetch('/api/export-clip', {
        method: 'POST',
        body: formData,
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || '导出失败')
      if (data.download_url) {
        const url = data.download_url.startsWith('http') ? data.download_url : window.location.origin + data.download_url
        const a = document.createElement('a')
        a.href = url
        a.download = data.filename
        a.click()
      }
    } catch (err) {
      alert(`导出失败: ${err.message}`)
    }
  }

  const matchPercent = (r) => {
    const s = Number(r.score)
    if (s <= 1 && s >= 0) return Math.round(s * 100)
    return Math.min(100, Math.round(s))
  }

  return (
    <div className="space-y-6">
      <div className="space-y-4">
        <div className="relative">
          <Sparkles className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="✨ 描述你想要找的视频画面..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && performSearch()}
            className="h-12 pl-10 pr-24 text-base"
          />
          <Button
            className="absolute right-2 top-1/2 -translate-y-1/2 gradient-btn"
            size="sm"
            onClick={() => performSearch()}
            disabled={loading}
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <span className="h-3 w-3 animate-spin rounded-full border-2 border-white border-t-transparent" />
                搜索中
              </span>
            ) : (
              <>
                <Search className="h-4 w-4" />
                搜索
              </>
            )}
          </Button>
        </div>

        <div className="flex flex-wrap gap-2">
          {QUICK_TAGS.map((item) => (
            <Button
              key={item.label}
              variant="outline"
              size="sm"
              className="rounded-full border-border/80 bg-muted/30 hover:bg-primary/20 hover:text-primary"
              onClick={() => applyQuickTag(item)}
            >
              {item.label}
            </Button>
          ))}
        </div>

        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <span>返回结果数：</span>
          <Input
            type="number"
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value) || 10)}
            min={1}
            max={50}
            className="h-8 w-16"
          />
        </div>
      </div>

      {status && (
        <div
          className={cn(
            'rounded-lg px-4 py-2 text-sm',
            statusType === 'success' && 'bg-primary/20 text-foreground',
            statusType === 'error' && 'bg-destructive/20 text-destructive',
            statusType === 'info' && 'bg-muted text-muted-foreground'
          )}
        >
          {status}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-2 xl:grid-cols-2">
        {!loading && results.length === 0 && (
          <p className="col-span-full py-12 text-center text-muted-foreground">
            输入关键词或点击上方快速标签开始搜索
          </p>
        )}
        <AnimatePresence>
          {results.map((r, i) => (
            <motion.div
              key={r.rank}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2, delay: i * 0.05 }}
            >
              <Card className="glass-card overflow-hidden border-border/50 bg-card/50 transition-shadow hover:shadow-md">
                <div className="flex h-32 items-center justify-center bg-muted/50 text-muted-foreground">
                  <span className="text-xs">[视频封面]</span>
                </div>
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-foreground">{r.display_time}</span>
                    <span className="rounded-full bg-primary/20 px-2 py-0.5 text-xs font-medium text-foreground">
                      匹配度: {matchPercent(r)}%
                    </span>
                  </div>
                  <p className="line-clamp-2 text-sm text-muted-foreground">&quot;{r.text?.substring(0, 80)}...&quot;</p>
                  <span className="text-xs text-muted-foreground">{getContentTypeLabel(r.content_type)} · {r.video_name}</span>
                </CardHeader>
                <CardFooter className="flex gap-2 pt-0">
                  <Button
                    variant="default"
                    size="sm"
                    className="gradient-btn flex-1"
                    onClick={() => previewClip(r.video_name, r.start_time, r.end_time, r.text)}
                  >
                    <Play className="h-3.5 w-3.5" />
                    预览
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => exportClip(r.video_name, r.start_time, r.end_time)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    导出
                  </Button>
                </CardFooter>
              </Card>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      <Dialog open={!!modal} onOpenChange={(open) => !open && setModal(null)}>
        <DialogContent className="max-w-2xl border-border bg-card">
          <DialogHeader>
            <DialogTitle>{modal?.videoName}</DialogTitle>
            <DialogDescription>
              {modal && `${formatTime(modal.startTime)} - ${formatTime(modal.endTime)}`}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            {modal?.loading ? (
              <div className="flex min-h-[200px] flex-col items-center justify-center gap-2 rounded-lg bg-muted">
                <div className="video-loading-spinner" />
                <p className="text-sm text-muted-foreground">正在获取视频地址...</p>
              </div>
            ) : (
              modal?.videoUrl && (
                <VideoPreview
                  videoUrl={modal.videoUrl}
                  startTime={modal.startTime}
                  endTime={modal.endTime}
                />
              )
            )}
            {modal?.text && (
              <p className="text-sm text-muted-foreground">📝 {modal.text.substring(0, 150)}...</p>
            )}
          </div>
          <DialogFooter>
            <Button
              className="gradient-btn"
              onClick={() => modal && exportClip(modal.videoName, modal.startTime, modal.endTime)}
              disabled={modal?.loading}
            >
              <Download className="h-4 w-4" />
              导出此片段
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
