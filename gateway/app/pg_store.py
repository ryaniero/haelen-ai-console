"""Postgres / Supabase store. Same interface as store.Store.

The gateway connects with the database owner (or service role) connection string, so it
bypasses RLS to write traces for every tenant. It still filters every read by tenant_id;
RLS is the second wall, protecting the console, where users connect with their own JWT.
Apply supabase/migrations/*.sql before starting the gateway.
"""
from __future__ import annotations

import threading
import uuid
from decimal import Decimal

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .store import Tenant, hash_key


def _clean(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            v = float(v)
        elif hasattr(v, "isoformat"):
            v = v.isoformat()
        out[k] = v
    if "cache_hit" in out and isinstance(out["cache_hit"], bool):
        out["cache_hit"] = int(out["cache_hit"])
    return out


class PostgresStore:
    def __init__(self, url: str):
        self._db = psycopg.connect(url, autocommit=True, row_factory=dict_row)
        self._lock = threading.Lock()  # one connection; swap for psycopg_pool under real load

    def _q(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            cur = self._db.execute(sql, params)
            return [_clean(r) for r in cur.fetchall()] if cur.description else []

    def add_tenant(self, id: str, name: str, api_key: str, budget: float, policy: str = "cost",
                   allowed: list[str] | None = None) -> None:
        self._q(
            """insert into tenants (id, name, api_key_hash, monthly_budget_usd, policy, allowed_models)
               values (%s,%s,%s,%s,%s,%s)
               on conflict (id) do update set name=excluded.name, api_key_hash=excluded.api_key_hash,
                 monthly_budget_usd=excluded.monthly_budget_usd, policy=excluded.policy,
                 allowed_models=excluded.allowed_models""",
            (id, name, hash_key(api_key), budget, policy, allowed),
        )

    def tenant_by_key(self, api_key: str) -> Tenant | None:
        rows = self._q("select * from tenants where api_key_hash=%s", (hash_key(api_key),))
        if not rows:
            return None
        r = rows[0]
        return Tenant(r["id"], r["name"], float(r["monthly_budget_usd"]), r["policy"], r["allowed_models"])

    def write_trace(self, tenant_id: str, **f) -> str:
        tid = "run_" + uuid.uuid4().hex[:8]
        self._q(
            """insert into traces (id, tenant_id, created_at, model, status, attempts, route_reason,
                 prompt_tokens, completion_tokens, cost_usd, latency_ms, cache_hit, redactions, error)
               values (%s,%s,coalesce(%s::timestamptz, now()),%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (tid, tenant_id, f.get("created_at"), f.get("model"), f["status"], f.get("attempts", 0),
             f.get("route_reason"), f.get("prompt_tokens", 0), f.get("completion_tokens", 0),
             f.get("cost_usd", 0.0), f.get("latency_ms"), bool(f.get("cache_hit", False)),
             Jsonb(f.get("redactions") or {}), f.get("error")),
        )
        return tid

    def traces(self, tenant_id: str, limit: int = 50) -> list[dict]:
        return self._q(
            "select * from traces where tenant_id=%s order by created_at desc limit %s", (tenant_id, limit)
        )

    def month_spend(self, tenant_id: str) -> float:
        rows = self._q(
            """select coalesce(sum(cost_usd),0) as s from traces
               where tenant_id=%s and created_at >= date_trunc('month', now())""",
            (tenant_id,),
        )
        return float(rows[0]["s"])

    def admin_overview(self) -> list[dict]:
        return self._q(
            """select id, name, budget_usd, requests, spend_usd, cache_hit_rate, failures
               from tenant_month_overview order by spend_usd desc"""
        )
