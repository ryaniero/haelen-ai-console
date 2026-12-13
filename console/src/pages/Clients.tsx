import { Bar, DataBadge, PageHeader, cost, dur, usd } from '../components/ui'
import { useData } from '../components/Layout'

export default function Clients({ billing = false }: { billing?: boolean }) {
  const { live, tenants } = useData()
  return (
    <>
      <PageHeader
        title={billing ? 'Billing' : 'Clients'}
        badge={<DataBadge live={live} />}
        subtitle={billing ? 'LLM spend against each tenant’s monthly budget. The gateway throttles at 100%.' : 'Tenants isolated by row-level security, each with its own keys, budget and routing policy'}
      />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {tenants.map((t) => {
          const pct = t.budgetUsd ? t.spendUsd / t.budgetUsd : 0
          return (
            <div key={t.id} className="glass-card p-5">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold">{t.name}</h3>
                  <p className="text-xs text-white/50">{live ? `Tenant ${t.id}` : `${t.country} · ${t.plan}`}</p>
                </div>
                {pct > 0.9 && <span className="pill bg-alert/15 text-alert">near cap</span>}
              </div>
              <div className="mt-4 space-y-1.5">
                <div className="flex justify-between text-xs text-white/60"><span>Budget used</span><span>{t.spendUsd < 10 ? cost(t.spendUsd) : usd(t.spendUsd)} / {usd(t.budgetUsd)}</span></div>
                <Bar pct={pct} />
              </div>
              <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-white/5 p-2"><p className="text-white/45">Requests</p><p className="font-semibold">{t.requests.toLocaleString()}</p></div>
                <div className="rounded-lg bg-white/5 p-2"><p className="text-white/45">p95 latency</p><p className="font-semibold">{dur(t.p95ms)}</p></div>
              </div>
            </div>
          )
        })}
      </div>
    </>
  )
}
