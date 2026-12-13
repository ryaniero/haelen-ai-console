"""Per-tenant response cache with near-duplicate matching.

Two prompts that differ only in casing, punctuation or a word or two return the
cached answer. Matching uses token-set Jaccard similarity, which needs no embedding
model; ADR-002 explains why that is the Phase 2 choice and when to swap in embeddings.

Isolation rule: entries are keyed by tenant. One client can never receive another
client's cached answer, even for an identical prompt.
"""
from __future__ import annotations

import re
import time
from collections import OrderedDict, defaultdict
from dataclasses import dataclass

_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_WORD.findall(text.lower()))


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


@dataclass
class Entry:
    tokens: frozenset[str]
    tier: str
    value: dict
    expires: float


class SemanticCache:
    def __init__(self, threshold: float = 0.9, ttl_s: int = 3600, max_per_tenant: int = 500):
        self.threshold, self.ttl_s, self.max = threshold, ttl_s, max_per_tenant
        self._store: dict[str, OrderedDict[int, Entry]] = defaultdict(OrderedDict)
        self._seq = 0

    def get(self, tenant_id: str, prompt: str, tier: str) -> dict | None:
        now, toks = time.time(), _tokens(prompt)
        best, best_score = None, 0.0
        bucket = self._store[tenant_id]
        for key, e in list(bucket.items()):
            if e.expires < now:
                del bucket[key]
                continue
            if e.tier != tier:
                continue
            score = jaccard(toks, e.tokens)
            if score > best_score:
                best, best_score = e, score
        if best and best_score >= self.threshold:
            return best.value
        return None

    def put(self, tenant_id: str, prompt: str, tier: str, value: dict) -> None:
        bucket = self._store[tenant_id]
        self._seq += 1
        bucket[self._seq] = Entry(_tokens(prompt), tier, value, time.time() + self.ttl_s)
        while len(bucket) > self.max:
            bucket.popitem(last=False)
