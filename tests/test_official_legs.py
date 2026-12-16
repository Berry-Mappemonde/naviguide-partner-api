from fastapi.testclient import TestClient

from server.app import app
from server.official_legs import (
    GAP_EXPLANATION_STATUS,
    MARITIME_ROUTE_NM,
    OFFICIAL_TOTAL_NM,
    SIMULATION_2026_NM,
    assert_leg_quality,
    is_land_leg,
    planned_sea_days,
)

client = TestClient(app)

MAX_REASONABLE_SEA_DAYS = 100.0


def test_voyage_loop_is_closed() -> None:
    body = client.get("/api/voyage/legs").json()
    legs = body["legs"]
    land = body["landSegments"]
    assert land[0]["from"].startswith("Saint-Maur")
    assert land[0]["to"] == "La Rochelle"
    assert legs[0]["from"] == "La Rochelle"
    assert legs[0]["to"] == legs[1]["from"]
    assert legs[-1]["to"] == "La Rochelle"
    assert land[1]["id"] == "leg-10"
    assert land[1]["to"].startswith("Saint-Maur")
    assert_leg_quality(legs, land)


def test_halifax_legs_follow_cayenne() -> None:
    legs = client.get("/api/voyage/legs").json()["legs"]
    names = [(leg["from"], leg["to"]) for leg in legs]
    idx = next(i for i, pair in enumerate(names) if "Cayenne" in pair[1] and "Marigot" in pair[0])
    halifax_leg = names[idx + 1]
    assert "Halifax" in halifax_leg[0] and "Saint-Pierre" in halifax_leg[1]
    assert legs[idx + 1]["legNm"] == 489
    assert legs[idx + 2]["legNm"] == 489
    cay_papeete = names[idx + 3]
    assert cay_papeete[0].startswith("Cayenne") and "Papeete" in cay_papeete[1]
    assert legs[idx + 3]["legNm"] == 6467


def test_no_aberrant_sea_durations() -> None:
    legs = client.get("/api/voyage/legs").json()["legs"]
    for leg in legs:
        if is_land_leg(leg["from"], leg["to"]):
            continue
        planned = planned_sea_days(leg["legNm"])
        assert float(leg["daysAtSea"]) <= MAX_REASONABLE_SEA_DAYS
        assert float(leg["daysAtSea"]) <= planned * 10


def test_official_totals_and_simulation_isolation() -> None:
    summary = client.get("/api/voyage/summary").json()
    assert summary["officialTotalNm"] == OFFICIAL_TOTAL_NM
    assert summary["computedRouteNm"] == MARITIME_ROUTE_NM
    assert summary["gapNm"] == OFFICIAL_TOTAL_NM - MARITIME_ROUTE_NM
    assert summary["simulation2026Nm"] == SIMULATION_2026_NM
    assert summary["officialLegs"] == 10
    assert summary["crewSize"] == 6
    assert summary["contact"] == "contact@berrymappemonde.org"
    assert summary["gapExplanationStatus"] == GAP_EXPLANATION_STATUS == "unverified"
    note = summary.get("gapNote", "")
    assert "non vérifiée" in note
    assert "berrymappemonde.org" in note
    assert str(SIMULATION_2026_NM) in note
    assert "intégrés au total officiel" in note


def test_saint_maur_la_rochelle_is_overland_outside_maritime_legs() -> None:
    body = client.get("/api/voyage/legs").json()
    land = body["landSegments"]
    assert len(land) == 2
    segment = land[0]
    assert segment["type"] == "overland"
    assert segment["nonMaritime"] is True
    assert segment["legNm"] == 122
    assert segment["departIso"] == "2027-05-15T08:00:00Z"
    assert segment["arriveIso"] == "2027-05-15T12:00:00Z"
    assert body["legs"][0]["departIso"] == segment["arriveIso"]
    assert "daysAtSea" not in segment
    assert "plannedKnots" not in segment
    assert "byRoad" not in segment
    assert "tB" not in segment
    assert all(
        not (leg["from"].startswith("Saint-Maur") and leg["to"] == "La Rochelle")
        for leg in body["legs"]
    )


def test_return_leg_is_la_rochelle_saint_maur_without_extra_fields() -> None:
    body = client.get("/api/voyage/legs").json()
    closing = body["landSegments"][1]
    assert closing["id"] == "leg-10"
    assert closing["from"] == "La Rochelle"
    assert closing["to"].startswith("Saint-Maur")
    assert closing["legNm"] == 122
    assert closing["type"] == "overland"
    assert closing["nonMaritime"] is True
    assert "daysAtSea" not in closing
    assert "plannedKnots" not in closing
    assert "byRoad" not in closing
    assert "tB" not in closing
    assert body["legs"][-1]["from"].startswith("Europa")
    assert body["legs"][-1]["to"] == "La Rochelle"
    assert all(not is_land_leg(leg["from"], leg["to"]) for leg in body["legs"])
    summary = client.get("/api/voyage/summary").json()
    assert summary["officialLegs"] == 10
    assert summary["lastArrival"] == closing["arriveIso"]
