# ADR-002: Put routing, caching, redaction and budgets in one gateway, not inside each agent

**Status:** Accepted · **Date:** 2026-12-12

## Context
Haelen runs several agents (WhatsApp sales agent, enquiry-to-quote agent, RAG knowledge agent) for several client tenants. Each agent needs the same cross-cutting behaviour: choose a model, fall back when a provider fails, avoid paying twice for the same question, keep personal data away from third-party models, stop spending when a client's budget runs out, and leave a trace of every call.

If each agent implements these itself, the rules drift. One agent forgets to redact, another has no budget check, and there is no single place to answer "what did Client X spend last month, and on which model?"

## Decision
Every model call from every agent goes through one HTTP gateway (`gateway/`). The gateway runs a fixed pipeline:

`authenticate tenant → redact PII → route → budget check → tenant-scoped cache → call with fallback → write trace`

Agents send messages and an optional `tier` (`fast`, `quality` or `auto`). They never hold provider API keys.

## Choices inside the gateway

| Concern | Phase 2 choice | Why | When to change |
|---|---|---|---|
| Routing | Rule-based chains (cost-first or quality-first) | Every decision is explainable in one line, stored in `route_reason` | When eval data shows a cheaper model is good enough for a task class |
| Fallback | One attempt per model, then the next model in the chain | Simple to reason about; outages show as `retried` traces | Add per-provider circuit breakers once traffic justifies it |
| Cache | Token-set Jaccard ≥ 0.9, scoped per tenant and primary model | No embedding model or vector store needed; deterministic and testable | Switch to embeddings when paraphrased questions are common (measure the miss rate first) |
| PII | Regex for email, phone, SG NRIC/FIN, Luhn-valid cards | Fast, deterministic, auditable | Add an NER model for names and addresses for healthcare clients |
| Budgets | Hard stop (HTTP 402) on a worst-case projection, warning header at 80% | A client is never billed beyond what they agreed | Per-workflow budgets if a client asks |
| Storage | SQLite | Zero setup for Phase 2 | Phase 3: Supabase Postgres with RLS (ADR-001) |

## Consequences
- **Good:** one place to enforce policy, one audit trail, provider keys in one service, and the console reads everything from one table.
- **Cost:** an extra network hop (a few ms locally) and a single point of failure. Mitigation: the gateway is stateless apart from the database, so run two instances behind a load balancer.
- **Risk:** the cache could serve a stale answer when the underlying data changes. Mitigation: a 1-hour TTL by default; workflows that read live data (stock, prices) should send `tier=quality` with caching disabled (Phase 3).
