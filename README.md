# naviguide-partner-api

Read-only partner API and open agentic website for the **Berry-Mappemonde official voyage**,
built for [NaviBoat](https://github.com/Berry-Mappemonde/NaviBoat) and the Open Agentic Web
Challenge. It is a frozen, adapted copy of the public data of [NAVIGUIDE](https://naviguide.fr):
it does not call NAVIGUIDE at run time and does not write anywhere.

Planned host: `https://api.naviguide.fr` (not deployed yet, see [docs/DEPLOY.md](docs/DEPLOY.md)).

## What it serves

| Path | What |
|---|---|
| `GET /api/health` | Status, number of legs and EEZ polygons |
| `GET /api/voyage/summary` | Official departure (2027-05-15), official distance (38,747 nm, berrymappemonde.org), router distance (38,624 nm) and the gap |
| `GET /api/voyage/legs` | The 16 legs: ports, planned departure and arrival (UTC), days at sea, speed, hold days, distance, EEZs crossed |
| `GET /api/voyage/legs/{index}` | One leg |
| `GET /api/route.geojson` | Route line and ports |
| `GET /api/eez/at?lat=&lon=` | EEZ containing a position (Marine Regions v12), or high seas |
| `/` | Agentic website: `agent-manifest.json`, `naviguide_partner.network.json`, `links.json`, `bridge/action-bridge.html` |

Every response carries `Access-Control-Allow-Origin: *` and answers `OPTIONS` preflights
(GET and OPTIONS only, no credentials), so agent sites can call it from the browser.
The agent network `naviguide_partner` shares four reads with every site through its bridge:
`get_voyage_summary`, `list_voyage_legs`, `get_voyage_leg`, `find_eez_at`.

## Data corrections

The NAVIGUIDE planning snapshot of 3 December 2026 still started on 15 May 2026. This copy
shifts every date by +365 days so the voyage starts on the official date, **15 May 2027**. It
publishes the official distance, **38,747 nautical miles**, as given on berrymappemonde.org,
next to the distance the router computes for the same legs (38,624 nm) and the 123 nm gap.
Leg distances are not rescaled. `scripts/build_snapshot.py` rebuilds the files.

## What is not copied

No `.env`, key, token or credential; no navigation-plan archives; no Blue Intelligence history;
no AI-session logs; no personal data. Marine-protected-area geometry (ProtectedSeas) is left
out until its license is confirmed; only the per-leg count from NAVIGUIDE is kept.

## Run

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn server.app:app --port 8811
pytest -q
```

Not for navigation.

## License

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE) (MIT notice for the code
adapted from NAVIGUIDE, CC-BY 4.0 attribution for the EEZ data).
