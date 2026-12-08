"""NAVIGUIDE partner API for NaviBoat (Open Agentic Web Challenge).

Read-only. Serves a frozen, corrected copy of the Berry-Mappemonde official voyage
(departure 15 May 2027, official distance 38,747 nm) and an EEZ lookup, plus the open
agentic website in site/. Every response carries CORS headers so that agentic websites
can call it from the browser.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from server.zee import eez_at, eez_count

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"


def allowed_origins() -> list[str]:
    """Origins allowed by CORS. Public read-only data: '*' unless restricted by env."""
    raw = os.environ.get("PARTNER_ALLOWED_ORIGINS", "*")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(title="NAVIGUIDE partner API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
    max_age=600,
)


@lru_cache(maxsize=1)
def plan() -> dict[str, Any]:
    return json.loads((DATA / "plan_2027.json").read_text())


@lru_cache(maxsize=1)
def route() -> dict[str, Any]:
    return json.loads((DATA / "route_2027.geojson").read_text())


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "legs": len(plan()["legs"]), "eez": eez_count()}


@app.get("/api/voyage/summary")
def voyage_summary() -> dict[str, Any]:
    data = plan()
    legs = data["legs"]
    return {
        key: data[key]
        for key in (
            "voyageId",
            "officialDeparture",
            "officialTotalNm",
            "computedRouteNm",
            "gapNm",
            "gapNote",
            "gapExplanationStatus",
            "simulation2026Nm",
            "officialLegs",
            "crewSize",
            "contact",
            "officialSource",
            "routerSource",
            "landSegments",
        )
        if key in data
    } | {
        "legCount": len(legs),
        "firstPort": (
            data["landSegments"][0]["from"]
            if data.get("landSegments")
            else (legs[0]["from"] if legs else None)
        ),
        "lastArrival": (
            data["landSegments"][-1]["arriveIso"]
            if data.get("landSegments")
            else (legs[-1]["arriveIso"] if legs else None)
        ),
    }


@app.get("/api/voyage/legs")
def voyage_legs() -> dict[str, Any]:
    data = plan()
    return {
        "voyageId": data["voyageId"],
        "landSegments": data.get("landSegments") or [],
        "legs": data["legs"],
    }


@app.get("/api/voyage/legs/{index}")
def voyage_leg(index: int) -> dict[str, Any]:
    legs = plan()["legs"]
    if index < 0 or index >= len(legs):
        raise HTTPException(
            status_code=404, detail=f"No leg {index}; legs are 0 to {len(legs) - 1}."
        )
    return legs[index]


@app.get("/api/route.geojson")
def route_geojson() -> JSONResponse:
    return JSONResponse(route(), media_type="application/geo+json")


@app.get("/api/eez/at")
def eez_lookup(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> dict[str, Any]:
    zone = eez_at(lat, lon)
    return {
        "lat": lat,
        "lon": lon,
        "eez": zone,
        "highSeas": zone is None,
        "note": (
            "Simplified Marine Regions v12 polygons: a point within a few miles of a coast"
            " or on land can read as high seas. Not for navigation."
        ),
    }


if SITE.is_dir():
    app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
