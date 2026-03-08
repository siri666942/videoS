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
  const [file, setFile] = useState(null)
  const [useAudio, setUseAudio] = useState(true)
  const [useVisual, setUseVisual] = useState(true)
  const [progress, setProgress] = useState(0)
  const [progressText, setProgressText] = useState('')
  const [showProgress, setShowProgress] = useState(false)
  const [error, setError] = useState('')
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const f = e.target.files?.[0]
    if (f && f.type.startsWith('video/')) {
      setFile(f)
      setError('')
    } else if (f) {
      setError('请选择视频文件')
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const f = e.dataTransfer.files?.[0]
    if (f && f.type.startsWith('video/')) {
      setFile(f)
      setError('')
    }
  }

  const handleDragOver = (e) => e.preventDefault()

  const uploadAndProcess = async () => {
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
      const { task_id } = await apiUpload('/api/upload', formData)
      await pollTaskStatus(task_id)
      setFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
      onStatsRefresh?.()
    } catch (err) {
      setProgressText(`错误: ${err.message}`)
      setError(err.message)
    }
  }

  const pollTaskStatus = async (taskId) => {
    const maxPolls = 600
    let polls = 0
    while (polls < maxPolls) {
      const status = await apiRequest(`/api/task/${taskId}`)
      setProgress(status.progress ?? 0)
      setProgressText(status.message ?? '')
      if (status.status === 'completed') return
      if (status.status === 'failed') throw new Error(status.message)
      await new Promise((r) => setTimeout(r, 1000))
      polls++
    }
    throw new Error('处理超时')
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
              file && 'border-primary/30 bg-primary/5'
            )}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className="mb-4 h-12 w-12 text-muted-foreground" />
            <p className="text-sm font-medium text-foreground">点击选择视频文件或拖拽到此处</p>
            <p className="mt-1 text-xs text-muted-foreground">支持常见视频格式</p>
            <input
              ref={fileInputRef}
              type="file"
              accept="video/*"
              className="hidden"
              onChange={handleFileSelect}
            />
          </div>

          {file && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center justify-between rounded-lg border border-border bg-muted/30 px-4 py-3"
            >
              <span className="flex items-center gap-2 text-sm text-foreground">
                <Video className="h-4 w-4" />
                {file.name}
              </span>
              <Button
                variant="ghost"
                size="icon"
                className="h-8 w-8 shrink-0"
                onClick={(e) => {
                  e.stopPropagation()
                  setFile(null)
                }}
              >
                <X className="h-4 w-4" />
              </Button>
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
            disabled={!file}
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
