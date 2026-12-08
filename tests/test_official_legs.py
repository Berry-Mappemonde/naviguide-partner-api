from fastapi.testclient import TestClient

from server.app import app
from server.official_legs import (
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
    legs = client.get("/api/voyage/legs").json()["legs"]
    assert legs[0]["from"].startswith("Saint-Maur")
    assert legs[-1]["to"].startswith("Saint-Maur")
    assert legs[0]["to"] == legs[1]["from"] == "La Rochelle"
    assert_leg_quality(legs)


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
    assert "39384" in summary.get("gapNote", "") or str(SIMULATION_2026_NM) in summary.get("gapNote", "")


def test_return_leg_is_la_rochelle_saint_maur_without_extra_fields() -> None:
    legs = client.get("/api/voyage/legs").json()["legs"]
    last = legs[-1]
    assert last["from"] == "La Rochelle"
    assert last["to"].startswith("Saint-Maur")
    assert last["legNm"] == 122
    assert set(last) == {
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
        "index",
    }