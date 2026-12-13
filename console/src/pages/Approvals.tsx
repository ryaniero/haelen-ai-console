import { AnimatePresence, motion } from 'framer-motion'
import { Check, Clock, X } from 'lucide-react'
import { useState } from 'react'
import { approvals as seed } from '../data/mock'
import { Bar, PageHeader, usd, DataBadge } from '../components/ui'

export default function Approvals() {
  const [items, setItems] = useState(seed)
  const [log, setLog] = useState<string[]>([])
  const decide = (id: string, ok: boolean) => {
    setItems((xs) => xs.filter((x) => x.id !== id))
    setLog((l) => [`${id} ${ok ? 'approved' : 'rejected'} by Ryan`, ...l])
  }

  return (
    <>
      <PageHeader title="Approvals" subtitle="Agent actions held for a human because they crossed a policy threshold" badge={<DataBadge live={false} note="live in Phase 4" />} />
      {items.length === 0 && <div className="glass-card p-10 text-center text-white/60">Queue clear. Nice.</div>}
      <div className="grid gap-4 md:grid-cols-2">
        <AnimatePresence>
          {items.map((a) => (
            <motion.div key={a.id} layout exit={{ opacity: 0, scale: 0.95 }} className="glass-card p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs text-white/50">{a.kind} · {a.id} · {a.tenant}</p>
                  <h3 className="mt-1 font-semibold">{a.summary}</h3>
                </div>
                {a.amountUsd !== undefined && <p className="text-lg font-bold">{usd(a.amountUsd)}</p>}
              </div>
              <p className="mt-3 rounded-lg bg-accent/10 px-3 py-2 text-xs text-accent">Held: {a.reason}</p>
              <div className="mt-3 space-y-1">
                <div className="flex justify-between text-xs text-white/55"><span>Agent confidence</span><span>{Math.round(a.confidence * 100)}%</span></div>
                <Bar pct={a.confidence} tone={a.confidence < 0.6 ? 'bg-alert' : a.confidence < 0.8 ? 'bg-accent' : 'bg-teal-400'} />
              </div>
              <div className="mt-4 flex items-center gap-2">
                <span className="flex items-center gap-1 text-xs text-white/45"><Clock size={12} />{a.ageMin} min waiting</span>
                <button className="btn-ghost ml-auto" onClick={() => decide(a.id, false)}><X size={14} />Reject</button>
                <button className="btn-primary" onClick={() => decide(a.id, true)}><Check size={14} />Approve</button>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
      {log.length > 0 && (
        <div className="glass-card mt-4 p-4 text-xs text-white/60">
          <p className="mb-2 font-semibold text-white/80">Audit trail (this session)</p>
          {log.map((l, i) => <p key={i}>• {l}</p>)}
        </div>
      )}
    </>
  )
}
