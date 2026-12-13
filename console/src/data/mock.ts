// Mock data. Every export here is the shape a real API endpoint should return later.
// Swap these for Supabase queries / gateway API calls without touching the pages.

export type Tenant = {
  id: string
  name: string
  country: string
  plan: 'Starter' | 'Growth' | 'Enterprise'
  budgetUsd: number
  spendUsd: number
  requests: number
  p95ms: number
}

export const tenants: Tenant[] = [
  { id: 't1', name: 'Northwind Manufacturing', country: 'SG', plan: 'Enterprise', budgetUsd: 1500, spendUsd: 1184, requests: 48210, p95ms: 2140 },
  { id: 't2', name: 'Kopi Collective', country: 'MY', plan: 'Growth', budgetUsd: 600, spendUsd: 571, requests: 19873, p95ms: 1620 },
  { id: 't3', name: 'Harbour Dental Group', country: 'AU', plan: 'Growth', budgetUsd: 500, spendUsd: 212, requests: 9120, p95ms: 1480 },
  { id: 't4', name: 'Saigon Freight Co.', country: 'VN', plan: 'Starter', budgetUsd: 200, spendUsd: 96, requests: 4410, p95ms: 1890 },
  { id: 't5', name: 'Lumen Wealth', country: 'SG', plan: 'Enterprise', budgetUsd: 1200, spendUsd: 402, requests: 15302, p95ms: 2410 },
]

export const daily = Array.from({ length: 14 }, (_, i) => {
  const d = new Date(2026, 11, 12 - 13 + i)
  const base = 5200 + Math.round(Math.sin(i / 2) * 900) + i * 120
  return {
    day: d.toLocaleDateString('en-SG', { day: 'numeric', month: 'short' }),
    requests: base,
    // cost falls relative to traffic as the semantic cache warms up
    costUsd: Math.round(base * 0.026 * (1 - (0.28 + (i / 13) * 0.14))),
    cacheHit: 0.28 + (i / 13) * 0.14,
  }
})

export const costByModel = [
  { name: 'Claude Sonnet', value: 1240, color: '#805cf4' },
  { name: 'Gemini Flash', value: 610, color: '#2dd4bf' },
  { name: 'GPT mini', value: 395, color: '#feb566' },
  { name: 'Local embed', value: 220, color: '#fd426f' },
]

export type Approval = {
  id: string
  tenant: string
  kind: 'Quote' | 'Refund' | 'Outbound email'
  summary: string
  amountUsd?: number
  confidence: number
  reason: string
  ageMin: number
}

export const approvals: Approval[] = [
  { id: 'Q-2291', tenant: 'Northwind Manufacturing', kind: 'Quote', summary: '1,200 × flange bolts M16, galvanised, 3-week lead', amountUsd: 18420, confidence: 0.82, reason: 'Above $10k auto-approve threshold', ageMin: 12 },
  { id: 'Q-2290', tenant: 'Northwind Manufacturing', kind: 'Quote', summary: 'Custom bracket, drawing attached, material not in catalogue', amountUsd: 6300, confidence: 0.54, reason: 'Low extraction confidence on material spec', ageMin: 41 },
  { id: 'R-118', tenant: 'Kopi Collective', kind: 'Refund', summary: 'Damaged delivery, order #88213', amountUsd: 64, confidence: 0.91, reason: 'Refund policy requires human sign-off', ageMin: 7 },
  { id: 'E-731', tenant: 'Harbour Dental Group', kind: 'Outbound email', summary: 'Recall reminder batch (212 patients)', confidence: 0.88, reason: 'Bulk send above 100 recipients', ageMin: 95 },
]

export type Trace = {
  id: string
  tenant: string
  workflow: string
  status: 'ok' | 'retried' | 'failed' | 'escalated'
  steps: number
  tokens: number
  costUsd: number
  ms: number
  at: string
}

export const traces: Trace[] = [
  { id: 'run_8f21', tenant: 'Northwind Manufacturing', workflow: 'enquiry-to-quote', status: 'escalated', steps: 7, tokens: 18240, costUsd: 0.21, ms: 9420, at: '21:04' },
  { id: 'run_8f20', tenant: 'Kopi Collective', workflow: 'whatsapp-sales-agent', status: 'ok', steps: 4, tokens: 3120, costUsd: 0.02, ms: 1710, at: '21:03' },
  { id: 'run_8f1f', tenant: 'Lumen Wealth', workflow: 'kb-rag-answer', status: 'ok', steps: 3, tokens: 6440, costUsd: 0.05, ms: 2280, at: '21:02' },
  { id: 'run_8f1e', tenant: 'Saigon Freight Co.', workflow: 'invoice-extract', status: 'retried', steps: 5, tokens: 9210, costUsd: 0.07, ms: 6120, at: '21:00' },
  { id: 'run_8f1d', tenant: 'Harbour Dental Group', workflow: 'kb-rag-answer', status: 'failed', steps: 2, tokens: 1830, costUsd: 0.01, ms: 30000, at: '20:58' },
  { id: 'run_8f1c', tenant: 'Northwind Manufacturing', workflow: 'enquiry-to-quote', status: 'ok', steps: 6, tokens: 15110, costUsd: 0.17, ms: 7830, at: '20:55' },
]

export const evalHistory = Array.from({ length: 10 }, (_, i) => ({
  run: `v${i + 14}`,
  faithfulness: [0.86, 0.87, 0.88, 0.88, 0.9, 0.89, 0.91, 0.91, 0.84, 0.9][i],
  relevance: [0.81, 0.82, 0.82, 0.84, 0.84, 0.85, 0.86, 0.87, 0.86, 0.88][i],
  citationAcc: [0.78, 0.8, 0.83, 0.83, 0.85, 0.86, 0.86, 0.88, 0.79, 0.89][i],
}))

export const evalSuites = [
  { name: 'RAG golden set (Lumen KB)', cases: 120, pass: 0.92, delta: +0.03 },
  { name: 'Quote extraction (Northwind)', cases: 80, pass: 0.86, delta: -0.02 },
  { name: 'WhatsApp intent routing', cases: 150, pass: 0.95, delta: +0.01 },
  { name: 'PII redaction', cases: 60, pass: 1.0, delta: 0 },
]

export const integrations = [
  { name: 'Xero MCP', kind: 'MCP server', status: 'healthy', detail: 'read:invoices, write:quotes · 4 tenants' },
  { name: 'Shopify MCP', kind: 'MCP server', status: 'healthy', detail: 'read:orders · 1 tenant' },
  { name: 'WhatsApp Business', kind: 'Channel', status: 'degraded', detail: 'Webhook latency 3.2s (p95)' },
  { name: 'Pinecone', kind: 'Vector store', status: 'healthy', detail: '3 indexes · 412k vectors' },
  { name: 'Supabase', kind: 'Database / auth', status: 'healthy', detail: 'RLS on all tenant tables' },
  { name: 'Slack', kind: 'Channel', status: 'down', detail: 'Token expired 2h ago' },
]
