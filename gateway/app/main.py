"""Haelen LLM Gateway.

One endpoint in front of every model. Each request goes through the same pipeline:

    authenticate tenant -> redact PII -> route -> budget check -> cache lookup
    -> call model, falling back down the chain -> cache store -> write trace

Run:  uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

import os
import time
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .cache import SemanticCache
from .pii import redact
from .providers import Provider, ProviderError, cost_usd, default_providers, estimate_tokens
from .routing import choose_route
from .store import Store, Tenant

BUDGET_WARN_AT = 0.8


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=100_000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    tier: Literal["auto", "fast", "quality"] = "auto"
    max_tokens: int = Field(default=512, ge=1, le=8192)


class ChatResponse(BaseModel):
    trace_id: str
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    cache_hit: bool
    route_reason: str
    redactions: dict[str, int]


def create_app(store: Store, providers: dict[str, Provider], cache: SemanticCache | None = None,
               admin_key: str | None = None) -> FastAPI:
    cache = cache or SemanticCache()
    app = FastAPI(title="Haelen LLM Gateway", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    def tenant(x_api_key: str = Header(...)) -> Tenant:
        t = store.tenant_by_key(x_api_key)
        if not t:
            raise HTTPException(401, "invalid API key")
        return t

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "models": sorted(providers)}

    @app.post("/v1/chat", response_model=ChatResponse)
    def chat(req: ChatRequest, response: Response, t: Tenant = Depends(tenant)) -> ChatResponse:
        started = time.perf_counter()

        # 1. Redact before anything is cached, logged or sent upstream.
        counts: dict[str, int] = {}
        clean: list[dict] = []
        for m in req.messages:
            text, c = redact(m.content)
            for k, v in c.items():
                counts[k] = counts.get(k, 0) + v
            clean.append({"role": m.role, "content": text})
        prompt = "\n".join(m["content"] for m in clean)

        # 2. Route.
        try:
            route = choose_route(prompt, req.tier, t.policy, t.allowed_models)
        except ValueError as e:
            raise HTTPException(403, str(e))
        chain = [m for m in route.chain if m in providers]

        # 3. Budget: refuse before spending, using a worst-case estimate on the primary model.
        spent = store.month_spend(t.id)
        projected = cost_usd(chain[0], estimate_tokens(prompt), req.max_tokens)
        if spent + projected > t.monthly_budget_usd:
            store.write_trace(t.id, status="rejected_budget", attempts=0, route_reason=route.reason,
                              redactions=counts, error=f"spent {spent:.4f} of {t.monthly_budget_usd}")
            raise HTTPException(402, "monthly budget exhausted for this tenant")
        if spent / t.monthly_budget_usd >= BUDGET_WARN_AT:
            response.headers["X-Budget-Warning"] = f"{spent / t.monthly_budget_usd:.0%} of monthly budget used"

        # 4. Cache (scoped to this tenant and this primary model).
        if hit := cache.get(t.id, prompt, chain[0]):
            ms = int((time.perf_counter() - started) * 1000)
            tid = store.write_trace(t.id, model=hit["model"], status="ok", attempts=0, route_reason=route.reason,
                                    latency_ms=ms, cache_hit=True, redactions=counts)
            return ChatResponse(trace_id=tid, model=hit["model"], content=hit["content"], prompt_tokens=0,
                                completion_tokens=0, cost_usd=0.0, cache_hit=True, route_reason=route.reason,
                                redactions=counts)

        # 5. Call down the chain until one model answers.
        errors: list[str] = []
        for attempt, model in enumerate(chain, start=1):
            try:
                out = providers[model].complete(clean, req.max_tokens)
            except ProviderError as e:
                errors.append(str(e))
                continue
            cost = cost_usd(model, out.prompt_tokens, out.completion_tokens)
            ms = int((time.perf_counter() - started) * 1000)
            status = "ok" if attempt == 1 else "retried"
            reason = route.reason if attempt == 1 else f"{route.reason}; fell back after: {errors[-1]}"
            tid = store.write_trace(t.id, model=model, status=status, attempts=attempt, route_reason=reason,
                                    prompt_tokens=out.prompt_tokens, completion_tokens=out.completion_tokens,
                                    cost_usd=cost, latency_ms=ms, redactions=counts)
            cache.put(t.id, prompt, chain[0], {"model": model, "content": out.content})
            return ChatResponse(trace_id=tid, model=model, content=out.content, prompt_tokens=out.prompt_tokens,
                                completion_tokens=out.completion_tokens, cost_usd=cost, cache_hit=False,
                                route_reason=reason, redactions=counts)

        ms = int((time.perf_counter() - started) * 1000)
        store.write_trace(t.id, status="failed", attempts=len(chain), route_reason=route.reason,
                          latency_ms=ms, redactions=counts, error=" | ".join(errors))
        raise HTTPException(502, "all models in the route failed")

    @app.get("/v1/traces")
    def traces(limit: int = 50, t: Tenant = Depends(tenant)) -> list[dict]:
        return store.traces(t.id, min(limit, 500))

    @app.get("/v1/usage")
    def usage(t: Tenant = Depends(tenant)) -> dict:
        spent = store.month_spend(t.id)
        return {"tenant": t.name, "spend_usd": round(spent, 4), "budget_usd": t.monthly_budget_usd,
                "used": round(spent / t.monthly_budget_usd, 4)}

    @app.get("/admin/overview")
    def admin_overview(x_admin_key: str = Header("")) -> list[dict]:
        if not admin_key or x_admin_key != admin_key:
            raise HTTPException(403, "admin key required")
        return store.admin_overview()

    return app


def _seed(store: Store) -> None:
    """Demo tenants for local runs only. Real keys come from your tenant onboarding flow."""
    store.add_tenant("t1", "Northwind Manufacturing", "demo-northwind", 1500, policy="quality")
    store.add_tenant("t2", "Kopi Collective", "demo-kopi", 600)
    store.add_tenant("t3", "Saigon Freight Co.", "demo-saigon", 5, allowed=["gemini-flash", "gpt-mini"])


def make_store():
    """Postgres/Supabase when DATABASE_URL is set, otherwise a local SQLite file."""
    if url := os.getenv("DATABASE_URL"):
        from .pg_store import PostgresStore
        return PostgresStore(url)
    return Store(os.getenv("GATEWAY_DB", "gateway.db"))


_store = make_store()
if os.getenv("SEED_DEMO_TENANTS", "1") == "1":
    _seed(_store)
app = create_app(_store, default_providers(), admin_key=os.getenv("ADMIN_KEY"))
