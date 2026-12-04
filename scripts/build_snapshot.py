"""Build the frozen NAVIGUIDE partner snapshot for the Open Agentic Web Challenge.

Reads the public, read-only NAVIGUIDE endpoints (GET only) and writes corrected copies
into data/. NAVIGUIDE itself is never modified.

Corrections, decided by the expedition (3 December 2026):
- the official departure is 15 May 2027: every timestamp of the 2026 plan is moved by
  exactly 365 days (15 May 2026 -> 15 May 2027, no leap day in between), so durations,
  holds and the order of the legs are unchanged;
- the official total distance is 38,747 nm (berrymappemonde.org). The per-leg distances
  computed by the NAVIGUIDE router are kept as measured, and their sum is published
  next to the official figure, with the gap, instead of being rescaled.

Usage: python scripts/build_snapshot.py [--source https://naviguide.fr]
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
SHIFT = timedelta(days=365)
OFFICIAL_DEPARTURE = "2027-05-15"
OFFICIAL_TOTAL_NM = 38747
LEG_FIELDS = (
    "from",
    "to",
    "departIso",
    "arriveIso",
    "daysAtSea",
    "plannedKnots",
    "holdDays",
    "legNm",
    "zees",
    "ampCount",
)


def fetch_json(url: str) -> dict:
    """GET a public JSON document."""
    request = Request(url, headers={"User-Agent": "naviguide-partner-api snapshot"})
    with urlopen(request, timeout=60) as response:
        return json.load(response)


def shift_iso(value: str | None) -> str | None:
    """Move an ISO-8601 UTC timestamp by SHIFT."""
    if not value:
        return value
    moment = datetime.fromisoformat(value) + SHIFT
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_plan(raw: dict) -> dict:
    """Keep the public leg fields and move the dates to the 2027 departure."""
    legs = []
    for index, leg in enumerate(raw.get("legs") or []):
        item = {key: leg.get(key) for key in LEG_FIELDS}
        item["index"] = index
        item["departIso"] = shift_iso(item["departIso"])
        item["arriveIso"] = shift_iso(item["arriveIso"])
        legs.append(item)
    computed = round(sum(float(leg.get("legNm") or 0) for leg in legs))
    return {
        "voyageId": "berry-mappemonde-2027-officiel",
        "officialDeparture": OFFICIAL_DEPARTURE,
        "officialTotalNm": OFFICIAL_TOTAL_NM,
        "computedRouteNm": computed,
        "gapNm": OFFICIAL_TOTAL_NM - computed,
        "officialSource": "https://berrymappemonde.org",
        "routerSource": "NAVIGUIDE plan-review, snapshot of " + str(raw.get("generatedAt")),
        "dateShiftDays": SHIFT.days,
        "legs": legs,
    }


def build_route(raw: dict) -> dict:
    """Copy the official route FeatureCollection with only public properties."""
    features = []
    for feature in raw.get("features") or []:
        props = feature.get("properties") or {}
        keep = {key: props[key] for key in ("from", "to", "type", "name", "kind") if key in props}
        features.append(
            {"type": "Feature", "geometry": feature.get("geometry"), "properties": keep}
        )
    return {
        "type": "FeatureCollection",
        "name": "berry-mappemonde-2027-officiel",
        "features": features,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="https://naviguide.fr")
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    plan = build_plan(fetch_json(f"{args.source}/voyage/official/plan-review"))
    route = build_route(fetch_json(f"{args.source}/route.geojson"))
    (DATA / "plan_2027.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    (DATA / "route_2027.geojson").write_text(json.dumps(route, ensure_ascii=False) + "\n")
    print(
        f"{len(plan['legs'])} legs, computed {plan['computedRouteNm']} nm,"
        f" official {OFFICIAL_TOTAL_NM} nm"
    )


if __name__ == "__main__":
    main()
