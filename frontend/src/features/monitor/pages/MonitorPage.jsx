import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Activity,
  Search,
  AlertCircle,
  List,
  ArrowLeft,
  RefreshCw,
  CheckCircle,
  XCircle,
} from 'lucide-react'
import { apiAdmin } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'

const TABS = [
  { id: 'trace', label: 'Trace 查询', icon: Search },
  { id: 'failures', label: '失败列表', icon: AlertCircle },
  { id: 'logs', label: '操作日志', icon: List },
]

export default function MonitorPage() {
  const [searchParams] = useSearchParams()
  const initialTab = searchParams.get('tab') || 'trace'
  const initialTraceId = searchParams.get('tid') || ''
  const [tab, setTab] = useState(initialTab)
  const [traceId, setTraceId] = useState(initialTraceId)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadStats = async () => {
    try {
      const data = await apiAdmin('stats')
      setStats(data)
    } catch {
      setStats(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadStats()
  }, [])

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="flex items-center justify-between border-b border-border bg-card/50 px-6 py-4">
        <div className="flex items-center gap-4">
          <Link to="/">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              返回
            </Button>
          </Link>
          <div className="flex items-center gap-2">
            <Activity className="h-6 w-6 text-primary" />
            <h1 className="text-lg font-semibold">监控后台</h1>
          </div>
        </div>
        <Button variant="outline" size="sm" onClick={loadStats}>
          <RefreshCw className="mr-2 h-4 w-4" />
          刷新
        </Button>
      </header>

      <main className="flex-1 overflow-auto p-6">
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">今日上传</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold">{stats?.today?.upload ?? '-'}</p>
            </CardContent>
          </Card>
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">今日搜索</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold">{stats?.today?.search ?? '-'}</p>
            </CardContent>
          </Card>
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">今日失败</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold text-destructive">{stats?.today?.failed ?? '-'}</p>
            </CardContent>
          </Card>
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">本周上传</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold">{stats?.week?.upload ?? '-'}</p>
            </CardContent>
          </Card>
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">本周搜索</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold">{stats?.week?.search ?? '-'}</p>
            </CardContent>
          </Card>
          <Card className="glass-card border-border/50 bg-card/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">本周失败</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold text-destructive">{stats?.week?.failed ?? '-'}</p>
            </CardContent>
          </Card>
        </div>

        {stats?.failures_by_stage && stats.failures_by_stage.length > 0 && (
          <Card className="mb-6 glass-card border-border/50 bg-card/50">
            <CardHeader>
              <CardTitle className="text-base">失败分布（本周）</CardTitle>
              <CardDescription>按阶段统计失败次数</CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2">
                {stats.failures_by_stage.map((f) => (
                  <li
                    key={`${f.op_type}-${f.stage}`}
                    className="flex justify-between rounded-lg border border-border/50 px-3 py-2 text-sm"
                  >
                    <span className="font-medium">{f.op_type} / {f.stage}</span>
                    <span className="text-destructive">{f.count} 次</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}

        <div className="mb-4 flex gap-2">
          {TABS.map((t) => {
            const Icon = t.icon
            return (
              <Button
                key={t.id}
                variant={tab === t.id ? 'secondary' : 'ghost'}
                size="sm"
                onClick={() => setTab(t.id)}
              >
                <Icon className="mr-2 h-4 w-4" />
                {t.label}
              </Button>
            )
          })}
        </div>

        {tab === 'trace' && (
          <TraceQuery
            initialTraceId={traceId}
            onTraceIdChange={setTraceId}
          />
        )}
        {tab === 'failures' && (
          <FailuresList
            onSelectTrace={(tid) => {
              setTraceId(tid)
              setTab('trace')
            }}
          />
        )}
        {tab === 'logs' && (
          <LogsList
            onSelectTrace={(tid) => {
              setTraceId(tid)
              setTab('trace')
            }}
          />
        )}
      </main>
    </div>
  )
}

function TraceQuery({ initialTraceId = '', onTraceIdChange }) {
  const [traceId, setTraceId] = useState(initialTraceId)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const doSearch = async (tid) => {
    if (!tid?.trim()) return
    const id = tid.trim()
    onTraceIdChange?.(id)
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const data = await apiAdmin(`trace/${id}`)
      setResult(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (initialTraceId?.trim()) {
      setTraceId(initialTraceId)
      doSearch(initialTraceId)
    }
  }, [initialTraceId])

  const search = () => doSearch(traceId)

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-4"
    >
      <Card className="glass-card border-border/50 bg-card/50">
        <CardHeader>
          <CardTitle className="text-base">按 Trace ID / Task ID 查询</CardTitle>
          <CardDescription>输入任务 ID 查看完整处理链路</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2">
            <Input
              placeholder="输入 trace_id 或 task_id"
              value={traceId}
              onChange={(e) => setTraceId(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && search()}
            />
            <Button onClick={search} disabled={loading}>
              {loading ? '查询中...' : '查询'}
            </Button>
          </div>
          {error && <p className="mt-2 text-sm text-destructive">{error}</p>}
          {result && (
            <div className="mt-4 space-y-2">
              <p className="text-sm font-medium">Trace: {result.trace_id}</p>
              <ul className="space-y-2">
                {result.stages.map((s) => (
                  <li
                    key={s.id}
                    className="flex items-start gap-3 rounded-lg border border-border/50 bg-muted/20 p-3 text-sm"
                  >
                    <span className="shrink-0">
                      {s.status === 'success' ? (
                        <CheckCircle className="h-5 w-5 text-green-600" />
                      ) : (
                        <XCircle className="h-5 w-5 text-destructive" />
                      )}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{s.op_type}</span>
                        <span className="text-muted-foreground">/</span>
                        <span className="font-medium">{s.stage}</span>
                        {s.duration_ms != null && <span className="text-muted-foreground">({s.duration_ms}ms)</span>}
                      </div>
                      {s.message && <p className="mt-1 text-muted-foreground">{s.message}</p>}
                      {s.error_detail && (
                        <pre className="mt-2 overflow-x-auto rounded bg-destructive/10 p-2 text-xs text-destructive">
                          {s.error_detail}
                        </pre>
                      )}
                      <p className="mt-1 text-xs text-muted-foreground">{s.created_at}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}

function FailuresList({ onSelectTrace }) {
  const [data, setData] = useState({ failures: [] })
  const [loading, setLoading] = useState(true)
  const [stageFilter, setStageFilter] = useState('')
  const [opTypeFilter, setOpTypeFilter] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (stageFilter) params.set('stage', stageFilter)
      if (opTypeFilter) params.set('op_type', opTypeFilter)
      const qs = params.toString()
      const res = await apiAdmin(qs ? `failures?${qs}` : 'failures')
      setData(res)
    } catch {
      setData({ failures: [] })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <Card className="glass-card border-border/50 bg-card/50">
        <CardHeader>
          <CardTitle className="text-base">失败记录</CardTitle>
          <CardDescription>最近 100 条失败记录，支持按阶段筛选</CardDescription>
          <div className="mt-2 flex flex-wrap gap-2">
            <Input
              placeholder="按 stage 筛选"
              className="max-w-[140px]"
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
            />
            <Input
              placeholder="按 op_type 筛选"
              className="max-w-[140px]"
              value={opTypeFilter}
              onChange={(e) => setOpTypeFilter(e.target.value)}
            />
            <Button size="sm" variant="outline" onClick={() => load()}>
              筛选
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">加载中...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="px-3 py-2 text-left">时间</th>
                    <th className="px-3 py-2 text-left">用户</th>
                    <th className="px-3 py-2 text-left">op_type</th>
                    <th className="px-3 py-2 text-left">stage</th>
                    <th className="px-3 py-2 text-left">trace_id</th>
                    <th className="px-3 py-2 text-left">错误</th>
                  </tr>
                </thead>
                <tbody>
                  {data.failures.map((f) => (
                    <tr key={f.id} className="border-b border-border/50">
                      <td className="px-3 py-2 text-muted-foreground">{f.created_at}</td>
                      <td className="px-3 py-2">{f.username || '-'}</td>
                      <td className="px-3 py-2">{f.op_type}</td>
                      <td className="px-3 py-2">{f.stage}</td>
                      <td className="px-3 py-2">
                        <button
                          type="button"
                          className="text-left text-primary hover:underline"
                          onClick={() => onSelectTrace(f.trace_id)}
                        >
                          {f.trace_id}
                        </button>
                      </td>
                      <td className="max-w-[300px] truncate px-3 py-2 text-destructive" title={f.error_detail}>
                        {f.error_detail || f.message || '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {data.failures.length === 0 && (
                <p className="py-8 text-center text-sm text-muted-foreground">暂无失败记录</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}

function LogsList({ onSelectTrace }) {
  const [data, setData] = useState({ total: 0, logs: [] })
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [opType, setOpType] = useState('')
  const [status, setStatus] = useState('')
  const [applied, setApplied] = useState({ opType: '', status: '' })
  const pageSize = 30

  const load = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
      if (applied.opType) params.set('op_type', applied.opType)
      if (applied.status) params.set('status', applied.status)
      const res = await apiAdmin(`logs?${params}`)
      setData(res)
    } catch {
      setData({ total: 0, logs: [] })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [page, applied.opType, applied.status])

  const totalPages = Math.ceil(data.total / pageSize) || 1

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <Card className="glass-card border-border/50 bg-card/50">
        <CardHeader>
          <CardTitle className="text-base">操作日志</CardTitle>
          <CardDescription>分页查看，支持筛选</CardDescription>
          <div className="mt-2 flex flex-wrap gap-2">
            <Input
              placeholder="op_type"
              className="max-w-[120px]"
              value={opType}
              onChange={(e) => setOpType(e.target.value)}
            />
            <Input
              placeholder="status"
              className="max-w-[120px]"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            />
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setApplied({ opType, status })
                setPage(1)
              }}
            >
              筛选
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">加载中...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="px-3 py-2 text-left">时间</th>
                    <th className="px-3 py-2 text-left">op_type</th>
                    <th className="px-3 py-2 text-left">stage</th>
                    <th className="px-3 py-2 text-left">用户</th>
                    <th className="px-3 py-2 text-left">状态</th>
                    <th className="px-3 py-2 text-left">耗时</th>
                    <th className="px-3 py-2 text-left">trace_id</th>
                  </tr>
                </thead>
                <tbody>
                  {data.logs.map((log) => (
                    <tr
                      key={log.id}
                      className="cursor-pointer border-b border-border/50 hover:bg-muted/30"
                      onClick={() => onSelectTrace && onSelectTrace(log.trace_id)}
                    >
                      <td className="px-3 py-2 text-muted-foreground">{log.created_at}</td>
                      <td className="px-3 py-2">{log.op_type}</td>
                      <td className="px-3 py-2">{log.stage}</td>
                      <td className="px-3 py-2">{log.username || '-'}</td>
                      <td className="px-3 py-2">
                        <span className={log.status === 'success' ? 'text-green-600' : 'text-destructive'}>
                          {log.status}
                        </span>
                      </td>
                      <td className="px-3 py-2">{log.duration_ms != null ? `${log.duration_ms}ms` : '-'}</td>
                      <td className="px-3 py-2">
                        <span className="text-primary hover:underline">{log.trace_id}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {data.logs.length === 0 && (
                <p className="py-8 text-center text-sm text-muted-foreground">暂无日志</p>
              )}
              {totalPages > 1 && (
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">
                    共 {data.total} 条，第 {page}/{totalPages} 页
                  </span>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                      上一页
                    </Button>
                    <Button size="sm" variant="outline" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
                      下一页
                    </Button>
                  </div>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}
