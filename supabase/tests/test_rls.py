"""Row-level security tests, run against a real Postgres.

Each test signs in as a console user the way Supabase does (role `authenticated`
plus JWT claims in `request.jwt.claims`) and checks what that user can see or change.

Run:  TEST_DATABASE_URL=postgresql://postgres@localhost:5432/postgres pytest supabase/tests -q
The suite creates and drops its own database, so it never touches your data.
"""
from __future__ import annotations

import json
import os
import pathlib
import uuid
from contextlib import contextmanager

import pytest

psycopg = pytest.importorskip("psycopg")

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADMIN_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture(scope="module")
def db():
    name = "rls_test_" + uuid.uuid4().hex[:8]
    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"create database {name}")
    url = psycopg.conninfo.make_conninfo(ADMIN_URL, dbname=name)
    conn = psycopg.connect(url, autocommit=True)
    conn.execute((ROOT / "tests" / "supabase_shim.sql").read_text())
    migration = (ROOT / "migrations" / "0001_init.sql").read_text()
    conn.execute(migration)
    conn.execute(migration)  # migrations must be safe to re-run
    conn.execute("""
        insert into tenants (id, name, api_key_hash, monthly_budget_usd) values
          ('a', 'Tenant A', 'hash-a', 100), ('b', 'Tenant B', 'hash-b', 100);
        insert into traces (id, tenant_id, status, cost_usd, latency_ms) values
          ('run_a1', 'a', 'ok', 0.01, 900), ('run_a2', 'a', 'failed', 0, 30000),
          ('run_b1', 'b', 'ok', 0.02, 1200);
    """)
    yield conn
    conn.close()
    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"drop database {name} with (force)")


@contextmanager
def as_user(db, claims: dict | None, role: str = "authenticated"):
    """Act as a console user inside a transaction that is always rolled back."""
    with db.transaction(force_rollback=True):
        db.execute(f"set local role {role}")
        db.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims or {}),))
        yield db


A = {"sub": "user-a", "app_metadata": {"tenant_id": "a"}}
B = {"sub": "user-b", "app_metadata": {"tenant_id": "b"}}
ADMIN = {"sub": "ryan", "app_metadata": {"role": "agency_admin"}}


def ids(cur):
    return sorted(r[0] for r in cur.fetchall())


def test_user_sees_only_own_tenant_traces(db):
    with as_user(db, A) as c:
        assert ids(c.execute("select id from traces")) == ["run_a1", "run_a2"]
    with as_user(db, B) as c:
        assert ids(c.execute("select id from traces")) == ["run_b1"]


def test_user_cannot_fetch_other_tenant_row_by_id(db):
    with as_user(db, A) as c:
        assert c.execute("select * from traces where id = 'run_b1'").fetchall() == []
        assert c.execute("select id, name from tenants where id = 'b'").fetchall() == []


def test_user_cannot_write(db):
    for sql in (
        "insert into traces (id, tenant_id, status) values ('x', 'a', 'ok')",
        "update traces set cost_usd = 0 where id = 'run_a1'",
        "delete from traces where id = 'run_a1'",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_user(db, A) as c:
                c.execute(sql)


def test_api_key_hash_is_never_readable(db):
    with as_user(db, A) as c:
        assert c.execute("select id, name from tenants").fetchall() == [("a", "Tenant A")]
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_user(db, A) as c:
            c.execute("select api_key_hash from tenants")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_user(db, ADMIN) as c:
            c.execute("select * from tenants")


def test_agency_admin_sees_all_tenants(db):
    with as_user(db, ADMIN) as c:
        assert ids(c.execute("select id from traces")) == ["run_a1", "run_a2", "run_b1"]


def test_user_without_tenant_claim_sees_nothing(db):
    with as_user(db, {"sub": "stranger"}) as c:
        assert c.execute("select * from traces").fetchall() == []


def test_forged_top_level_claim_is_ignored(db):
    # tenant_id outside app_metadata (where a user could put it) grants nothing
    with as_user(db, {"sub": "x", "tenant_id": "a", "user_metadata": {"tenant_id": "a"}}) as c:
        assert c.execute("select * from traces").fetchall() == []


def test_anon_has_no_access(db):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_user(db, None, role="anon") as c:
            c.execute("select * from traces")


def test_overview_view_respects_rls(db):
    with as_user(db, A) as c:
        rows = c.execute("select id, requests, failures from tenant_month_overview").fetchall()
        assert rows == [("a", 2, 1)]
    with as_user(db, ADMIN) as c:
        assert len(c.execute("select id from tenant_month_overview").fetchall()) == 2


def test_view_is_security_invoker(db):
    # Guard against someone recreating the view without it, which would leak every tenant.
    opts = db.execute("select reloptions from pg_class where relname = 'tenant_month_overview'").fetchone()[0]
    assert "security_invoker=true" in opts
