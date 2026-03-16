import { Link } from 'react-router-dom'
import { Search, Upload, BarChart3, Settings, LogOut, Menu, Video, Activity } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const navItems = [
  { id: 'search', label: '智能搜索', icon: Search },
  { id: 'upload', label: '上传构建', icon: Upload },
  { id: 'stats', label: '统计概览', icon: BarChart3 },
  { id: 'settings', label: '系统设置', icon: Settings },
  { id: 'monitor', label: '监控后台', icon: Activity, link: '/monitor' },
]

export default function Sidebar({ currentTab, onTabChange, onLogout }) {
  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-card/50 backdrop-blur-xl max-md:w-48">
      <div className="flex h-14 items-center gap-2 border-b border-border px-4">
        <button
          type="button"
          className="rounded-md p-1.5 text-muted-foreground hover:bg-accent hover:text-accent-foreground"
          aria-label="菜单"
        >
          <Menu className="h-5 w-5" />
        </button>
        <span className="flex items-center gap-2 font-semibold text-foreground">
          <Video className="h-5 w-5" />
          videoS
        </span>
      </div>
      <nav className="flex flex-1 flex-col gap-0.5 p-2">
        {navItems.map((item) => {
          const Icon = item.icon
          const isActive = item.link ? false : currentTab === item.id
          const content = (
            <>
              <Icon className="h-4 w-4 shrink-0" />
              <span className="max-md:text-xs">{item.label}</span>
            </>
          )
          if (item.link) {
            return (
              <Link key={item.id} to={item.link}>
                <Button
                  variant="ghost"
                  className="w-full justify-start gap-3 font-normal max-md:px-2 max-md:gap-2"
                >
                  {content}
                </Button>
              </Link>
            )
          }
          return (
            <Button
              key={item.id}
              variant={isActive ? 'secondary' : 'ghost'}
              className={cn(
                'justify-start gap-3 font-normal max-md:px-2 max-md:gap-2',
                isActive && 'bg-primary/20 text-foreground hover:bg-primary/30'
              )}
              onClick={() => onTabChange(item.id)}
            >
              {content}
            </Button>
          )
        })}
      </nav>
      <div className="border-t border-border p-2">
        <Button
          variant="ghost"
          className="w-full justify-start gap-3 font-normal text-muted-foreground hover:text-destructive"
          onClick={onLogout}
        >
          <LogOut className="h-4 w-4 shrink-0" />
          退出
        </Button>
      </div>
    </aside>
  )
}
