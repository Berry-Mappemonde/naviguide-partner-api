from fastapi.testclient import TestClient

from server.app import app

client = TestClient(app)
ORIGIN = {"Origin": "https://naviboat.example"}


def test_summary_has_official_values() -> None:
    body = client.get("/api/voyage/summary").json()
    assert body["officialDeparture"] == "2027-05-15"
    assert body["officialTotalNm"] == 38747
    assert body["computedRouteNm"] == 38624
    assert body["gapNm"] == 38747 - body["computedRouteNm"]
    assert body["officialLegs"] == 10
    assert body["gapExplanationStatus"] == "unverified"
    assert body["firstPort"].startswith("Saint-Maur")
    assert body["landSegments"][0]["type"] == "overland"
    assert body["landSegments"][1]["id"] == "leg-10"


def test_legs_start_on_official_departure_and_are_ordered() -> None:
    body = client.get("/api/voyage/legs").json()
    outbound = body["landSegments"][0]
    closing = body["landSegments"][1]
    legs = body["legs"]
    assert outbound["departIso"].startswith("2027-05-15")
    assert outbound["from"].startswith("Saint-Maur")
    assert legs[0]["from"] == "La Rochelle"
    assert closing["id"] == "leg-10"
    departs = [
        outbound["departIso"],
        *[leg["departIso"] for leg in legs],
        closing["departIso"],
    ]
    assert departs == sorted(departs)


def test_unknown_leg_is_404() -> None:
    assert client.get("/api/voyage/legs/999").status_code == 404


def test_eez_lookup_and_high_seas() -> None:
    french = client.get("/api/eez/at", params={"lat": 43.0, "lon": 7.0}).json()
    assert french["eez"]["iso2"] == "FR"
    assert client.get("/api/eez/at", params={"lat": 30.0, "lon": -40.0}).json()["highSeas"] is True


def test_cors_on_api_and_agent_files() -> None:
    for path in (
        "/api/voyage/summary",
        "/agent-manifest.json",
        "/naviguide_partner.network.json",
        "/links.json",
    ):
        response = client.get(path, headers=ORIGIN)
        assert response.status_code == 200, path
        assert response.headers["access-control-allow-origin"] == "*", path


def test_preflight() -> None:
    response = client.options(
        "/api/voyage/legs",
        headers={**ORIGIN, "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] in ("*", ORIGIN["Origin"])
