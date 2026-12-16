"""Rebuild official voyage legs from NAVIGUIDE marks (logic ported from plan_review / voyage_clock).

Read-only adaptation for the partner snapshot: fixes Halifax/Saint-Pierre order,
Nouméa→Dzaoudzi and Europa→La Rochelle distances, and closes the loop at Saint-Maur.
Saint-Maur → La Rochelle stays the overland segment already on the official route
(type ``overland``, points ``nonMaritime``), outside the maritime legs.
"""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime, timedelta
from typing import Any

PLANNED_KNOTS = 8.0
AIR_HOP_RETURN_NM = 80.0
HUB_STOP_NAME = "Halifax (Nouvelle-Écosse)"
OFFICIAL_TOTAL_NM = 38747
MARITIME_ROUTE_NM = 38624
SIMULATION_2026_NM = 39384
OFFICIAL_LEG_COUNT = 10
DEFAULT_HOLD_DAYS = 3
LAND_LEG_NM = 122
# Same calendar offset as NAVIGUIDE voyage_clock.LAND_CALENDAR_HOURS (not a sea passage).
LAND_CALENDAR_HOURS = 4.0
# The aerial-transfer account of gapNm has no source. See gap_explanation.
GAP_EXPLANATION_STATUS = "unverified"
MAX_SEA_DAY_RATIO = 10.0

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


def parse_iso(value: str) -> datetime:
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def to_iso(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def planned_sea_days(leg_nm: float, knots: float = PLANNED_KNOTS) -> float:
    kn = float(knots) if knots and float(knots) > 0 else PLANNED_KNOTS
    return round(max(0.0, float(leg_nm) or 0.0) / kn / 24.0, 1)


def _nm_apart(lat1: Any, lon1: Any, lat2: Any, lon2: Any) -> float | None:
    try:
        p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
        dphi = math.radians(float(lat2) - float(lat1))
        dlamb = math.radians(float(lon2) - float(lon1))
    except (TypeError, ValueError):
        return None
    a = math.sin(dphi / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlamb / 2.0) ** 2
    return 2.0 * 3440.065 * math.asin(min(1.0, math.sqrt(a)))


def _norm_stop(name: str) -> str:
    return re.sub(r"[\s\-]+", "-", (name or "").strip().lower())


def is_land_leg(from_name: str, to_name: str) -> bool:
    names = {_norm_stop(from_name), _norm_stop(to_name)}
    has_maur = any(n.startswith("saint-maur") for n in names)
    has_rochelle = any(n.startswith("la-rochelle") for n in names)
    return has_maur and has_rochelle


def is_outbound_overland(from_name: str, to_name: str) -> bool:
    """Saint-Maur → La Rochelle only. The return stays the loop-closing land leg."""
    return is_land_leg(from_name, to_name) and _norm_stop(from_name).startswith("saint-maur")


def is_air_leg(from_name: str, to_name: str) -> bool:
    a, b = from_name or "", to_name or ""
    if "Cayenne" in a and "Halifax" in b:
        return True
    if "Halifax" in a and "Cayenne" in b:
        return True
    return False


def detect_air_episodes(points: list[dict]) -> list[dict]:
    pts = list(points or [])
    jump_idx = [i for i in range(1, len(pts)) if pts[i].get("jump")]
    episodes: list[dict] = []
    used: set[int] = set()
    for a, ja in enumerate(jump_idx):
        if ja in used or ja < 1:
            continue
        origin = pts[ja - 1]
        for jb in jump_idx[a + 1 :]:
            if jb in used:
                continue
            gap = _nm_apart(
                origin.get("lat"),
                origin.get("lon"),
                pts[jb].get("lat"),
                pts[jb].get("lon"),
            )
            if gap is None or gap > AIR_HOP_RETURN_NM:
                continue
            episodes.append({"ja": ja, "jb": jb})
            used.add(ja)
            used.add(jb)
            break
    return episodes


def with_hub_marks(marks: list[dict], points: list[dict], episodes: list[dict]) -> list[dict]:
    out = [dict(m) for m in marks if isinstance(m, dict) and m.get("name")]
    out = [m for m in out if m.get("name") != HUB_STOP_NAME or m.get("nm") is not None]
    have_idx = {m["index"] for m in out if isinstance(m.get("index"), int)}

    def push(index: int, point: dict, kind: str) -> None:
        if index in have_idx or not (0 <= index < len(points)):
            return
        have_idx.add(index)
        out.append(
            {
                "name": HUB_STOP_NAME,
                "index": index,
                "lat": point.get("lat"),
                "lon": point.get("lon"),
                "nm": point.get("cumNm") or 0,
                "filmNm": point.get("filmCum", point.get("cumNm", 0)) or 0,
                "kind": kind,
            }
        )

    for episode in episodes or []:
        ja, jb = int(episode["ja"]), int(episode["jb"])
        push(ja, points[ja], "hub")
        ret_hub = jb - 1
        if ret_hub != ja and ret_hub > ja:
            push(ret_hub, points[ret_hub], "hub")

    def sort_key(mark: dict) -> tuple:
        nm = mark.get("nm")
        if nm is not None:
            return (0, float(nm), float(mark.get("index") or 0))
        return (1, float(mark.get("index") or 0), 0.0)

    return sorted(out, key=sort_key)


def _cayenne_nm(marks_by_name: dict[str, dict]) -> float:
    mark = marks_by_name.get("Cayenne (Guyane)")
    return float(mark["nm"]) if mark and mark.get("nm") is not None else 0.0


def _leg_distance_nm(from_mark: dict, to_mark: dict, *, marks_by_name: dict[str, dict]) -> int:
    if is_land_leg(from_mark["name"], to_mark["name"]):
        return LAND_LEG_NM
    from_name, to_name = from_mark.get("name") or "", to_mark.get("name") or ""
    if "Cayenne" in from_name and "Papeete" in to_name:
        return 6467
    from_nm, to_nm = from_mark.get("nm"), to_mark.get("nm")
    if from_nm is not None and to_nm is not None:
        delta = float(to_nm) - float(from_nm)
        if delta > 0.5:
            return round(delta)
    if HUB_STOP_NAME in (from_name, to_name):
        return 489
    return 0


def _hold_days(mark: dict) -> int:
    raw = mark.get("holdDays")
    if raw is not None:
        try:
            return int(raw)
        except (TypeError, ValueError):
            pass
    hours = mark.get("holdHours")
    if hours is not None:
        try:
            return round(float(hours) / 24.0)
        except (TypeError, ValueError):
            pass
    name = _norm_stop(mark.get("name") or "")
    if "halifax" in name:
        return 1
    if "saint-maur" in name:
        return 0
    return DEFAULT_HOLD_DAYS


def _norm_leg_name(name: str) -> str:
    return _norm_stop(name.split(" (")[0])


def _extras_for_leg(raw_legs: list[dict], from_name: str, to_name: str) -> dict[str, Any]:
    a, b = _norm_leg_name(from_name), _norm_leg_name(to_name)
    for leg in raw_legs or []:
        if _norm_leg_name(leg.get("from") or "") == a and _norm_leg_name(leg.get("to") or "") == b:
            return {
                "zees": leg.get("zees") or [],
                "ampCount": int(leg.get("ampCount") or 0),
            }
    for leg in raw_legs or []:
        if _norm_leg_name(leg.get("from") or "") == a:
            return {
                "zees": leg.get("zees") or [],
                "ampCount": int(leg.get("ampCount") or 0),
            }
    return {"zees": [], "ampCount": 0}


def build_land_segments(voyage: dict) -> list[dict]:
    """Saint-Maur → La Rochelle as the official overland segment, not a sea leg.

    Route GeoJSON already marks this feature ``type: overland``. The official
    voyage marks the same two points ``nonMaritime``. Duration is the NAVIGUIDE
    land calendar (4 h), not a sea-day figure and not a road mode.
    Distance is the published rounding of that cumNm span (122 nm).
    """
    t0 = parse_iso(voyage.get("t0") or "2026-05-15T08:00:00Z")
    origin = "Saint-Maur (Berry, Indre)"
    destination = "La Rochelle"
    for mark in voyage.get("marks") or []:
        name = mark.get("name") or ""
        if _norm_stop(name).startswith("saint-maur"):
            origin = name
        elif _norm_stop(name).startswith("la-rochelle"):
            destination = name
            break
    return [
        {
            "from": origin,
            "to": destination,
            "departIso": to_iso(t0),
            "arriveIso": to_iso(t0 + timedelta(hours=LAND_CALENDAR_HOURS)),
            "legNm": LAND_LEG_NM,
            "type": "overland",
            "nonMaritime": True,
        }
    ]


def closing_overland(last_maritime: dict) -> dict:
    """La Rochelle → Saint-Maur closes the loop as leg-10.

    Same overland calendar as the outbound segment (4 h). It is not a sea
    passage: no daysAtSea, no planned speed, no road mode, no tB.
    officialLegs stays 10; this id is the closing segment, not an 11th sea leg.
    Departure follows the hold already stored on the arrival at La Rochelle.
    """
    depart = parse_iso(last_maritime["arriveIso"]) + timedelta(
        days=int(last_maritime.get("holdDays") or 0)
    )
    arrive = depart + timedelta(hours=LAND_CALENDAR_HOURS)
    return {
        "id": "leg-10",
        "from": "La Rochelle",
        "to": "Saint-Maur (Berry, Indre)",
        "departIso": to_iso(depart),
        "arriveIso": to_iso(arrive),
        "legNm": LAND_LEG_NM,
        "type": "overland",
        "nonMaritime": True,
    }


def build_legs(voyage: dict, raw_plan_review: dict) -> list[dict]:
    """Maritime legs only. The outbound and return overland segments stay outside."""
    marks = with_hub_marks(
        voyage.get("marks") or [],
        voyage.get("points") or [],
        detect_air_episodes(voyage.get("points") or []),
    )
    raw_legs = raw_plan_review.get("legs") or []
    marks_by_name = {m["name"]: m for m in marks if m.get("name")}
    pairs: list[tuple[dict, dict]] = []
    for left, right in zip(marks, marks[1:], strict=False):
        if is_air_leg(left["name"], right["name"]):
            continue
        if is_outbound_overland(left["name"], right["name"]):
            continue
        if float(left.get("nm") or 0) == float(right.get("nm") or 0) and not is_land_leg(
            left["name"], right["name"]
        ):
            continue
        if HUB_STOP_NAME in (left.get("name") or "") and "Papeete" in (right.get("name") or ""):
            cayenne = marks_by_name.get("Cayenne (Guyane)")
            if cayenne:
                pairs.append((cayenne, right))
                continue
        pairs.append((left, right))

    t0 = parse_iso(voyage.get("t0") or "2026-05-15T08:00:00Z")
    legs: list[dict] = []
    # Sea clock opens when the overland segment ends (NAVIGUIDE LAND_CALENDAR_HOURS).
    # The La Rochelle quay stay is not charged before the first sail.
    cursor = t0 + timedelta(hours=LAND_CALENDAR_HOURS)
    for index, (left, right) in enumerate(pairs):
        leg_nm = _leg_distance_nm(left, right, marks_by_name=marks_by_name)
        if leg_nm <= 0:
            continue
        hold_before = _hold_days(left) if index else 0
        depart = cursor + timedelta(days=hold_before if index else 0)
        days = planned_sea_days(leg_nm)
        arrive = depart + timedelta(days=days)
        extras = _extras_for_leg(raw_legs, left["name"], right["name"])
        legs.append(
            {
                "from": left["name"],
                "to": right["name"],
                "departIso": to_iso(depart),
                "arriveIso": to_iso(arrive),
                "daysAtSea": days,
                "plannedKnots": PLANNED_KNOTS,
                "holdDays": _hold_days(right),
                "legNm": leg_nm,
                "zees": extras["zees"],
                "ampCount": extras["ampCount"],
                "index": len(legs),
            }
        )
        cursor = arrive + timedelta(days=_hold_days(right))

    return legs


def computed_route_nm(legs: list[dict]) -> int:
    """Maritime total. Saint-Maur↔La Rochelle stays out, as in NAVIGUIDE plan-review."""
    total = 0.0
    for leg in legs:
        if is_land_leg(leg.get("from", ""), leg.get("to", "")):
            continue
        total += float(leg.get("legNm") or 0)
    return round(total)


def gap_explanation(computed: int) -> str:
    """State the arithmetic gap and mark the aerial-transfer story unverified.

    Checked sources, none of which state that Cayenne↔Halifax air miles are inside
    the official 38,747 nm: berrymappemonde.org (9 Nov 2026) defines that figure as
    the official voyage cumNm; naviguide.fr/voyage/official does not add air/jump
    points into cumNm; naviguide.fr/voyage/official/plan-review sums the maritime
    legs from La Rochelle. No replacement cause is asserted here.
    """
    delta = OFFICIAL_TOTAL_NM - computed
    if delta == 0:
        return "Le total des milles des jambes publiées coïncide avec le chiffre officiel."
    return (
        f"Écart de {delta} nm ({OFFICIAL_TOTAL_NM} − {computed}). "
        "L'explication « milles des transferts aériens Cayenne↔Halifax intégrés au "
        "total officiel » est non vérifiée : aucune source consultée ne l'établit. "
        "Source du total officiel : https://berrymappemonde.org/fr/ "
        "(chiffres vérifiés le 9 novembre 2026), cumNm du voyage officiel NAVIGUIDE. "
        "Source du voyage : https://naviguide.fr/voyage/official "
        "(les points air/jump n'incrémentent pas cumNm). "
        "Source des jambes maritimes : https://naviguide.fr/voyage/official/plan-review "
        f"(somme {MARITIME_ROUTE_NM} nm, départ La Rochelle). "
        f"La simulation 2026 ({SIMULATION_2026_NM} nm) reste isolée dans simulation2026Nm."
    )


def assert_leg_quality(legs: list[dict], land_segments: list[dict] | None = None) -> None:
    if not legs:
        raise ValueError("no legs")
    segments = list(land_segments or [])
    if not segments:
        raise ValueError("missing overland segment Saint-Maur → La Rochelle")
    outbound = segments[0]
    if not _norm_stop(outbound.get("from", "")).startswith("saint-maur"):
        raise ValueError("overland segment must start at Saint-Maur")
    if not _norm_stop(outbound.get("to", "")).startswith("la-rochelle"):
        raise ValueError("overland segment must end at La Rochelle")
    if outbound.get("type") != "overland" or outbound.get("nonMaritime") is not True:
        raise ValueError("Saint-Maur → La Rochelle must stay overland and nonMaritime")
    for banned in ("daysAtSea", "plannedKnots", "byRoad", "tB"):
        if banned in outbound:
            raise ValueError(f"overland segment must not carry {banned}")
    if any(is_outbound_overland(leg.get("from", ""), leg.get("to", "")) for leg in legs):
        raise ValueError("Saint-Maur → La Rochelle must stay outside maritime legs")
    if legs[0].get("from") != outbound.get("to"):
        raise ValueError("maritime legs must start where the overland segment ends")
    if len(segments) < 2 or segments[1].get("id") != "leg-10":
        raise ValueError("the return must close the loop as leg-10")
    closing = segments[1]
    if not _norm_stop(closing.get("from", "")).startswith("la-rochelle"):
        raise ValueError("leg-10 must leave La Rochelle")
    if not _norm_stop(closing.get("to", "")).startswith("saint-maur"):
        raise ValueError("leg-10 must end at Saint-Maur")
    if closing.get("type") != "overland" or closing.get("nonMaritime") is not True:
        raise ValueError("leg-10 must stay overland and nonMaritime")
    for banned in ("daysAtSea", "plannedKnots", "byRoad", "tB", "holdDays"):
        if banned in closing:
            raise ValueError(f"leg-10 must not carry {banned}")
    if not _norm_stop(legs[-1]["to"]).startswith("la-rochelle"):
        raise ValueError("the last maritime leg must arrive at La Rochelle")
    if any(is_land_leg(leg.get("from", ""), leg.get("to", "")) for leg in legs):
        raise ValueError("Saint-Maur stays outside the maritime legs")
    air_hops = {
        ("Cayenne (Guyane)", HUB_STOP_NAME),
        (HUB_STOP_NAME, "Cayenne (Guyane)"),
    }
    for prev, nxt in zip(legs, legs[1:], strict=False):
        if prev["to"] == nxt["from"]:
            continue
        if (prev["to"], nxt["from"]) in air_hops:
            continue
        hub = HUB_STOP_NAME.split(" (")[0]
        if prev["to"].startswith(hub) and nxt["from"].startswith("Cayenne"):
            continue
        raise ValueError(f"broken chain: {prev['to']} -> {nxt['from']}")
    for leg in legs:
        if is_land_leg(leg.get("from", ""), leg.get("to", "")):
            continue
        days = float(leg["daysAtSea"])
        planned = planned_sea_days(float(leg["legNm"]))
        if planned > 0 and days / planned > MAX_SEA_DAY_RATIO:
            raise ValueError(f"aberrant duration {leg['from']} -> {leg['to']}: {days} d")
    total = computed_route_nm(legs)
    if abs(total - MARITIME_ROUTE_NM) > 2:
        raise ValueError(f"computed maritime total {total} nm != expected {MARITIME_ROUTE_NM} nm")
