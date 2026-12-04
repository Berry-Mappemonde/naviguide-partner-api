"""EEZ point lookup on the Marine Regions v12 layer (285 EEZs).

Adapted from NAVIGUIDE `naviguide-simulator/server/zee_local.py` (MIT License,
Copyright (c) 2026 Berry-Mappemonde): same idea, a shapely STRtree over the EEZ polygons
served by Blue Intelligence, answered locally. This copy reads a frozen file from
data/ instead of downloading and caching it, and drops the land and quay heuristics.
Geometry: Flanders Marine Institute, Marine Regions, Maritime Boundaries v12 (CC-BY 4.0).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

EEZ_FILE = Path(__file__).resolve().parent.parent / "data" / "eez_v12.geojson"
PUBLIC_FIELDS = ("mrgid", "name", "geoname", "iso2", "sovereign", "pol_type")


@lru_cache(maxsize=1)
def _index() -> tuple[STRtree, list[Any], list[dict[str, Any]]]:
    collection = json.loads(EEZ_FILE.read_text())
    geoms: list[Any] = []
    props: list[dict[str, Any]] = []
    for feature in collection.get("features") or []:
        geometry = feature.get("geometry")
        if not geometry:
            continue
        geoms.append(shape(geometry))
        raw = feature.get("properties") or {}
        props.append({key: raw.get(key) for key in PUBLIC_FIELDS})
    return STRtree(geoms), geoms, props


def eez_count() -> int:
    """Number of EEZ polygons loaded."""
    return len(_index()[1])


def eez_at(lat: float, lon: float) -> dict[str, Any] | None:
    """Return the EEZ that contains the point, or None on the high seas."""
    tree, geoms, props = _index()
    point = Point(lon, lat)
    for idx in tree.query(point):
        if geoms[int(idx)].covers(point):
            return props[int(idx)]
    return None
