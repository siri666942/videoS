import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { BarChart3, RefreshCw, Trash2, Video } from 'lucide-react'
import { apiRequest } from '../api/client'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'

function getContentTypeLabel(type) {
  const labels = { audio: '语音内容', visual: '画面内容', combined: '综合内容' }
  return labels[type] || type
}

export default function StatsTab({ onStatsRefresh }) {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadStats = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await apiRequest('/api/stats')
      setStats(data)
    } catch (err) {
      setError(err.message)
      setStats(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadStats()
  }, [])

  const clearIndex = async () => {
    if (!confirm('确定要清空索引吗？此操作不可恢复！')) return
    try {
      await apiRequest('/api/index', { method: 'DELETE' })
      alert('索引已清空')
      loadStats()
    } catch (err) {
      alert(`清空失败: ${err.message}`)
    }
  }

  if (loading && !stats) {
    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="flex items-center justify-center py-20"
      >
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          <p className="text-sm text-muted-foreground">加载中...</p>
        </div>
      </motion.div>
    )
  }

  if (error) {
    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="rounded-lg bg-destructive/20 px-4 py-6 text-center text-destructive"
      >
        加载失败: {error}
      </motion.div>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-foreground">
            <BarChart3 className="h-5 w-5" />
            索引统计信息
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">查看当前索引状态与内容分布</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={loadStats}>
            <RefreshCw className="mr-2 h-4 w-4" />
            刷新统计
          </Button>
          <Button variant="destructive" size="sm" onClick={clearIndex}>
            <Trash2 className="mr-2 h-4 w-4" />
            清空索引
          </Button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Card className="glass-card border-border/50 bg-card/50">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">索引状态</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold text-foreground">{stats?.status || '-'}</p>
          </CardContent>
        </Card>
        <Card className="glass-card border-border/50 bg-card/50">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">向量维度</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold text-foreground">{stats?.dimension ?? 0}</p>
          </CardContent>
        </Card>
        <Card className="glass-card border-border/50 bg-card/50">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">总片段数</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold text-foreground">{stats?.total_vectors ?? 0}</p>
          </CardContent>
        </Card>
      </div>

      {stats?.content_type_distribution && Object.keys(stats.content_type_distribution).length > 0 && (
        <Card className="glass-card border-border/50 bg-card/50">
          <CardHeader>
            <CardTitle className="text-base">内容类型分布</CardTitle>
            <CardDescription>按语音/画面/综合分类的片段数量</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-3">
              {Object.entries(stats.content_type_distribution).map(([type, count]) => (
                <li
                  key={type}
                  className="flex items-center justify-between rounded-lg border border-border/50 bg-muted/20 px-4 py-3"
                >
                  <span className="text-sm font-medium text-foreground">{getContentTypeLabel(type)}</span>
                  <span className="text-sm text-muted-foreground">{count}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {stats?.video_distribution && Object.keys(stats.video_distribution).length > 0 && (
        <Card className="glass-card border-border/50 bg-card/50">
          <CardHeader>
            <CardTitle className="text-base">已索引视频</CardTitle>
            <CardDescription>每个视频的片段数量</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-3">
              {Object.entries(stats.video_distribution).map(([video, count]) => (
                <li
                  key={video}
                  className="flex items-center justify-between rounded-lg border border-border/50 bg-muted/20 px-4 py-3"
                >
                  <span className="flex items-center gap-2 text-sm font-medium text-foreground">
                    <Video className="h-4 w-4 text-muted-foreground" />
                    {video}
                  </span>
                  <span className="text-sm text-muted-foreground">{count} 个片段</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </motion.div>
  )
}
