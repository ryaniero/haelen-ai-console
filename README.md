# Haelen AI Console

An operations console for multi-tenant AI agents: traffic, cost, latency, human approvals, run traces, eval scores and integration health, all in one place.

> **Status: Phase 2 of 6.** The LLM gateway works and is tested (18 tests, run in CI). The console still shows mock data from `console/src/data/mock.ts`; Phase 3 connects it to the gateway. All tenants, figures and traces are synthetic demo data, not client results.

## Repo layout

```
console/   React dashboard (Vite, Tailwind, Framer Motion, Recharts)
gateway/   FastAPI LLM gateway: routing, fallbacks, cache, PII redaction, budgets, traces
docs/adr/  Architecture decision records
```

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
| Gateway | FastAPI + SQLite (Postgres in Phase 3) | Typed, easy to test, zero setup |
| Agents | LangGraph | Explicit state machines with human interrupt points |
| Evals | pytest + golden sets, run in GitHub Actions | Regressions fail the build |

## Run it

**Gateway** (works with no API keys: every model falls back to a deterministic mock)

```bash
cd gateway
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # optional: add ANTHROPIC_API_KEY / GEMINI_API_KEY
pytest -q                       # 18 tests
uvicorn app.main:app --reload   # http://localhost:8000/docs
```

Try it:

```bash
curl -X POST localhost:8000/v1/chat \
  -H 'X-API-Key: demo-kopi' -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"My number is +65 9123 4567, can you deliver Sunday?"}]}'
```

The phone number arrives at the model as `[PHONE]`, the response names the model it routed to and why, and a trace row records tokens, cost and latency. Send the same question again and it comes back from the cache at zero cost.

**Console**

```bash
cd console
npm install
npm run dev     # http://localhost:5173
```

## Gateway API

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/v1/chat` | `X-API-Key` | Send messages; returns content, model, cost, cache hit, route reason, redaction counts |
| GET | `/v1/traces` | `X-API-Key` | This tenant's traces only |
| GET | `/v1/usage` | `X-API-Key` | Month-to-date spend against budget |
| GET | `/admin/overview` | `X-Admin-Key` | Cross-tenant rollup for the console |
| GET | `/healthz` | none | Liveness and configured models |

## What the tests prove

- PII (email, phone, SG NRIC, Luhn-valid cards) is redacted before the model sees it, and ordinary numbers are left alone
- Tenant A cannot read Tenant B's traces, and never receives B's cached answer
- Routing follows tier, tenant policy, prompt length and each tenant's allowed models
- When the primary model fails, the next one answers and the trace shows `retried`; when all fail, the trace shows `failed` and the API returns 502
- A tenant over budget gets HTTP 402 before any money is spent, and a warning header appears from 80% of budget
- The tests were checked by deliberately breaking redaction and cache isolation: each break makes a test fail

## Roadmap

- [x] **Phase 1: UI shell.** Glass layout, Overview, Approvals, Traces, Evals, Clients, Billing and Integrations, all on mock data
- [x] **Phase 2: Gateway.** FastAPI proxy with model routing, a near-duplicate cache, fallbacks, PII redaction and per-tenant budgets; it writes a trace row for every call. Tests run in GitHub Actions
- [ ] **Phase 3: Supabase.** Schema for tenants, traces, approvals and eval_runs; RLS policies; login; swap `mock.ts` for queries
- [ ] **Phase 4: Agent.** A LangGraph enquiry-to-quote agent that sends quotes above a threshold to the approval queue (human interrupt)
- [ ] **Phase 5: Evals in CI.** A golden set for the RAG and quote agents; GitHub Actions blocks a merge when faithfulness drops below 0.85
- [ ] **Phase 6: Docs.** ADRs, known failure modes, a cost model and a 2-minute demo video

## Architecture decision records

See `docs/adr/`. Start with:

- ADR-001: Enforce tenant isolation with Postgres RLS, not app-level filters
- ADR-002: Put routing, caching, redaction and budgets in a gateway rather than inside each agent
- ADR-003 (planned): Gate deploys on eval regression, not on unit tests alone

## Known limitations

- The console still reads mock data; it is not wired to the gateway until Phase 3
- The cache matches near-identical wording, not paraphrases (no embeddings yet; see ADR-002)
- PII redaction is regex-based and does not catch names or street addresses
- Token counts for the budget check are estimated at ~4 characters per token before the call
- The Anthropic and Gemini adapters follow the public APIs but have not been run against live keys in CI; the tests use mocks
- Approve and Reject in the console change local state only
- The console bundle is not code-split yet (about 900 kB)
