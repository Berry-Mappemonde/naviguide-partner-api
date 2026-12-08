# Data sources

| File | Source | How it was made | License |
|---|---|---|---|
| `data/plan_2027.json` | `GET https://naviguide.fr` official voyage + plan-review (MIT logic adapted in `server/official_legs.py`) | Legs rebuilt (Halifax/Saint-Pierre, durations). Saint-Maur → La Rochelle and the return `leg-10` stay overland. Dates +365 days. Aerial gap story marked unverified | Berry-Mappemonde, published with this repository under Apache-2.0 |
| `data/route_2027.geojson` | `GET https://naviguide.fr` route GeoJSON, same snapshot | Copied as is (72 features) | Same |
| `data/eez_v12.geojson` | Blue Intelligence `GET /api/poe/zones/geojson`, itself from Marine Regions | Copied as is (285 EEZs, simplified) | CC-BY 4.0, Flanders Marine Institute, Maritime Boundaries v12 |

Excluded: ProtectedSeas marine-protected-area geometry (license to confirm), every private
or internal NAVIGUIDE file.
