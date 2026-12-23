"""Model providers behind one interface.

Every provider returns the same Completion shape, so routing, fallbacks, cost and
tracing never care which vendor answered. MockProvider runs with no API keys, which
is what the tests and the local demo use.
"""
from __future__ import annotations

import hashlib
import os
import random
import time
from dataclasses import dataclass
from typing import Protocol

import httpx


class ProviderError(Exception):
    """Raised for retryable upstream failures (timeouts, 429s, 5xx)."""


@dataclass
class Completion:
    content: str
    prompt_tokens: int
    completion_tokens: int


# USD per 1M tokens (input, output). Illustrative list prices; keep in config, not code, in production.
PRICES: dict[str, tuple[float, float]] = {
    "claude-sonnet": (3.00, 15.00),
    "gemini-flash": (0.30, 2.50),
    "gpt-mini": (0.40, 1.60),
}


def cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    pin, pout = PRICES.get(model, (0.0, 0.0))
    return round((prompt_tokens * pin + completion_tokens * pout) / 1_000_000, 6)


def estimate_tokens(text: str) -> int:
    # ~4 characters per token is close enough for budgeting before the call.
    return max(1, len(text) // 4)


class Provider(Protocol):
    model: str

    def complete(self, messages: list[dict], max_tokens: int) -> Completion: ...


# Simulated latency (seconds) per model for demos: (min, max). Only used when MOCK_REALISM=1.
MOCK_LATENCY = {"claude-sonnet": (1.2, 3.0), "gemini-flash": (0.4, 1.2), "gpt-mini": (0.5, 1.4)}


class MockProvider:
    """Fake model. `fail_times` lets tests simulate an outage. For demos, `latency` adds a
    random delay and `failure_rate` makes a share of calls fail, so traces look like real
    traffic. Both default off, so tests stay fast and deterministic."""

    def __init__(self, model: str, fail_times: int = 0, latency: tuple[float, float] | None = None,
                 failure_rate: float = 0.0):
        self.model = model
        self.fail_times = fail_times
        self.latency = latency
        self.failure_rate = failure_rate
        self.calls = 0

    def complete(self, messages: list[dict], max_tokens: int) -> Completion:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ProviderError(f"{self.model}: simulated 503")
        if self.latency:
            time.sleep(random.uniform(*self.latency))
        if self.failure_rate and random.random() < self.failure_rate:
            raise ProviderError(f"{self.model}: simulated 503")
        prompt = "\n".join(m["content"] for m in messages)
        digest = hashlib.sha1(prompt.encode()).hexdigest()[:8]
        content = f"[{self.model} mock reply {digest}] " + prompt[-120:]
        return Completion(content, estimate_tokens(prompt), min(max_tokens, estimate_tokens(content)))


class AnthropicProvider:
    model = "claude-sonnet"

    def __init__(self, api_key: str, api_model: str = "claude-sonnet-4-5", timeout: float = 30):
        self.api_key, self.api_model, self.timeout = api_key, api_model, timeout

    def complete(self, messages: list[dict], max_tokens: int) -> Completion:
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        chat = [m for m in messages if m["role"] != "system"]
        try:
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
                json={"model": self.api_model, "max_tokens": max_tokens, "system": system or None, "messages": chat},
                timeout=self.timeout,
            )
        except httpx.HTTPError as e:
            raise ProviderError(str(e)) from e
        if r.status_code == 429 or r.status_code >= 500:
            raise ProviderError(f"anthropic {r.status_code}")
        r.raise_for_status()
        body = r.json()
        text = "".join(b.get("text", "") for b in body["content"])
        return Completion(text, body["usage"]["input_tokens"], body["usage"]["output_tokens"])


class GeminiProvider:
    model = "gemini-flash"

    def __init__(self, api_key: str, api_model: str = "gemini-2.5-flash", timeout: float = 30):
        self.api_key, self.api_model, self.timeout = api_key, api_model, timeout

    def complete(self, messages: list[dict], max_tokens: int) -> Completion:
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages if m["role"] != "system"]
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        payload: dict = {"contents": contents, "generationConfig": {"maxOutputTokens": max_tokens}}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.api_model}:generateContent"
        try:
            r = httpx.post(url, params={"key": self.api_key}, json=payload, timeout=self.timeout)
        except httpx.HTTPError as e:
            raise ProviderError(str(e)) from e
        if r.status_code == 429 or r.status_code >= 500:
            raise ProviderError(f"gemini {r.status_code}")
        r.raise_for_status()
        body = r.json()
        text = "".join(p.get("text", "") for p in body["candidates"][0]["content"]["parts"])
        usage = body.get("usageMetadata", {})
        return Completion(text, usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0))


def default_providers() -> dict[str, Provider]:
    """Real providers where a key is set, mocks everywhere else."""
    realism = os.getenv("MOCK_REALISM") == "1"
    providers: dict[str, Provider] = {
        m: MockProvider(m, latency=MOCK_LATENCY[m] if realism else None,
                        failure_rate=float(os.getenv("MOCK_FAILURE_RATE", "0.04")) if realism else 0.0)
        for m in PRICES
    }
    if key := os.getenv("ANTHROPIC_API_KEY"):
        providers["claude-sonnet"] = AnthropicProvider(key)
    if key := os.getenv("GEMINI_API_KEY"):
        providers["gemini-flash"] = GeminiProvider(key)
    return providers
