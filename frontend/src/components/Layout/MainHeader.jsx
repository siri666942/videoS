import { Bell, User } from 'lucide-react'
import { Button } from '@/components/ui/button'

export default function MainHeader({ username }) {
  return (
    <header className="flex h-14 shrink-0 items-center justify-end gap-2 border-b border-border px-6">
      <Button variant="ghost" size="icon" className="rounded-full" aria-label="通知">
        <Bell className="h-5 w-5" />
      </Button>
      <div className="flex items-center gap-2 rounded-full bg-muted/50 px-3 py-1.5">
        <User className="h-4 w-4 text-muted-foreground" />
        <span className="text-sm font-medium text-foreground">{username || '用户'}</span>
      </div>
    </header>
  )
}
