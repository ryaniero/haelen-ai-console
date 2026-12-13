"""Routing policy: which model answers, and in what order we fall back.

The rules are deliberately simple and explainable, because a client should be able to
ask "why did this request go to Sonnet?" and get a one-line answer from the trace.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Tier = Literal["auto", "fast", "quality"]

FAST_CHAIN = ["gemini-flash", "gpt-mini", "claude-sonnet"]
QUALITY_CHAIN = ["claude-sonnet", "gemini-flash", "gpt-mini"]

LONG_PROMPT_CHARS = 2_000


@dataclass
class Route:
    chain: list[str]
    reason: str


def choose_route(prompt: str, tier: Tier, tenant_policy: str, allowed: list[str] | None = None) -> Route:
    if tier == "quality":
        chain, reason = QUALITY_CHAIN, "caller asked for quality"
    elif tier == "fast":
        chain, reason = FAST_CHAIN, "caller asked for fast"
    elif tenant_policy == "quality":
        chain, reason = QUALITY_CHAIN, "tenant policy is quality-first"
    elif len(prompt) > LONG_PROMPT_CHARS:
        chain, reason = QUALITY_CHAIN, f"auto: prompt over {LONG_PROMPT_CHARS} chars"
    else:
        chain, reason = FAST_CHAIN, "auto: short prompt, cost-first"

    if allowed:
        chain = [m for m in chain if m in allowed]
    if not chain:
        raise ValueError("no allowed model for this tenant")
    return Route(list(chain), reason)
