# Data sources

| File | Source | How it was made | License |
|---|---|---|---|
| `data/plan_2027.json` | `GET https://naviguide.fr` plan-review API, snapshot of 2026-12-03 06:04 UTC | Dates shifted by +365 days; official departure and distance added (berrymappemonde.org) | Berry-Mappemonde, published with this repository under Apache-2.0 |
| `data/route_2027.geojson` | `GET https://naviguide.fr` route GeoJSON, same snapshot | Copied as is (72 features) | Same |
| `data/eez_v12.geojson` | Blue Intelligence `GET /api/poe/zones/geojson`, itself from Marine Regions | Copied as is (285 EEZs, simplified) | CC-BY 4.0, Flanders Marine Institute, Maritime Boundaries v12 |

Excluded: ProtectedSeas marine-protected-area geometry (license to confirm), every private
or internal NAVIGUIDE file.
