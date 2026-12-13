// One data layer for the console. With VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY set, it reads
// live rows from Supabase as the signed-in user, so RLS decides what they see. Without them it
// returns the demo data in mock.ts. Pages never know which one they got, except via `live`.
import { createClient, type Session, type SupabaseClient } from '@supabase/supabase-js'
import { useEffect, useState } from 'react'
import { daily as mockDaily, tenants as mockTenants, traces as mockTraces, type Tenant } from './mock'

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined
const key = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined
export const supabase: SupabaseClient | null = url && key ? createClient(url, key) : null
export const isLive = !!supabase

export type TraceRow = {
  id: string; tenant: string; workflow: string; status: string
  steps: number; tokens: number; costUsd: number; ms: number; at: string; reason?: string
}
export type DayRow = { day: string; requests: number; costUsd: number }

export type ConsoleData = {
  live: boolean
  loading: boolean
  error?: string
  tenants: Tenant[]
  traces: TraceRow[]
  daily: DayRow[]
  user?: string
}

const demo: ConsoleData = {
  live: false,
  loading: false,
  tenants: mockTenants,
  traces: mockTraces.map((t) => ({ ...t })),
  daily: mockDaily.map(({ day, requests, costUsd }) => ({ day, requests, costUsd })),
}

const dayLabel = (d: Date) => d.toLocaleDateString('en-SG', { day: 'numeric', month: 'short' })

async function loadLive(sb: SupabaseClient): Promise<ConsoleData> {
  const since = new Date(Date.now() - 13 * 864e5)
  since.setHours(0, 0, 0, 0)
  const [ov, tr] = await Promise.all([
    sb.from('tenant_month_overview').select('*'),
    sb.from('traces')
      .select('id, tenant_id, created_at, model, status, attempts, route_reason, prompt_tokens, completion_tokens, cost_usd, latency_ms')
      .gte('created_at', since.toISOString())
      .order('created_at', { ascending: false })
      .limit(5000),
  ])
  if (ov.error) throw ov.error
  if (tr.error) throw tr.error

  const names: Record<string, string> = {}
  const tenants: Tenant[] = (ov.data ?? []).map((r) => {
    names[r.id] = r.name
    return {
      id: r.id, name: r.name, country: '', plan: 'Growth',
      budgetUsd: Number(r.budget_usd), spendUsd: Number(r.spend_usd),
      requests: Number(r.requests), p95ms: Number(r.p95_latency_ms ?? 0),
    }
  })

  const traces: TraceRow[] = (tr.data ?? []).map((r) => ({
    id: r.id,
    tenant: names[r.tenant_id] ?? r.tenant_id,
    workflow: r.model ?? '—',
    status: r.status,
    steps: r.attempts,
    tokens: r.prompt_tokens + r.completion_tokens,
    costUsd: Number(r.cost_usd),
    ms: r.latency_ms ?? 0,
    at: new Date(r.created_at).toLocaleTimeString('en-SG', { hour: '2-digit', minute: '2-digit' }),
    reason: r.route_reason ?? undefined,
  }))

  // Bucket the last 14 days by local date, including empty days.
  const buckets = new Map<string, DayRow>()
  for (let i = 0; i < 14; i++) {
    const d = new Date(since.getTime() + i * 864e5)
    buckets.set(dayLabel(d), { day: dayLabel(d), requests: 0, costUsd: 0 })
  }
  for (const r of tr.data ?? []) {
    const b = buckets.get(dayLabel(new Date(r.created_at)))
    if (b) { b.requests += 1; b.costUsd += Number(r.cost_usd) }
  }

  return { live: true, loading: false, tenants, traces, daily: [...buckets.values()] }
}

export function useConsoleData(): ConsoleData {
  const [state, setState] = useState<ConsoleData>(supabase ? { ...demo, live: true, loading: true, tenants: [], traces: [], daily: [] } : demo)
  useEffect(() => {
    if (!supabase) return
    let alive = true
    loadLive(supabase)
      .then((d) => alive && setState(d))
      .catch((e) => alive && setState((s) => ({ ...s, loading: false, error: String(e.message ?? e) })))
    return () => { alive = false }
  }, [])
  return state
}

export function useSession(): { session: Session | null; ready: boolean } {
  const [session, setSession] = useState<Session | null>(null)
  const [ready, setReady] = useState(!supabase)
  useEffect(() => {
    if (!supabase) return
    supabase.auth.getSession().then(({ data }) => { setSession(data.session); setReady(true) })
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setSession(s))
    return () => data.subscription.unsubscribe()
  }, [])
  return { session, ready }
}
