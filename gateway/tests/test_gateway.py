from app.providers import MockProvider
from app.routing import choose_route

from .conftest import ask


# --- routing ---------------------------------------------------------------

def test_short_prompt_routes_cost_first():
    r = choose_route("hi", "auto", "cost")
    assert r.chain[0] == "gemini-flash" and "cost-first" in r.reason


def test_long_prompt_routes_quality():
    assert choose_route("x" * 3000, "auto", "cost").chain[0] == "claude-sonnet"


def test_tenant_policy_overrides_auto(client):
    assert ask(client, "key-q", "hello").json()["model"] == "claude-sonnet"


def test_allowed_models_are_enforced(client):
    body = ask(client, "key-locked", "hello", tier="quality").json()
    assert body["model"] == "gpt-mini"


# --- auth and isolation ----------------------------------------------------

def test_rejects_unknown_key(client):
    assert ask(client, "nope", "hello").status_code == 401


def test_traces_are_tenant_scoped(client):
    ask(client, "key-a", "tenant A secret question")
    ask(client, "key-b", "tenant B question")
    a = client.get("/v1/traces", headers={"X-API-Key": "key-a"}).json()
    b = client.get("/v1/traces", headers={"X-API-Key": "key-b"}).json()
    assert len(a) == 1 and len(b) == 1
    assert {t["tenant_id"] for t in a} == {"a"}
    assert {t["tenant_id"] for t in b} == {"b"}


def test_cache_never_crosses_tenants(client, providers):
    ask(client, "key-a", "What is our refund policy?")
    r = ask(client, "key-b", "What is our refund policy?").json()
    assert r["cache_hit"] is False


def test_admin_endpoint_requires_key(client):
    assert client.get("/admin/overview").status_code == 403
    assert client.get("/admin/overview", headers={"X-Admin-Key": "admin"}).status_code == 200


# --- PII never reaches the model or the log -------------------------------

def test_pii_redacted_before_provider(client, providers):
    r = ask(client, "key-a", "Email me at ryan@example.com").json()
    assert r["redactions"] == {"EMAIL": 1}
    assert "ryan@example.com" not in r["content"]  # mock echoes its input, so this proves redaction


# --- cache -----------------------------------------------------------------

def test_near_duplicate_prompt_hits_cache(client, providers):
    first = ask(client, "key-a", "What are your opening hours on Sunday?").json()
    second = ask(client, "key-a", "what are your opening hours on sunday").json()
    assert first["cache_hit"] is False and second["cache_hit"] is True
    assert second["cost_usd"] == 0
    assert providers["gemini-flash"].calls == 1


# --- fallback --------------------------------------------------------------

def test_falls_back_when_primary_fails(client, providers):
    providers["gemini-flash"].fail_times = 1
    r = ask(client, "key-a", "hello there").json()
    assert r["model"] == "gpt-mini"
    assert "fell back" in r["route_reason"]
    trace = client.get("/v1/traces", headers={"X-API-Key": "key-a"}).json()[0]
    assert trace["status"] == "retried" and trace["attempts"] == 2


def test_all_models_down_returns_502_and_logs_failure(store, providers):
    from fastapi.testclient import TestClient
    from app.main import create_app
    for p in providers.values():
        p.fail_times = 99
    c = TestClient(create_app(store, providers))
    assert ask(c, "key-a", "hello").status_code == 502
    assert store.traces("a")[0]["status"] == "failed"


# --- budgets ---------------------------------------------------------------

def test_budget_exhausted_returns_402(client, store):
    r = ask(client, "key-poor", "x" * 5000, max_tokens=4000)
    assert r.status_code == 402
    assert store.traces("poor")[0]["status"] == "rejected_budget"


def test_budget_warning_header(store, providers):
    from fastapi.testclient import TestClient
    from app.main import create_app
    store.add_tenant("w", "Warn Co", "key-w", 1.0)
    store.write_trace("w", status="ok", cost_usd=0.85, attempts=1)
    c = TestClient(create_app(store, providers))
    r = ask(c, "key-w", "hello")
    assert r.status_code == 200
    assert "85%" in r.headers["X-Budget-Warning"]


def test_cost_is_recorded(client):
    r = ask(client, "key-a", "hello world " * 50).json()
    assert r["cost_usd"] > 0
    assert client.get("/v1/usage", headers={"X-API-Key": "key-a"}).json()["spend_usd"] > 0
