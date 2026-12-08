"""Build the frozen NAVIGUIDE partner snapshot for the Open Agentic Web Challenge.

Reads the public, read-only NAVIGUIDE endpoints (GET only) and writes corrected copies
into data/. NAVIGUIDE itself is never modified.

Corrections (WP-BI-1, Berry-Mappemonde expedition):
- legs are rebuilt from `/voyage/official` marks with NAVIGUIDE `plan_review` /
  `voyage_clock` rules (Halifax/Saint-Pierre side legs, Cayenne→Papeete 6,467 nm, no aberrant
  Nouméa→Dzaoudzi / Europa→La Rochelle durations);
- closed loop Saint-Maur → La Rochelle → DROM-COM → Europa → La Rochelle → Saint-Maur;
- Saint-Maur → La Rochelle kept as an overland segment, outside maritime legs;
- dates shifted +365 days to the official departure 15 May 2027;
- official 38,747 nm vs maritime 38,624 nm (aerial gap story unverified);
- 2026 simulation 39,384 nm isolated.

Usage: python scripts/build_snapshot.py [--source https://naviguide.fr]
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

from server.official_legs import (
    GAP_EXPLANATION_STATUS,
    LEG_FIELDS,
    OFFICIAL_LEG_COUNT,
    OFFICIAL_TOTAL_NM,
    SIMULATION_2026_NM,
    assert_leg_quality,
    build_land_segments,
    build_legs,
    closing_overland,
    computed_route_nm,
    gap_explanation,
)

DATA = Path(__file__).resolve().parent.parent / "data"
SHIFT = timedelta(days=365)
OFFICIAL_DEPARTURE = "2027-05-15"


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


def build_plan(raw_review: dict, voyage: dict) -> dict:
    """Rebuild legs from official marks (NAVIGUIDE plan_review logic), then shift dates to 2027."""
    land_segments = []
    for segment in build_land_segments(voyage):
        item = dict(segment)
        item["departIso"] = shift_iso(item["departIso"])
        item["arriveIso"] = shift_iso(item["arriveIso"])
        land_segments.append(item)
    legs = []
    for leg in build_legs(voyage, raw_review):
        item = {key: leg.get(key) for key in LEG_FIELDS}
        item["index"] = leg["index"]
        item["departIso"] = shift_iso(item["departIso"])
        item["arriveIso"] = shift_iso(item["arriveIso"])
        legs.append(item)
    land_segments.append(closing_overland(legs[-1]))
    assert_leg_quality(legs, land_segments)
    computed = computed_route_nm(legs)
    return {
        "voyageId": "berry-mappemonde-2027-officiel",
        "officialDeparture": OFFICIAL_DEPARTURE,
        "officialTotalNm": OFFICIAL_TOTAL_NM,
        "computedRouteNm": computed,
        "gapNm": OFFICIAL_TOTAL_NM - computed,
        "gapNote": gap_explanation(computed),
        "gapExplanationStatus": GAP_EXPLANATION_STATUS,
        "simulation2026Nm": SIMULATION_2026_NM,
        "officialLegs": OFFICIAL_LEG_COUNT,
        "officialSource": "https://berrymappemonde.org",
        "routerSource": "NAVIGUIDE official marks + plan-review, snapshot of "
        + str(raw_review.get("generatedAt")),
        "dateShiftDays": SHIFT.days,
        "crewSize": 6,
        "contact": "contact@berrymappemonde.org",
        "landSegments": land_segments,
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
    plan = build_plan(
        fetch_json(f"{args.source}/voyage/official/plan-review"),
        fetch_json(f"{args.source}/voyage/official"),
    )
    route = build_route(fetch_json(f"{args.source}/route.geojson"))
    (DATA / "plan_2027.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    (DATA / "route_2027.geojson").write_text(json.dumps(route, ensure_ascii=False) + "\n")
    print(
        f"{len(plan['legs'])} legs, computed {plan['computedRouteNm']} nm,"
        f" official {OFFICIAL_TOTAL_NM} nm"
    )


if __name__ == "__main__":
    main()
