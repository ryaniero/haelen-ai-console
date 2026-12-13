-- Haelen AI Console: initial schema with tenant isolation enforced by row-level security.
-- See docs/adr/001-tenant-isolation-rls.md.
--
-- Who can do what:
--   service_role / postgres  The gateway. Writes traces, reads everything. Bypasses RLS.
--   authenticated            A signed-in console user. Reads only rows of the tenant in their JWT
--                            (app_metadata.tenant_id); an agency_admin reads every tenant. Never writes.
--   anon                     Nothing.
--
-- Tenant and role live in app_metadata, which only the service role can set. A user cannot
-- edit their own claims to see another tenant.

-- ---------------------------------------------------------------- helpers
create or replace function public.current_tenant() returns text
language sql stable as $$
  select nullif(auth.jwt() -> 'app_metadata' ->> 'tenant_id', '')
$$;

create or replace function public.is_agency_admin() returns boolean
language sql stable as $$
  select coalesce(auth.jwt() -> 'app_metadata' ->> 'role', '') = 'agency_admin'
$$;

-- ---------------------------------------------------------------- tables
create table if not exists public.tenants (
  id                  text primary key,
  name                text not null,
  api_key_hash        text not null unique,          -- sha256 of the tenant's gateway key; never exposed
  monthly_budget_usd  numeric(12,2) not null check (monthly_budget_usd >= 0),
  policy              text not null default 'cost' check (policy in ('cost', 'quality')),
  allowed_models      text[],
  created_at          timestamptz not null default now()
);

create table if not exists public.traces (
  id                 text primary key,
  tenant_id          text not null references public.tenants(id) on delete cascade,
  created_at         timestamptz not null default now(),
  model              text,
  status             text not null check (status in ('ok','retried','failed','escalated','rejected_budget')),
  attempts           int not null default 0,
  route_reason       text,
  prompt_tokens      int not null default 0,
  completion_tokens  int not null default 0,
  cost_usd           numeric(12,6) not null default 0,
  latency_ms         int,
  cache_hit          boolean not null default false,
  redactions         jsonb not null default '{}'::jsonb,
  error              text
);

create index if not exists traces_tenant_time on public.traces (tenant_id, created_at desc);

-- ---------------------------------------------------------------- RLS
alter table public.tenants enable row level security;
alter table public.tenants force row level security;
alter table public.traces  enable row level security;
alter table public.traces  force row level security;

drop policy if exists tenants_read on public.tenants;
create policy tenants_read on public.tenants
  for select to authenticated
  using (id = public.current_tenant() or public.is_agency_admin());

drop policy if exists traces_read on public.traces;
create policy traces_read on public.traces
  for select to authenticated
  using (tenant_id = public.current_tenant() or public.is_agency_admin());

-- No insert/update/delete policies for authenticated: with RLS on, those are denied.

-- ---------------------------------------------------------------- grants
revoke all on public.tenants, public.traces from anon, authenticated;
-- Column-level grant: console users never see api_key_hash, even for their own tenant.
grant select (id, name, monthly_budget_usd, policy, allowed_models, created_at) on public.tenants to authenticated;
grant select on public.traces to authenticated;

-- ---------------------------------------------------------------- admin view
-- security_invoker makes the view run as the caller, so RLS on the underlying tables still applies.
-- Without it, a view runs as its owner and would leak every tenant to any signed-in user.
create or replace view public.tenant_month_overview with (security_invoker = true) as
select
  t.id,
  t.name,
  t.monthly_budget_usd                                        as budget_usd,
  count(r.id)                                                 as requests,
  coalesce(sum(r.cost_usd), 0)                                as spend_usd,
  coalesce(avg(r.cache_hit::int), 0)                          as cache_hit_rate,
  count(*) filter (where r.status = 'failed')                 as failures,
  percentile_disc(0.95) within group (order by r.latency_ms)  as p95_latency_ms
from public.tenants t
left join public.traces r
  on r.tenant_id = t.id and r.created_at >= date_trunc('month', now())
group by t.id;

grant select on public.tenant_month_overview to authenticated;
