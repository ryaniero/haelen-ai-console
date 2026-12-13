"""PII redaction applied before any text leaves the gateway or enters the cache.

Regex-based on purpose: deterministic, fast, and testable. It catches structured
identifiers (emails, phone numbers, Singapore NRIC/FIN, card numbers). It does NOT
catch names or free-text addresses; that needs an NER model (see README, Known limitations).
"""
from __future__ import annotations

import re
from collections import Counter

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# Singapore NRIC / FIN: S/T/F/G/M + 7 digits + checksum letter
NRIC = re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.IGNORECASE)
# Card-like runs of 13-19 digits, optionally split by spaces or dashes (validated with Luhn)
CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
# Phone numbers: optional +country code, 8-12 digits with common separators
PHONE = re.compile(r"(?<!\w)\+?\d{1,3}?[ -]?(?:\(?\d{2,4}\)?[ -]?){1,3}\d{3,4}(?!\w)")


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def redact(text: str) -> tuple[str, dict[str, int]]:
    """Return (redacted_text, counts_by_type)."""
    counts: Counter[str] = Counter()

    def sub(pattern: re.Pattern[str], label: str, s: str, check=None) -> str:
        def repl(m: re.Match[str]) -> str:
            if check and not check(m.group(0)):
                return m.group(0)
            counts[label] += 1
            return f"[{label}]"
        return pattern.sub(repl, s)

    out = sub(EMAIL, "EMAIL", text)
    out = sub(NRIC, "NRIC", out)
    out = sub(CARD, "CARD", out, check=lambda s: _luhn_ok(re.sub(r"\D", "", s)))
    out = sub(PHONE, "PHONE", out, check=lambda s: 8 <= len(re.sub(r"\D", "", s)) <= 15)
    return out, dict(counts)
