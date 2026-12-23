r"""Send realistic demo traffic through a running gateway so the console has data to show.

Usage (gateway must be running on :8000):
    gateway\.venv\Scripts\python scripts\demo_traffic.py
All requests use the demo tenants' keys and synthetic content.
"""
from __future__ import annotations

import random
import sys
import time

import httpx

GATEWAY = "http://localhost:8000"

R = random.Random()
PARTS = ["HX-2210", "HX-2290", "FB-M16", "FB-M20", "SS-316-PL", "GV-0412", "BR-118", "CL-77"]
AREAS = ["Jurong", "Tuas", "Woodlands", "Changi", "Raffles Place", "Paya Lebar", "Bukit Batok"]
DRINKS = ["iced latte", "matcha latte", "flat white", "cold brew", "hojicha latte", "mocha"]


def _phone() -> str:
    return f"+65 {R.choice('89')}{R.randint(100, 999)} {R.randint(1000, 9999)}"


TENANTS = {  # each entry is a function so every request is different, like real traffic
    "demo-northwind": [  # manufacturer: longer quote-style prompts (tenant policy: quality)
        lambda: f"Customer asks for a quote on {R.randint(100, 5000)} x {R.choice(PARTS)}, delivery to {R.choice(AREAS)} in {R.randint(1, 8)} weeks. Draft a reply.",
        lambda: f"Extract part numbers, quantities and dates: 'Need {R.randint(50, 900)}x {R.choice(PARTS)} by {R.randint(1, 28)} Jan, {R.randint(50, 900)}x {R.choice(PARTS)} by {R.randint(1, 28)} Feb'",
        lambda: f"Summarise this enquiry and flag what is missing for a quote: custom bracket, drawing attached, material not stated. Contact buyer{R.randint(1, 99)}@northwind.example",
        lambda: f"Is {R.choice(['304', '316', 'duplex'])} stainless suitable for a {R.choice(['coastal', 'chemical plant', 'food-grade'])} installation? Answer for a non-technical buyer.",
    ],
    "demo-kopi": [  # F&B: short WhatsApp-style questions (cost-first routing)
        lambda: f"What time do you open on {R.choice(['Saturday', 'Sunday', 'public holidays'])}?",
        lambda: f"Can you deliver {R.randint(5, 60)} {R.choice(DRINKS)}s to {R.choice(AREAS)} at {R.randint(1, 5)}pm? My number is {_phone()}",
        lambda: f"Do you have {R.choice(['oat', 'almond', 'soy', 'lactose-free'])} milk?",
        lambda: f"Is the {R.choice(DRINKS)} sweetened?",
        lambda: f"I want to cancel order {R.randint(80000, 89999)}",
    ],
    "demo-saigon": [  # freight: restricted to cheaper models only
        lambda: f"Extract the invoice number, total and due date: INV-{R.randint(50000, 59999)}, total USD {R.randint(800, 9000):,}.00, due {R.randint(1, 28)} Jan 2027",
        lambda: f"Translate to Vietnamese: Your container {R.choice('ABCDEFG')}{R.randint(1000000, 9999999)} has cleared customs and will be delivered {R.choice(['tomorrow', 'on Friday', 'next week'])}.",
        lambda: f"What documents are needed to ship {R.choice(['lithium batteries', 'perfume', 'frozen seafood', 'machinery parts'])} by {R.choice(['sea', 'air'])}?",
    ],
}


def main(n: int = 40) -> None:
    ok = cached = failed = 0
    recent: list[tuple[str, str]] = []
    with httpx.Client(base_url=GATEWAY, timeout=30) as c:
        try:
            c.get("/healthz").raise_for_status()
        except httpx.HTTPError:
            sys.exit("Gateway is not running on http://localhost:8000. Start it with start-dev.bat first.")
        for i in range(n):
            key = random.choice(list(TENANTS))
            if recent and random.random() < 0.25:  # a customer asking again: should hit the cache
                key, prompt = random.choice(recent)
                prompt = prompt.lower().rstrip("?.")
            else:
                prompt = random.choice(TENANTS[key])()
                recent.append((key, prompt))
            tier = random.choice(["auto", "auto", "auto", "fast", "quality"])
            r = c.post("/v1/chat", headers={"X-API-Key": key},
                       json={"messages": [{"role": "user", "content": prompt}], "tier": tier})
            if r.status_code == 200:
                body = r.json()
                ok += 1
                cached += body["cache_hit"]
                print(f"{i + 1:>3}  {key:<15} {body['model']:<14} cache={str(body['cache_hit']):<5} "
                      f"redacted={body['redactions'] or '-'}")
            else:
                failed += 1
                print(f"{i + 1:>3}  {key:<15} HTTP {r.status_code}: {r.text[:80]}")
            time.sleep(0.1)
    print(f"\nDone: {ok} ok ({cached} from cache), {failed} failed. Refresh the console.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
