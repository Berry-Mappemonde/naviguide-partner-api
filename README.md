# naviguide-partner-api

Read-only partner API and open agentic website for the **Berry-Mappemonde official voyage**,
built for [NaviBoat](https://github.com/Berry-Mappemonde/NaviBoat) and the Open Agentic Web
Challenge. It is a frozen, adapted copy of the public data of [NAVIGUIDE](https://naviguide.fr):
it does not call NAVIGUIDE at run time and does not write anywhere.

Deployed on Render Starter as `naviguide-partner-api` since 6 December 2026. The target host is `api.naviguide.fr`; see [docs/DEPLOY.md](docs/DEPLOY.md).

## What it serves

| Path | What |
|---|---|
| `GET /api/health` | Status, number of legs and EEZ polygons |
| `GET /api/voyage/summary` | Official departure (2027-05-15), official distance (38,747 nm), maritime router distance (38,624 nm), gap note (`gapExplanationStatus`: unverified), isolated 2026 simulation total (39,384 nm), `officialLegs` (=10), the Saint-Maur → La Rochelle overland segment, crew size (6) and public contact |
| `GET /api/voyage/legs` | Overland Saint-Maur → La Rochelle, then 16 maritime legs (Halifax/Saint-Pierre after Cayenne, through Europa, back to La Rochelle), then overland `leg-10` La Rochelle → Saint-Maur |
| `GET /api/voyage/legs/{index}` | One leg |
| `GET /api/route.geojson` | Route line and ports |
| `GET /api/eez/at?lat=&lon=` | EEZ containing a position (Marine Regions v12), or high seas |
| `/` | Agentic website: `agent-manifest.json`, `naviguide_partner.network.json`, `links.json`, `bridge/action-bridge.html` |

Every response carries `Access-Control-Allow-Origin: *` and answers `OPTIONS` preflights
(GET and OPTIONS only, no credentials), so agent sites can call it from the browser.
The agent network `naviguide_partner` shares four reads with every site through its bridge:
`get_voyage_summary`, `list_voyage_legs`, `get_voyage_leg`, `find_eez_at`.

## Data corrections

The public NAVIGUIDE `plan-review` feed still scrambled some marks (Halifax/Saint-Pierre out of
order, inflated Nouméa→Dzaoudzi and Europa→La Rochelle durations). This snapshot rebuilds legs from
the official voyage marks using the same rules as NAVIGUIDE `plan_review` / `voyage_clock`
(branch `fix/film-integral-parfait-v2`, read-only audit), then shifts every timestamp by +365 days
so the departure is **15 May 2027**. The loop is closed at **Saint-Maur**. Saint-Maur → La
Rochelle and the return La Rochelle → Saint-Maur (`id: leg-10`) are overland segments
(`type: overland`, `nonMaritime: true`, 4 h land calendar, 122 nm). Neither is a maritime
leg. The return has no sea-days and no road mode. `officialLegs` stays **10**. Published totals: **38,747 nm** official (berrymappemonde.org, the official
voyage cumNm), **38,624 nm** maritime router sum. The 123 nm gap is recorded in `gapNote`.
The story that it is Cayenne↔Halifax air miles counted in the official total is **unverified**
(`gapExplanationStatus`): the published definition is the cumNm, and the official voyage does
not add air or jump points into that cumNm. **39,384 nm** is the 2026 simulation, kept in
`simulation2026Nm` only. Fine-grained maritime legs include the Halifax↔Saint-Pierre side legs.
`officialLegs` stays **10** for the coarse contract consumed by voice and NaviBoat.
`scripts/build_snapshot.py` rebuilds the files.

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
