import { useState } from 'react'
import { DataBadge, PageHeader, Status, cost, dur } from '../components/ui'
import { useData } from '../components/Layout'

const filters = ['all', 'ok', 'retried', 'escalated', 'failed', 'rejected_budget'] as const

export default function Traces() {
  const { live, traces } = useData()
  const [f, setF] = useState<(typeof filters)[number]>('all')
  const rows = traces.filter((t) => f === 'all' || t.status === f)
  return (
    <>
      <PageHeader title="Traces" subtitle={live ? "Every gateway call: model, attempts, tokens, cost and outcome" : "Every agent run, with steps, tokens, cost and outcome"} badge={<DataBadge live={live} />} />
      <div className="mb-4 flex flex-wrap gap-2">
        {filters.map((x) => (
          <button key={x} onClick={() => setF(x)} className={`btn ${f === x ? 'bg-white text-slate-900' : 'glass hover:bg-white/15'}`}>{x.replace('_', ' ')}</button>
        ))}
      </div>
      <div className="glass-card overflow-x-auto">
        <table className="w-full min-w-[720px] text-sm">
          <thead className="text-left text-xs uppercase tracking-wider text-white/45">
            <tr>{['Run', 'Time', live ? 'Model' : 'Workflow', 'Client', 'Status', live ? 'Attempts' : 'Steps', 'Tokens', 'Latency', 'Cost'].map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {rows.map((t) => (
              <tr key={t.id} className="hover:bg-white/5" title={t.reason}>
                <td className="px-4 py-3 font-mono text-xs text-white/60">{t.id}</td>
                <td className="px-4 py-3 text-white/60">{t.at}</td>
                <td className="px-4 py-3">{t.workflow}</td>
                <td className="px-4 py-3 text-white/70">{t.tenant}</td>
                <td className="px-4 py-3"><Status value={t.status} /></td>
                <td className="px-4 py-3">{t.steps}</td>
                <td className="px-4 py-3">{t.tokens.toLocaleString()}</td>
                <td className="px-4 py-3">{dur(t.ms)}</td>
                <td className="px-4 py-3">{cost(t.costUsd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
