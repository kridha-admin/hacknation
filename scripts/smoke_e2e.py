"""End-to-end smoke test: extract -> risk -> opportunities for both countries."""

from __future__ import annotations

import json
import sys
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"
# Mirror frontend/lib/mocks.ts SAMPLE_INPUT_AMARA — keep these in sync so smoke
# results match what the demo's "Fill with Amara's example" button produces.
SAMPLE = (
    "fix phones 5 yrs - screens batteries charging ports, also reflash software when boot stuck\n"
    "speak twi english some french for cross-border customers\n"
    "help aunt small shop with whatsapp orders and mobile money payments\n"
    "learn python from youtube, write basic scripts on shared phone\n"
    "finished secondary school 2022, have WASSCE certificate"
)


def run(country: str) -> int:
    print(f"\n========================================")
    print(f"  COUNTRY = {country}")
    print(f"========================================")

    with httpx.Client(timeout=120.0) as c:
        # 1. extract
        r = c.post(f"{BASE}/api/extract", json={"text": SAMPLE, "country": country})
        ext = r.json()
        if not ext.get("ok"):
            print(f"  FAIL extract: {ext.get('error')}")
            return 1
        p = ext["passport"]
        print(f"  /api/extract  → ok skills={len(p['skills'])} activities={len(p['activities'])} credentials={len(p['credentials'])} languages={len(p['languages'])}")
        print("    skills:")
        for s in p["skills"]:
            print(f"      [{s['confidence']:.2f}] {s['label'][:60]:60}")

        # 2. risk
        r = c.post(f"{BASE}/api/risk", json={"passport": p, "country": country})
        rk = r.json()
        if not rk.get("ok"):
            print(f"  FAIL risk: {rk.get('error')}")
            return 1
        p2 = rk["passport"]
        print(f"  /api/risk     → ok tasks={len(p2['tasks'])} exposure={p2['weighted_automation_exposure']}")
        for t in p2["tasks"]:
            print(f"      [{t['risk_band']:>6} {t['risk_score']:.2f}  w={t['weight']:.2f}] {t['statement'][:60]}")

        # 3. opportunities
        r = c.post(f"{BASE}/api/opportunities", json={"passport": p2, "country": country})
        op = r.json()
        if not op.get("ok"):
            print(f"  FAIL opps: {op.get('error')}")
            return 1
        opps = op["opportunities"]
        bands = Counter(o["feasibility"] for o in opps)
        print(f"  /api/opportunities → ok n={len(opps)} bands=feasible:{bands['feasible']} stretch:{bands['stretch']} unrealistic:{bands['unrealistic']}")
        for o in opps[:5]:
            growth = o.get("sector_growth_yoy_pct")
            growth_str = f"{growth:+.1f}%" if growth is not None else "n/a"
            print(f"      [{o['feasibility']:>11}] {o['title'][:38]:38}  {o['wage_currency']} {o['wage_floor_local']:>7,.0f} (${o['wage_floor_usd']:>5,.0f}) growth {growth_str}")
            print(f"          → {o['feasibility_reason']}")

    return 0


def main() -> int:
    rc = 0
    for country in ("ghana", "india_rural"):
        rc |= run(country)
    print("\n" + ("✓ ALL OK" if rc == 0 else "✗ FAIL"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
