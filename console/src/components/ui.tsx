import { motion } from 'framer-motion'
import { ArrowDownRight, ArrowUpRight, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

export function PageHeader({ title, subtitle, actions, badge }: { title: string; subtitle?: string; actions?: ReactNode; badge?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <div className="flex flex-wrap items-center gap-3"><h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{title}</h1>{badge}</div>
        {subtitle && <p className="mt-1 text-sm text-white/55">{subtitle}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  )
}

export function StatsCard({
  title, value, change, hint, icon: Icon, tone = 'brand', goodWhenDown = false,
}: {
  title: string; value: string; change?: number; hint?: string; icon: LucideIcon; goodWhenDown?: boolean
  tone?: 'brand' | 'teal' | 'accent' | 'alert'
}) {
  const tones = {
    brand: 'from-brand/40 to-brand/5',
    teal: 'from-teal-400/40 to-teal-400/5',
    accent: 'from-accent/40 to-accent/5',
    alert: 'from-alert/40 to-alert/5',
  }
  const up = (change ?? 0) >= 0
  const good = goodWhenDown ? !up : up
  return (
    <motion.div whileHover={{ y: -4 }} transition={{ type: 'spring', stiffness: 300, damping: 20 }} className="glass-card p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-white/60">{title}</p>
          <h2 className="mt-2 text-2xl font-bold">{value}</h2>
        </div>
        <div className={`rounded-xl bg-gradient-to-br p-2.5 ${tones[tone]}`}>
          <Icon size={18} />
        </div>
      </div>
      <div className="mt-3 flex items-center gap-2 text-xs">
        {change !== undefined && (
          <span className={`flex items-center gap-0.5 font-medium ${good ? 'text-emerald-400' : 'text-rose-400'}`}>
            {up ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
            {Math.abs(change)}%
          </span>
        )}
        {hint && <span className="text-white/45">{hint}</span>}
      </div>
    </motion.div>
  )
}

export function Card({ title, subtitle, right, children, className = '' }: {
  title?: string; subtitle?: string; right?: ReactNode; children: ReactNode; className?: string
}) {
  return (
    <div className={`glass-card p-5 ${className}`}>
      {(title || right) && (
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            {title && <h3 className="font-semibold">{title}</h3>}
            {subtitle && <p className="text-xs text-white/50">{subtitle}</p>}
          </div>
          {right}
        </div>
      )}
      {children}
    </div>
  )
}

const statusStyles: Record<string, string> = {
  ok: 'bg-emerald-400/15 text-emerald-300',
  healthy: 'bg-emerald-400/15 text-emerald-300',
  retried: 'bg-accent/15 text-accent',
  degraded: 'bg-accent/15 text-accent',
  escalated: 'bg-brand/25 text-violet-200',
  failed: 'bg-alert/15 text-alert',
  down: 'bg-alert/15 text-alert',
}

export function Status({ value }: { value: string }) {
  return <span className={`pill ${statusStyles[value] ?? 'bg-white/10'}`}>● {value}</span>
}

export function Bar({ pct, tone }: { pct: number; tone?: string }) {
  const color = tone ?? (pct > 0.9 ? 'bg-alert' : pct > 0.75 ? 'bg-accent' : 'bg-teal-400')
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
      <motion.div initial={{ width: 0 }} animate={{ width: `${Math.min(pct, 1) * 100}%` }} transition={{ duration: 0.8 }} className={`h-full ${color}`} />
    </div>
  )
}

export const usd = (n: number, dp = 0) => '$' + n.toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp })
// Per-call costs are often fractions of a cent; show enough digits to be non-zero.
export const cost = (n: number) => (n > 0 && n < 0.01 ? usd(n, 4) : usd(n, 2))
export const dur = (ms: number) => (ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)}s`)

export const tooltipStyle = {
  contentStyle: { background: 'rgba(15,20,40,0.9)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: 12, color: '#fff' },
  labelStyle: { color: 'rgba(255,255,255,0.7)' },
}

export function DataBadge({ live, note }: { live: boolean; note?: string }) {
  return live
    ? <span className="pill bg-emerald-400/15 text-emerald-300">● Live from Supabase</span>
    : <span className="pill bg-white/10 text-white/60" title={note}>Demo data{note ? ` · ${note}` : ''}</span>
}
