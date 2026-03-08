import { motion } from 'framer-motion'
import { Settings } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export default function SettingsTab() {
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
        <CardContent>
          <p className="text-muted-foreground">敬请期待，后续将开放更多设置选项。</p>
        </CardContent>
      </Card>
    </motion.div>
  )
}
