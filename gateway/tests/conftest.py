import os

os.environ.setdefault("GATEWAY_DB", ":memory:")  # importing app.main must not create a file

import pytest
from fastapi.testclient import TestClient

from app.cache import SemanticCache
from app.main import create_app
from app.providers import MockProvider
from app.store import Store


@pytest.fixture
def providers():
    return {m: MockProvider(m) for m in ("claude-sonnet", "gemini-flash", "gpt-mini")}


@pytest.fixture
def store():
    s = Store(":memory:")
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
