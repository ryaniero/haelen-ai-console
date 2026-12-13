# Haelen AI Console

An operations console for multi-tenant AI agents: traffic, cost, latency, human approvals, run traces, eval scores and integration health, all in one place.

> **Status: Phase 1 (front-end shell on mock data).** Every number on screen comes from `src/data/mock.ts`. The phases below replace that with a real gateway, real agents and real evals.

## Why this exists

Agencies that run AI agents for several clients need answers to four questions every day:

1. **Is it working?** Traces of each run, with retries, failures and escalations.
2. **Is it right?** Eval scores against golden sets, with CI blocking any regression.
3. **What does it cost?** Spend per tenant and per model, enforced by a budget.
4. **When does a human step in?** A queue of actions held because they crossed a policy threshold.

## Target architecture

```mermaid
flowchart LR
  subgraph Clients
    A1[WhatsApp agent]:::c
    A2[Enquiry-to-quote agent]:::c
    A3[RAG knowledge agent]:::c
  end
  A1 & A2 & A3 --> GW[LLM Gateway<br/>routing · cache · PII redaction · budgets]
  GW --> M1[Claude] & M2[Gemini] & M3[OpenAI]
  GW --> TR[(Traces<br/>Postgres)]
  A2 --> HQ[(Approval queue)]
  EV[Eval runner in CI] --> ES[(Eval results)]
  TR & HQ & ES --> DB[(Supabase<br/>RLS per tenant)]
  DB --> UI[Haelen AI Console]
  classDef c fill:#2a2550,stroke:#805cf4,color:#fff
```

## Stack

| Layer | Choice | Why |
|---|---|---|
| UI | React 19, Vite, Tailwind v4, Framer Motion, Recharts, lucide-react | Fast iteration, one component library |
| Data and auth | Supabase (Postgres + RLS) | Tenant isolation enforced in the database, not the app |
| Gateway | FastAPI (Phase 2) | Typed, async, easy to test |
| Agents | LangGraph | Explicit state machines with human interrupt points |
| Evals | pytest + golden sets, run in GitHub Actions | Regressions fail the build |

## Run it

```bash
npm install
npm run dev     # http://localhost:5173
npm run build   # static build in dist/
```

## Roadmap

- [x] **Phase 1: UI shell.** Glass layout, Overview, Approvals, Traces, Evals, Clients, Billing and Integrations, all on mock data
- [ ] **Phase 2: Gateway.** FastAPI proxy with model routing, a semantic cache, fallbacks, PII redaction and per-tenant budgets; it writes a trace row for every call
- [ ] **Phase 3: Supabase.** Schema for tenants, traces, approvals and eval_runs; RLS policies; login; swap `mock.ts` for queries
- [ ] **Phase 4: Agent.** A LangGraph enquiry-to-quote agent that sends quotes above a threshold to the approval queue (human interrupt)
- [ ] **Phase 5: Evals in CI.** A golden set for the RAG and quote agents; GitHub Actions blocks a merge when faithfulness drops below 0.85
- [ ] **Phase 6: Docs.** ADRs, known failure modes, a cost model and a 2-minute demo video

## Architecture decision records

See `docs/adr/`. Start with:

- ADR-001: Enforce tenant isolation with Postgres RLS, not app-level filters
- ADR-002: Put routing, caching and budgets in a gateway rather than inside each agent
- ADR-003: Gate deploys on eval regression, not on unit tests alone

## Known limitations (Phase 1)

- All data is mock; no backend exists yet
- Approve and Reject change local state only; the audit trail is lost on refresh
- The JS bundle is not code-split yet (about 900 kB)
