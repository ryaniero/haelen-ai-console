import { Activity, DollarSign, Gauge, ShieldCheck } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { approvals, costByModel, daily, traces } from '../data/mock'
import { Card, PageHeader, StatsCard, Status, tooltipStyle, usd } from '../components/ui'

export default function Overview() {
  const totalReq = daily.reduce((s, d) => s + d.requests, 0)
  const totalCost = daily.reduce((s, d) => s + d.costUsd, 0)
  const modelTotal = costByModel.reduce((s, m) => s + m.value, 0)
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'

  return (
    <>
      <PageHeader
        title={`${greeting}, Ryan`}
        subtitle="Last 14 days across 5 client tenants · all figures are mock data"
        actions={<><Link to="/traces" className="btn-ghost">View traces</Link><Link to="/approvals" className="btn-primary">Review {approvals.length} approvals</Link></>}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatsCard title="Requests" value={totalReq.toLocaleString()} change={12.4} hint="vs prior 14d" icon={Activity} tone="brand" />
        <StatsCard title="LLM spend" value={usd(totalCost)} change={-6.1} hint="cache hit 42%" icon={DollarSign} tone="accent" goodWhenDown />
        <StatsCard title="p95 latency" value="2.1s" change={-8.3} hint="target < 2.5s" icon={Gauge} tone="teal" goodWhenDown />
        <StatsCard title="Eval pass rate" value="90.4%" change={2.1} hint="golden sets, v23" icon={ShieldCheck} tone="alert" />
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

        <Card title="Spend by model" subtitle="Routing mix this month">
          <div className="relative h-44">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={costByModel} dataKey="value" innerRadius={52} outerRadius={75} paddingAngle={3} stroke="none">
                  {costByModel.map((m) => <Cell key={m.name} fill={m.color} />)}
                </Pie>
                <Tooltip {...tooltipStyle} formatter={(v) => usd(Number(v))} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
              <div><p className="text-xl font-bold">{usd(modelTotal)}</p><p className="text-[11px] text-white/50">this month</p></div>
            </div>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
            {costByModel.map((m) => (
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
          {traces.slice(0, 4).map((t) => (
            <div key={t.id} className="flex flex-wrap items-center gap-3 py-2.5 text-sm">
              <span className="w-16 font-mono text-xs text-white/50">{t.id}</span>
              <span className="min-w-40 flex-1">{t.workflow}<span className="text-white/45"> · {t.tenant}</span></span>
              <Status value={t.status} />
              <span className="w-16 text-right text-white/60">{(t.ms / 1000).toFixed(1)}s</span>
              <span className="w-14 text-right text-white/60">{usd(t.costUsd, 2)}</span>
            </div>
          ))}
        </div>
      </Card>
    </>
  )
}
