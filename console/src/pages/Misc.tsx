import { Plug, Wrench } from 'lucide-react'
import { integrations } from '../data/mock'
import { PageHeader, Status, DataBadge } from '../components/ui'

export function Integrations() {
  return (
    <>
      <PageHeader title="Integrations" subtitle="MCP servers, channels and data stores, each with the scopes it has been granted" badge={<DataBadge live={false} note="live in Phase 4" />} />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {integrations.map((i) => (
          <div key={i.name} className="glass-card p-5">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-white/10 p-2.5"><Plug size={16} /></div>
                <div><h3 className="font-semibold">{i.name}</h3><p className="text-xs text-white/50">{i.kind}</p></div>
              </div>
              <Status value={i.status} />
            </div>
            <p className="mt-4 text-xs text-white/60">{i.detail}</p>
          </div>
        ))}
      </div>
    </>
  )
}

export function Placeholder({ title, note }: { title: string; note: string }) {
  return (
    <>
      <PageHeader title={title} />
      <div className="glass-card flex flex-col items-center gap-3 p-12 text-center text-white/60">
        <Wrench size={28} />
        <p className="max-w-md text-sm">{note}</p>
      </div>
    </>
  )
}
