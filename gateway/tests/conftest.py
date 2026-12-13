import os

os.environ.setdefault("GATEWAY_DB", ":memory:")  # importing app.main must not create a file

import pathlib
import uuid

import pytest
from fastapi.testclient import TestClient

from app.cache import SemanticCache
from app.main import create_app
from app.providers import MockProvider
from app.store import Store


@pytest.fixture
def providers():
    return {m: MockProvider(m) for m in ("claude-sonnet", "gemini-flash", "gpt-mini")}


ROOT = pathlib.Path(__file__).resolve().parents[2]
PG_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def pg_url():
    """A throwaway database with the Supabase migration applied."""
    import psycopg
    name = "gw_test_" + uuid.uuid4().hex[:8]
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"create database {name}")
    url = psycopg.conninfo.make_conninfo(PG_URL, dbname=name)
    with psycopg.connect(url, autocommit=True) as c:
        c.execute((ROOT / "supabase/tests/supabase_shim.sql").read_text())
        c.execute((ROOT / "supabase/migrations/0001_init.sql").read_text())
    yield url
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"drop database {name} with (force)")


@pytest.fixture(params=["sqlite", pytest.param("postgres", marks=pytest.mark.skipif(not PG_URL, reason="TEST_DATABASE_URL not set"))])
def store(request):
    if request.param == "sqlite":
        s = Store(":memory:")
    else:
        import psycopg
        from app.pg_store import PostgresStore
        url = request.getfixturevalue("pg_url")
        with psycopg.connect(url, autocommit=True) as c:
            c.execute("truncate traces, tenants cascade")
        s = PostgresStore(url)
    s.add_tenant("a", "Tenant A", "key-a", 100)
    s.add_tenant("b", "Tenant B", "key-b", 100)
    s.add_tenant("q", "Quality Co", "key-q", 100, policy="quality")
    s.add_tenant("poor", "Tiny Budget", "key-poor", 0.0001)
    s.add_tenant("locked", "Locked Models", "key-locked", 100, allowed=["gpt-mini"])
    return s


@pytest.fixture
def client(store, providers):
    return TestClient(create_app(store, providers, SemanticCache(), admin_key="admin"))


def ask(client, key, text, **kw):
    return client.post("/v1/chat", headers={"X-API-Key": key},
                       json={"messages": [{"role": "user", "content": text}], **kw})
