import { AlertTriangle } from 'lucide-react'
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { evalHistory, evalSuites } from '../data/mock'
import { Card, PageHeader, tooltipStyle, DataBadge } from '../components/ui'

export default function Evals() {
  return (
    <>
      <PageHeader title="Evals" subtitle="Golden-set scores per release. A drop below 0.85 blocks the deploy in CI." badge={<DataBadge live={false} note="live in Phase 5" />} />
      <div className="mb-4 flex items-start gap-3 rounded-2xl border border-alert/30 bg-alert/10 p-4 text-sm">
        <AlertTriangle size={18} className="mt-0.5 shrink-0 text-alert" />
        <p><b>v22 regression caught:</b> citation accuracy fell to 0.79 after the chunk size changed. The deploy was blocked and v23 fixed it.</p>
      </div>
      <Card title="Score trend" subtitle="Faithfulness, answer relevance and citation accuracy">
        <div className="h-72">
          <ResponsiveContainer>
            <LineChart data={evalHistory} margin={{ left: -20, right: 8 }}>
              <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
              <XAxis dataKey="run" stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} axisLine={false} />
              <YAxis domain={[0.7, 1]} stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} axisLine={false} />
              <Tooltip {...tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <ReferenceLine y={0.85} stroke="#fd426f" strokeDasharray="4 4" />
              <Line type="monotone" dataKey="faithfulness" name="Faithfulness" stroke="#a78bfa" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="relevance" name="Relevance" stroke="#2dd4bf" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="citationAcc" name="Citation accuracy" stroke="#feb566" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {evalSuites.map((s) => (
          <div key={s.name} className="glass-card p-5">
            <p className="text-sm text-white/60">{s.name}</p>
            <p className="mt-2 text-2xl font-bold">{Math.round(s.pass * 100)}%</p>
            <p className="mt-1 text-xs text-white/45">
              {s.cases} cases · <span className={s.delta > 0 ? 'text-emerald-400' : s.delta < 0 ? 'text-rose-400' : ''}>{s.delta > 0 ? '+' : ''}{(s.delta * 100).toFixed(0)} pts</span>
            </p>
          </div>
        ))}
      </div>
    </>
  )
}
