import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Server } from 'lucide-react'
import { useApiConfig } from '../context/ApiConfigContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export default function ServerConfig() {
  const [url, setUrl] = useState(() => {
    try {
      return localStorage.getItem('videoS_apiBase') || ''
    } catch {
      return ''
    }
  })
  const [error, setError] = useState('')
  const { setApiBase, needServerConfig } = useApiConfig()
  const navigate = useNavigate()

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    const trimmed = url.trim().replace(/\/$/, '')
    if (!trimmed) {
      setError('请输入 API 服务器地址')
      return
    }
    if (!trimmed.startsWith('http://') && !trimmed.startsWith('https://')) {
      setError('地址需以 http:// 或 https:// 开头')
      return
    }
    setApiBase(trimmed)
    if (needServerConfig) {
      navigate('/login', { replace: true })
    } else {
      navigate(-1)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-violet-950/90 via-background to-background p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="w-full max-w-md"
      >
        <Card className="glass-card border-border/50 bg-card/50 shadow-xl backdrop-blur-xl">
          <CardHeader className="space-y-1 text-center">
            <CardTitle className="flex items-center justify-center gap-2 text-2xl text-foreground">
              <Server className="h-7 w-7" />
              videoS
            </CardTitle>
            <CardDescription>
              {needServerConfig
                ? '请填写后端 API 服务器地址以继续'
                : '配置 API 服务器地址（可选）'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Input
                  type="url"
                  placeholder="https://your-api.example.com"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  className="h-11 font-mono text-sm"
                />
              </div>
              {error && <p className="text-sm text-destructive">{error}</p>}
              <Button
                type="submit"
                className="gradient-btn h-11 w-full"
              >
                保存并继续
              </Button>
            </form>
            {!needServerConfig && (
              <p className="mt-6 text-center">
                <Link
                  to="/"
                  className="text-sm text-muted-foreground hover:underline"
                >
                  返回首页
                </Link>
              </p>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}
