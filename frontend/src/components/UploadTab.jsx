import { useState, useRef } from 'react'
import { motion } from 'framer-motion'
import { Upload, Video, X } from 'lucide-react'
import { apiRequest, apiUpload } from '../api/client'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

export default function UploadTab({ onStatsRefresh }) {
  const [files, setFiles] = useState([])
  const [useAudio, setUseAudio] = useState(true)
  const [useVisual, setUseVisual] = useState(true)
  const [progress, setProgress] = useState(0)
  const [progressText, setProgressText] = useState('')
  const [showProgress, setShowProgress] = useState(false)
  const [error, setError] = useState('')
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const list = Array.from(e.target.files || [])
    const videos = list.filter((f) => f.type.startsWith('video/'))
    if (videos.length > 0) {
      setFiles((prev) => [...prev, ...videos])
      setError('')
    } else if (list.length > 0) {
      setError('请选择视频文件')
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const list = Array.from(e.dataTransfer.files || [])
    const videos = list.filter((f) => f.type.startsWith('video/'))
    if (videos.length > 0) {
      setFiles((prev) => [...prev, ...videos])
      setError('')
    } else if (list.length > 0) {
      setError('请选择视频文件')
    }
  }

  const handleDragOver = (e) => e.preventDefault()

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index))
  }

  const pollTaskStatus = async (taskId, onStatus) => {
    const maxPolls = 600
    let polls = 0
    while (polls < maxPolls) {
      const status = await apiRequest(`/api/task/${taskId}`)
      onStatus?.(status)
      if (status.status === 'completed') return
      if (status.status === 'failed') throw new Error(status.message)
      await new Promise((r) => setTimeout(r, 1000))
      polls++
    }
    throw new Error('处理超时')
  }

  const uploadOne = async (f, total, completedRef) => {
    const formData = new FormData()
    formData.append('file', f)
    formData.append('use_audio', useAudio)
    formData.append('use_visual', useVisual)
    const { task_ids } = await apiUpload('/api/upload', formData)
    const taskId = task_ids?.[0]
    if (!taskId) throw new Error('上传失败')
    await pollTaskStatus(taskId, (status) => {
      const base = total > 1 ? (100 * completedRef.current) / total : 0
      const sub = total > 1 ? (status.progress ?? 0) / total : (status.progress ?? 0)
      setProgress(Math.round(base + sub))
      setProgressText(status.message ?? '')
    })
    completedRef.current += 1
    setProgress(Math.round((100 * completedRef.current) / total))
    setProgressText(`已完成 ${completedRef.current} / ${total}`)
  }

  const uploadWithConcurrency = async (fileList, concurrency = 2) => {
    const total = fileList.length
    const completedRef = { current: 0 }
    const queue = [...fileList]
    const executing = []

    const run = async () => {
      while (queue.length > 0) {
        const f = queue.shift()
        if (!f) continue
        await uploadOne(f, total, completedRef)
      }
    }

    for (let i = 0; i < Math.min(concurrency, total); i++) {
      executing.push(run())
    }
    await Promise.all(executing)
  }

  const uploadAndProcess = async () => {
    if (files.length === 0) return
    setShowProgress(true)
    setProgress(0)
    setProgressText(files.length === 1 ? '正在上传...' : `准备上传 ${files.length} 个文件`)
    setError('')
    try {
      await uploadWithConcurrency(files, 2)
      setFiles([])
      if (fileInputRef.current) fileInputRef.current.value = ''
      onStatsRefresh?.()
      setProgressText('全部完成')
    } catch (err) {
      setProgressText(`错误: ${err.message}`)
      setError(err.message)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <Card className="glass-card border-border/50 bg-card/50">
        <CardHeader>
          <CardTitle>上传视频建立索引</CardTitle>
          <CardDescription>支持拖拽上传，选择要使用的语音/画面内容类型后开始处理</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div
            className={cn(
              'flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-border bg-muted/30 py-12 transition-colors hover:border-primary/50 hover:bg-muted/50',
              files.length > 0 && 'border-primary/30 bg-primary/5'
            )}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className="mb-4 h-12 w-12 text-muted-foreground" />
            <p className="text-sm font-medium text-foreground">点击选择视频文件或拖拽到此处</p>
            <p className="mt-1 text-xs text-muted-foreground">支持多选，常见视频格式</p>
            <input
              ref={fileInputRef}
              type="file"
              accept="video/*"
              multiple
              className="hidden"
              onChange={handleFileSelect}
            />
          </div>

          {files.length > 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="space-y-2"
            >
              {files.map((f, i) => (
                <div
                  key={`${f.name}-${i}`}
                  className="flex items-center justify-between rounded-lg border border-border bg-muted/30 px-4 py-3"
                >
                  <span className="flex items-center gap-2 text-sm text-foreground">
                    <Video className="h-4 w-4 shrink-0" />
                    {f.name}
                  </span>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 shrink-0"
                    onClick={(e) => {
                      e.stopPropagation()
                      removeFile(i)
                    }}
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </motion.div>
          )}

          <div className="space-y-4">
            <div className="flex items-start space-x-3">
              <Checkbox
                id="use_audio"
                checked={useAudio}
                onCheckedChange={(v) => setUseAudio(!!v)}
              />
              <div className="grid gap-1.5 leading-none">
                <Label htmlFor="use_audio" className="cursor-pointer font-medium">
                  使用语音内容
                </Label>
                <p className="text-xs text-muted-foreground">提取视频中的语音并转为文字</p>
              </div>
            </div>
            <div className="flex items-start space-x-3">
              <Checkbox
                id="use_visual"
                checked={useVisual}
                onCheckedChange={(v) => setUseVisual(!!v)}
              />
              <div className="grid gap-1.5 leading-none">
                <Label htmlFor="use_visual" className="cursor-pointer font-medium">
                  使用画面内容
                </Label>
                <p className="text-xs text-muted-foreground">提取关键帧并分析画面内容</p>
              </div>
            </div>
          </div>

          {error && (
            <div className="rounded-lg bg-destructive/20 px-4 py-2 text-sm text-destructive">
              {error}
            </div>
          )}

          <Button
            className="gradient-btn w-full"
            disabled={files.length === 0}
            onClick={uploadAndProcess}
          >
            开始处理
          </Button>

          {showProgress && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="space-y-2"
            >
              <Progress value={progress} className="h-2" />
              <p className="text-sm text-muted-foreground">{progressText}</p>
            </motion.div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}
