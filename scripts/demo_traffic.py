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

TENANTS = {
    "demo-northwind": [  # manufacturer: long, quote-style prompts (tenant policy: quality)
        "Customer asks for a quote on 1,200 galvanised M16 flange bolts, delivery to Jurong in 3 weeks. Draft a reply.",
        "Extract part numbers, quantities and required dates from this enquiry: 'Need 400x HX-2210 brackets by 20 Jan, 150x HX-2290 by 3 Feb'",
        "Summarise this enquiry and flag anything missing for a quote: custom bracket, drawing attached, material not stated. Contact procurement@northwind.example",
        "Is 316 stainless suitable for a coastal installation? Answer for a non-technical buyer.",
    ],
    "demo-kopi": [  # F&B: short WhatsApp-style questions (cost-first routing)
        "What time do you open on Sunday?",
        "Can you deliver 20 iced lattes to Raffles Place at 3pm? My number is +65 9123 4567",
        "Do you have oat milk?",
        "Is the matcha latte sweetened?",
        "I want to cancel order 88213",
    ],
    "demo-saigon": [  # freight: restricted to cheaper models only
        "Extract the invoice number, total and due date: INV-55021, total USD 4,320.00, due 15 Jan 2027",
        "Translate to Vietnamese: Your container has cleared customs and will be delivered tomorrow.",
        "What documents are needed to ship lithium batteries by sea?",
    ],
}


def main(n: int = 40) -> None:
    ok = cached = failed = 0
    with httpx.Client(base_url=GATEWAY, timeout=30) as c:
        try:
            c.get("/healthz").raise_for_status()
        except httpx.HTTPError:
            sys.exit("Gateway is not running on http://localhost:8000. Start it with start-dev.bat first.")
        for i in range(n):
            key = random.choice(list(TENANTS))
            prompt = random.choice(TENANTS[key])
            if random.random() < 0.3:  # same question asked differently: should hit the cache
                prompt = prompt.lower().rstrip("?.")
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
