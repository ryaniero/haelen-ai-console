"""Persistence for tenants and traces.

SQLite for Phase 2 so the gateway runs with zero setup. Phase 3 moves these tables to
Supabase Postgres with row-level security (ADR-001); the function signatures stay.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS tenants (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  api_key_hash TEXT UNIQUE NOT NULL,
  monthly_budget_usd REAL NOT NULL,
  policy TEXT NOT NULL DEFAULT 'cost',
  allowed_models TEXT
);
CREATE TABLE IF NOT EXISTS traces (
  id TEXT PRIMARY KEY,
  tenant_id TEXT NOT NULL REFERENCES tenants(id),
  created_at TEXT NOT NULL,
  model TEXT,
  status TEXT NOT NULL,
  attempts INTEGER NOT NULL,
  route_reason TEXT,
  prompt_tokens INTEGER DEFAULT 0,
  completion_tokens INTEGER DEFAULT 0,
  cost_usd REAL DEFAULT 0,
  latency_ms INTEGER,
  cache_hit INTEGER DEFAULT 0,
  redactions TEXT,
  error TEXT
);
CREATE INDEX IF NOT EXISTS traces_tenant_time ON traces(tenant_id, created_at);
"""


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


@dataclass
class Tenant:
    id: str
    name: str
    monthly_budget_usd: float
    policy: str
    allowed_models: list[str] | None


class Store:
    def __init__(self, path: str = ":memory:"):
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(SCHEMA)

    # tenants
    def add_tenant(self, id: str, name: str, api_key: str, budget: float, policy: str = "cost",
                   allowed: list[str] | None = None) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO tenants VALUES (?,?,?,?,?,?)",
                (id, name, hash_key(api_key), budget, policy, json.dumps(allowed) if allowed else None),
            )

    def tenant_by_key(self, api_key: str) -> Tenant | None:
        row = self._db.execute("SELECT * FROM tenants WHERE api_key_hash=?", (hash_key(api_key),)).fetchone()
        if not row:
            return None
        allowed = json.loads(row["allowed_models"]) if row["allowed_models"] else None
        return Tenant(row["id"], row["name"], row["monthly_budget_usd"], row["policy"], allowed)

    # traces
    def write_trace(self, tenant_id: str, **f) -> str:
        tid = "run_" + uuid.uuid4().hex[:8]
        now = f.pop("created_at", None) or datetime.now(timezone.utc).isoformat()
        with self._lock, self._db:
            self._db.execute(
                """INSERT INTO traces (id, tenant_id, created_at, model, status, attempts, route_reason,
                   prompt_tokens, completion_tokens, cost_usd, latency_ms, cache_hit, redactions, error)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (tid, tenant_id, now, f.get("model"), f["status"], f.get("attempts", 0), f.get("route_reason"),
                 f.get("prompt_tokens", 0), f.get("completion_tokens", 0), f.get("cost_usd", 0.0),
                 f.get("latency_ms"), int(f.get("cache_hit", False)), json.dumps(f.get("redactions") or {}),
                 f.get("error")),
            )
        return tid

    def traces(self, tenant_id: str, limit: int = 50) -> list[dict]:
        # Every read is scoped by tenant_id. There is no unscoped trace query outside admin_overview.
        rows = self._db.execute(
            "SELECT * FROM traces WHERE tenant_id=? ORDER BY created_at DESC LIMIT ?", (tenant_id, limit)
        ).fetchall()
        return [dict(r) | {"redactions": json.loads(r["redactions"] or "{}")} for r in rows]

    def month_spend(self, tenant_id: str) -> float:
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        row = self._db.execute(
            "SELECT COALESCE(SUM(cost_usd),0) s FROM traces WHERE tenant_id=? AND substr(created_at,1,7)=?",
            (tenant_id, month),
        ).fetchone()
        return float(row["s"])

    def admin_overview(self) -> list[dict]:
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        rows = self._db.execute(
            """SELECT t.id, t.name, t.monthly_budget_usd AS budget_usd,
                 COUNT(r.id) AS requests,
                 COALESCE(SUM(r.cost_usd),0) AS spend_usd,
                 COALESCE(AVG(r.cache_hit),0) AS cache_hit_rate,
                 COALESCE(SUM(r.status='failed'),0) AS failures
               FROM tenants t LEFT JOIN traces r
                 ON r.tenant_id=t.id AND substr(r.created_at,1,7)=?
               GROUP BY t.id ORDER BY spend_usd DESC""",
            (month,),
        ).fetchall()
        return [dict(r) for r in rows]
