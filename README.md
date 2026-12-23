# Haelen AI Console

[![CI](https://github.com/ryaniero/haelen-ai-console/actions/workflows/ci.yml/badge.svg)](https://github.com/ryaniero/haelen-ai-console/actions/workflows/ci.yml)

An operations console for multi-tenant AI agents: traffic, cost, latency, human approvals, run traces, eval scores and integration health, all in one place.

> **Status: Phase 3 of 6.** The gateway writes to Postgres/Supabase, tenant isolation is enforced by row-level security, and the console signs users in and shows live traffic, clients and traces. Approvals, Evals and Integrations still show demo data until Phases 4 and 5. 41 tests run in CI against real Postgres. All tenants, figures and traces are synthetic demo data, not client results.

![Overview: live traffic, spend, p95 latency and failure rate across three client tenants](docs/screenshots/overview.jpg)

<details>
<summary>Traces: every gateway call with model, attempts, tokens, latency and cost</summary>

![Traces page](docs/screenshots/traces.jpg)
</details>

*The screenshots show 240 requests sent through the real gateway by `scripts/demo_traffic.py`, with mock models simulating latency and a 4% failure rate (`MOCK_REALISM=1`). Timestamps were spread over 14 days for the charts. Prompts are short synthetic questions, which is why total spend is cents.*

## Repo layout

```
console/   React dashboard (Vite, Tailwind, Framer Motion, Recharts, supabase-js)
gateway/   FastAPI LLM gateway: routing, fallbacks, cache, PII redaction, budgets, traces
supabase/  SQL migration with RLS policies, plus RLS tests against real Postgres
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
| Gateway | FastAPI, SQLite locally or Postgres via DATABASE_URL | Typed, easy to test, zero setup to start |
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
uvicorn app.main:app --reload --env-file .env   # http://localhost:8000/docs
```

Try it:

```bash
curl -X POST localhost:8000/v1/chat \
  -H 'X-API-Key: demo-kopi' -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"My number is +65 9123 4567, can you deliver Sunday?"}]}'
```

To make demo traffic look like real traffic, start the gateway with `MOCK_REALISM=1`: the mock models then add realistic latency and fail about 4% of calls (`MOCK_FAILURE_RATE`), so fallbacks and failures show up in the traces.

The phone number arrives at the model as `[PHONE]`, the response names the model it routed to and why, and a trace row records tokens, cost and latency. Send the same question again and it comes back from the cache at zero cost.

**Console**

```bash
cd console
npm install
npm run dev     # http://localhost:5173 (demo data until you add Supabase keys)
```

## One-click start on Windows

Double-click `start-dev.bat`. It checks both config files, sets up Python and Node packages on the first run, starts the gateway and the console in two windows, and opens the console in your browser.

## Connect Supabase (Phase 3)

1. **Create a project** at supabase.com. Choose the Singapore region and let Supabase generate the database password; keep it in your password manager.
2. **Run the migration.** Open SQL Editor, paste `supabase/migrations/0001_init.sql`, then Run. It is safe to run twice.
3. **Gateway.** Under Connect, copy the Postgres connection string (session pooler) into `gateway/.env` as `DATABASE_URL`, then start the gateway. It creates the three demo tenants on first start.
4. **Console.** Copy the project URL and the anon (publishable) key into `console/.env.local` as `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. Never use the service-role key in the console.
5. **Create your user.** Go to Authentication, then Users, then Add user, and tick auto-confirm. Then in SQL Editor make yourself agency admin:

   ```sql
   update auth.users
   set raw_app_meta_data = raw_app_meta_data || '{"role":"agency_admin"}'::jsonb
   where email = 'you@example.com';
   ```

   For a client login, use `'{"tenant_id":"t2"}'` in place of the role. Sign out and back in after changing claims.
6. Send a few requests through the gateway, then refresh the console. The badge reads **Live from Supabase**.

## Testing against Postgres

```bash
export TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres
cd gateway && pytest -q          # 31 tests: the gateway suite on SQLite and on Postgres, plus PII
cd .. && pytest supabase/tests   # 10 RLS tests
```

Without `TEST_DATABASE_URL`, the Postgres tests are skipped and the SQLite tests still run. Each run creates and drops its own database.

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
- A signed-in client user reads only their own tenant's rows; an agency admin reads all; nobody can write through the API or read API-key hashes (`supabase/tests/test_rls.py`)
- The tests were checked by deliberately breaking redaction, cache isolation, the RLS policy and the view's `security_invoker` option: each break makes tests fail

## Roadmap

- [x] **Phase 1: UI shell.** Glass layout, Overview, Approvals, Traces, Evals, Clients, Billing and Integrations, all on mock data
- [x] **Phase 2: Gateway.** FastAPI proxy with model routing, a near-duplicate cache, fallbacks, PII redaction and per-tenant budgets; it writes a trace row for every call. Tests run in GitHub Actions
- [x] **Phase 3: Supabase.** Schema and RLS for tenants and traces, Postgres store for the gateway, sign-in and live Overview, Traces, Clients and Billing in the console. Approvals and eval tables arrive with Phases 4 and 5
- [ ] **Phase 4: Agent.** A LangGraph enquiry-to-quote agent that sends quotes above a threshold to the approval queue (human interrupt)
- [ ] **Phase 5: Evals in CI.** A golden set for the RAG and quote agents; GitHub Actions blocks a merge when faithfulness drops below 0.85
- [ ] **Phase 6: Docs.** ADRs, known failure modes, a cost model and a 2-minute demo video

## Architecture decision records

See `docs/adr/`. Start with:

- ADR-001: Enforce tenant isolation with Postgres RLS, not app-level filters
- ADR-002: Put routing, caching, redaction and budgets in a gateway rather than inside each agent
- ADR-003 (planned): Gate deploys on eval regression, not on unit tests alone

## Known limitations

- Approvals, Evals, Integrations and the spend-by-model chart still show demo data
- The console's live mode was tested in a browser against a local Postgres with RLS, standing in for Supabase's API; it has not yet been run against a hosted Supabase project
- The gateway uses one Postgres connection behind a lock; use a connection pool before real traffic
- The cache matches near-identical wording, not paraphrases (no embeddings yet; see ADR-002)
- PII redaction is regex-based and does not catch names or street addresses
- Token counts for the budget check are estimated at ~4 characters per token before the call
- The Anthropic and Gemini adapters follow the public APIs but have not been run against live keys in CI; the tests use mocks
- Approve and Reject in the console change local state only
- The console bundle is not code-split yet (about 900 kB)
