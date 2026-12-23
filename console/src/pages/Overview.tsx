import { Activity, DollarSign, Gauge, ShieldCheck } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { approvals, costByModel } from '../data/mock'
import { Card, DataBadge, PageHeader, StatsCard, Status, cost, dur, tooltipStyle, usd } from '../components/ui'
import { useData } from '../components/Layout'

export default function Overview() {
  const { live, daily, traces, tenants, user } = useData()
  const totalReq = daily.reduce((s, d) => s + d.requests, 0)
  const totalCost = daily.reduce((s, d) => s + d.costUsd, 0)
  const sorted = traces.map((t) => t.ms).sort((a, b) => a - b)
  const p95 = sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] : 0
  const failRate = traces.length ? traces.filter((t) => t.status === 'failed').length / traces.length : 0
  const MODEL_COLORS: Record<string, string> = { 'claude-sonnet': '#805cf4', 'gemini-flash': '#2dd4bf', 'gpt-mini': '#feb566' }
  const NAMES: Record<string, string> = { 'claude-sonnet': 'Claude Sonnet', 'gemini-flash': 'Gemini Flash', 'gpt-mini': 'GPT mini' }
  const modelMix = live
    ? Object.entries(
        traces.reduce<Record<string, number>>((acc, t) => {
          if (t.workflow !== '—' && t.costUsd > 0) acc[t.workflow] = (acc[t.workflow] ?? 0) + t.costUsd
          return acc
        }, {}),
      ).map(([m, v]) => ({ name: NAMES[m] ?? m, value: v, color: MODEL_COLORS[m] ?? '#fd426f' }))
    : costByModel
  const modelTotal = modelMix.reduce((s, m) => s + m.value, 0)
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'

  return (
    <>
      <PageHeader
        title={`${greeting}, ${live ? (user ?? 'there') : 'Ryan'}`}
        subtitle={`Last 14 days across ${tenants.length} client tenant${tenants.length === 1 ? '' : 's'}`}
        badge={<DataBadge live={live} />}
        actions={<><Link to="/traces" className="btn-ghost">View traces</Link><Link to="/approvals" className="btn-primary">Review {approvals.length} approvals</Link></>}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatsCard title="Requests" value={totalReq.toLocaleString()} change={live ? undefined : 12.4} hint={live ? 'last 14 days' : 'vs prior 14d'} icon={Activity} tone="brand" />
        <StatsCard title="LLM spend" value={totalCost < 10 ? cost(totalCost) : usd(totalCost)} change={live ? undefined : -6.1} hint={live ? 'last 14 days' : 'cache hit 42%'} icon={DollarSign} tone="accent" goodWhenDown />
        <StatsCard title="p95 latency" value={live ? dur(p95) : '2.1s'} change={live ? undefined : -8.3} hint="target < 2.5s" icon={Gauge} tone="teal" goodWhenDown />
        {live
          ? <StatsCard title="Failure rate" value={`${(failRate * 100).toFixed(1)}%`} hint="all models in route failed" icon={ShieldCheck} tone="alert" goodWhenDown />
          : <StatsCard title="Eval pass rate" value="90.4%" change={2.1} hint="golden sets, v23" icon={ShieldCheck} tone="alert" />}
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card title="Traffic and cost" subtitle="Requests per day, with LLM spend in USD" className="xl:col-span-2">
          <div className="h-64">
            <ResponsiveContainer>
              <AreaChart data={daily} margin={{ left: -20, right: 4 }}>
                <defs>
                  <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#805cf4" stopOpacity={0.6} /><stop offset="100%" stopColor="#805cf4" stopOpacity={0} /></linearGradient>
                  <linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#2dd4bf" stopOpacity={0.5} /><stop offset="100%" stopColor="#2dd4bf" stopOpacity={0} /></linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="day" stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis yAxisId="l" stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis yAxisId="r" orientation="right" hide />
                <Tooltip {...tooltipStyle} />
                <Area yAxisId="l" type="monotone" dataKey="requests" name="Requests" stroke="#a78bfa" fill="url(#g1)" strokeWidth={2} />
                <Area yAxisId="r" type="monotone" dataKey="costUsd" name="Cost (USD)" stroke="#2dd4bf" fill="url(#g2)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Spend by model" subtitle={live ? "Routing mix, last 14 days" : "Routing mix this month"}>
          <div className="relative h-44">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={modelMix} dataKey="value" innerRadius={52} outerRadius={75} paddingAngle={3} stroke="none">
                  {modelMix.map((m) => <Cell key={m.name} fill={m.color} />)}
                </Pie>
                <Tooltip {...tooltipStyle} formatter={(v) => cost(Number(v))} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
              <div><p className="text-xl font-bold">{modelTotal < 10 ? cost(modelTotal) : usd(modelTotal)}</p><p className="text-[11px] text-white/50">{live ? "14 days" : "this month"}</p></div>
            </div>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
            {modelMix.map((m) => (
              <div key={m.name} className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full" style={{ background: m.color }} />
                <span className="text-white/65">{m.name}</span>
                <span className="ml-auto font-medium">{Math.round((m.value / modelTotal) * 100)}%</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card title="Latest agent runs" right={<Link to="/traces" className="text-xs text-white/60 hover:text-white">All traces →</Link>} className="mt-4">
        <div className="divide-y divide-white/5">
          {traces.length === 0 && <p className="py-4 text-sm text-white/50">No runs yet. Send a request through the gateway.</p>}
          {traces.slice(0, 4).map((t) => (
            <div key={t.id} className="flex flex-wrap items-center gap-3 py-2.5 text-sm">
              <span className="w-28 shrink-0 font-mono text-xs text-white/50">{t.id}</span>
              <span className="min-w-40 flex-1">{t.workflow}<span className="text-white/45"> · {t.tenant}</span></span>
              <Status value={t.status} />
              <span className="w-16 text-right text-white/60">{dur(t.ms)}</span>
              <span className="w-20 text-right text-white/60">{cost(t.costUsd)}</span>
            </div>
          ))}
        </div>
      </Card>
    </>
  )
}
