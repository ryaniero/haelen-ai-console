# ADR-001: Enforce tenant isolation with Postgres row-level security

**Status:** Accepted, implemented in Phase 3 · **Date:** 2026-12-12

## Context
The console and the gateway serve several client tenants from one database. A single missing `WHERE tenant_id = ?` in application code would leak one client's traces, prompts or spend to another.

## Decision
Every tenant-scoped table carries `tenant_id`. Supabase RLS policies restrict `authenticated` users to rows whose `tenant_id` matches `app_metadata.tenant_id` in their JWT, or to every row if `app_metadata.role = 'agency_admin'`. The gateway writes with the database owner connection and still filters every read by tenant in code, so isolation has two independent walls.

## Implementation details that matter
- **Claims come from `app_metadata`, never `user_metadata`.** Users can edit their own `user_metadata` through the Supabase client; only the service role can set `app_metadata`. A test asserts that a `tenant_id` placed anywhere else grants nothing.
- **No write policies for `authenticated`.** With RLS forced on, insert, update and delete are denied. The console is read-only by design; writes go through the gateway.
- **Column-level grant hides `api_key_hash`.** Even an agency admin cannot select it through the API, and `select *` on `tenants` is refused.
- **The overview view uses `security_invoker = true`.** A Postgres view normally runs with its owner's rights, which would bypass RLS and show every tenant to every signed-in user. A test fails if the option is removed, and was checked by removing it.

## Consequences
- An application bug in the console cannot leak another tenant's rows; the database refuses.
- Assigning a user to a tenant is a service-role action (SQL or an admin API call). The user must sign in again to get a token with the new claims.
- 10 tests in `supabase/tests/test_rls.py` run against real Postgres in CI. Removing the tenant filter from the policy makes 4 of them fail; removing `security_invoker` makes 2 fail.
