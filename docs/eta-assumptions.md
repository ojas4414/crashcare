# ETA assumptions (Day 4)

Owner: geospatial-routing-engineer role, built by the main session. Applies to `theme3/data/eta_matrix.json` and `theme3/eta.py`.

## What the matrix is
- 159 nodes: 150 crash points `P000` to `P149` (1 km apart along the NH-65 stretch, from `theme3/scripts/cache/samples.csv`) and the 9 overlay hospitals (`data/hospital_tier_overlay.csv`, coordinates from `data/hospitals_nh65.csv`). All 25,122 directed pairs are present, including hospital-to-hospital (the transfer leg) and point-to-point (ambulance base to scene; bases are crash points, see `theme3/data/ambulances.csv`).
- Built once, offline, by `theme3/scripts/build_eta.py` against the public OSRM demo server (`router.project-osrm.org`, car profile). Only coordinates of public hospitals and synthetic road points were sent. The demo server does not publish its OSM snapshot date, so none is claimed; the fetch date (2026-12-13) is in `meta.built`. Attribution "© OpenStreetMap contributors" goes in the README and the dashboard map footer.
- Minutes, one decimal, directional as OSRM answers. Shipped as `theme3/data/eta_matrix.json`; no live OSRM client and no circuit breaker.

## Assumptions (all ASSUMPTION unless stated)
1. Free-flow car speeds: optimistic for night NH travel and for loaded ambulances (A12). `eta.SPEED_FACTOR` (default 1.0) divides every minute value and is swept in the simulator.
2. Points sit on the eastbound carriageway, snapped by OSRM; westbound crashes and U-turn detours are not modelled.
3. Ambulance bases are 6 synthetic points about 25 km apart, 108 and NHAI mixed (A8). They are not real base locations.
4. Straight-line fallback: haversine x 1.3 detour at 60 km/h, both numbers chosen by the author, in `eta.DETOUR` and `eta.KMH`. Used for any pair not in the matrix; the result's `source` becomes `straightline` and the dashboard shows an ESTIMATE badge.
5. A crash location not on a crash point is snapped to the nearest point by straight-line distance.

## Fault flag
`POST /t3/demo/fault {"matrix_off": true}` exists only when `CRASHCARE_DEMO=1`. It makes `eta_matrix()` ignore the file, so every ETA is the straight-line estimate; `/t3/health` then reports `eta_source: straightline` and a `system.status` message is broadcast. `{"matrix_off": false}` restores it.
