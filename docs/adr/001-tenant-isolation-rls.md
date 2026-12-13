# ADR-001: Enforce tenant isolation with Postgres row-level security

**Status:** Accepted · **Date:** 2026-12-12

## Context
The console and the gateway serve several client tenants from one database. A single missing `WHERE tenant_id = ?` in application code would leak one client's traces, prompts or spend to another.

## Decision
Every tenant-scoped table (`traces`, `approvals`, `eval_runs`, `budgets`) carries `tenant_id`, and a Supabase RLS policy restricts rows to the tenant in the caller's JWT claims. The service role is used only by the gateway's write path.

## Consequences
- Isolation is enforced by the database, so an application bug cannot bypass it.
- Cross-tenant admin views (Ryan's console) need an explicit `agency_admin` role and policy.
- Policies must be tested: add a pytest suite that signs in as tenant A and asserts it can read zero rows belonging to tenant B.
