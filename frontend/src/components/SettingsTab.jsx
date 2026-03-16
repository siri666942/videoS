import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Settings, Server } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { useApiConfig } from '../context/ApiConfigContext'

export default function SettingsTab() {
  const { apiBase } = useApiConfig()
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <Card className="glass-card border-border/50 bg-card/50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-foreground">
            <Settings className="h-5 w-5" />
            系统设置
          </CardTitle>
          <CardDescription>配置应用偏好与系统参数</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col gap-2">
            <span className="text-sm font-medium">API 服务器地址</span>
            <p className="text-sm text-muted-foreground">
              {apiBase || '（使用当前域名，网页版默认）'}
            </p>
            <Button variant="outline" size="sm" asChild>
              <Link to="/server-config" className="flex items-center gap-2">
                <Server className="h-4 w-4" />
                修改服务器地址
              </Link>
            </Button>
          </div>
          <p className="text-sm text-muted-foreground">敬请期待，后续将开放更多设置选项。</p>
        </CardContent>
      </Card>
    </motion.div>
  )
}
