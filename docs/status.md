# Status

## Day 1 – baseline check (11 Dec 2026)

Read-only check of the ClearPath baseline (tag `clearpath-baseline`); nothing in ClearPath was changed and nothing was run yet.

### Environment found
- Docker 29.4.2 and Compose v5.1.3 are installed, but the Docker Desktop engine was **not running** at check time.
- Host Python is 3.14 (default); 3.13, 3.12 and 3.10 are also installed. The Dockerfile pins 3.11 for torch/xgboost/psycopg2 wheels, so for plain Python use a 3.12 venv, not 3.14.
- `theme3/` exists and is empty. `docs/reviews/` exists.
- The detection pipeline repo (`../video-platform`) is **not cloned** yet.

### Start ClearPath locally (PowerShell)
```powershell
cd C:\Users\Ojas\crashcare
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
docker info                     # repeat until it prints server details, not a pipe error
docker compose up --build       # app + Postgres 16; first build downloads torch, takes a while
```
In a second PowerShell window:
```powershell
Invoke-RestMethod http://localhost:8000/health      # expect status=alive, db_backend=postgres
Invoke-RestMethod -Method Post http://localhost:8000/event -ContentType "application/json" -Body '{"corridor":"Mysore Road","event_cause":"vehicle_breakdown"}'
Invoke-RestMethod http://localhost:8000/incidents   # the incident above should be listed
Start-Process http://localhost:8000                 # dashboard: the LIVE feed should show the POST
```
- Port 8000 busy: `$env:HOST_PORT = "8090"; docker compose up --build` (then use 8090 above).
- Stop: `docker compose down` (keeps the Postgres volume); `docker compose down -v` wipes it.
- No-Docker fallback (SQLite): `py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; python main.py`.

### What theme3/ can reuse from ClearPath
| Piece | Where | Reuse | Notes |
|---|---|---|---|
| FastAPI app + CORS + lifespan | `main.py` | As-is | `app` is importable; theme3 routes can be attached without editing `main.py` (see integration options). |
| WebSocket fan-out | `AlertHub` / `hub` in `main.py`, `/ws/alerts` | Pattern as-is; **separate channel** | The shared `hub` also carries a 30 s Bengaluru corridor rotation (`kind=rotation`), so CrashCare events need their own hub instance and endpoint (e.g. `/ws/t3`) to avoid mixing streams. |
| DB connection layer | `db.py`: `_conn()`, `PH`, `_SERIAL`, `USE_PG`, `backend()` | As-is | Postgres when `DATABASE_URL` is set, SQLite (`clearpath.db`) otherwise. theme3 creates its **own tables** (e.g. `t3_` prefix); ClearPath's `live_incidents`/`feedback_log` schemas don't fit crash events. |
| Docker / Compose | `Dockerfile`, `docker-compose.yml` | As-is to start | An OSRM service will be added later as a new compose service (or an override file), not by editing the existing ones. |
| Dashboard | `index.html` | Patterns only | Single-file Leaflet + Chart.js page, hard-wired to ClearPath endpoints and centred on Bengaluru. Reuse its WebSocket client and Leaflet setup in a new `theme3/` page; don't rework the ClearPath page. |
| Routing | — | **Nothing to reuse** | ClearPath has no road-network routing. `corridor_routing.json` decides LSTM vs climatology per corridor; it is model routing, not map routing. OSRM is new work. |
| Detection | — | **Not in this repo** | `video-platform` must be cloned as a reference (see `docs/COMMANDS.md` step 0). |

### Do not touch (ClearPath baseline)
- Models and training: `models.py`, `data_processor.py`, `recommender.py`, `xgb_model.pkl`, `encoders.pkl`, `lstm_models/`, `model_metrics.json`, `corridor_routing.json`.
- Data and learned state: `data/Astram_event_data_anonymized.csv`, `processed_events.csv`, `hourly_corridor_counts.csv`, `resolution_stats.json`, `learning_state.json`.
- Congestion features: `events.py`, `learning.py`, and the existing endpoints (`/predict`, `/plan-event`, `/event`, `/optimize`, `/ws/alerts`, …).
- ClearPath tables `live_incidents` and `feedback_log`.
- `index.html`, `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `render.yaml`. Extend them by adding files instead of editing these.

### Integration options (for tech-lead-architect to decide)
1. **theme3 entry point imports ClearPath** (`theme3/app.py` does `from main import app`, adds a CrashCare router and hub, runs uvicorn). Zero edits to ClearPath, single process and port. Cost: it imports the ClearPath stack (torch, xgboost, pandas); the models themselves load lazily on first use. *Recommended:* the cleanest separation for judges, and the baseline stays byte-identical.
2. **One-line `app.include_router(...)` in `main.py`.** Simplest wiring, but it changes a baseline file.
3. **Separate CrashCare service** (own FastAPI app and container) that only reuses `db.py`. Cleanest boundary but more Docker work, and the CrashCare demo doesn't use the congestion features anyway.

### Next
- Ojas: run the commands above and note the result here (pass/fail, build time).
- Clone `video-platform` as the detection reference.
- Tech lead: pick an integration option and record it in `docs/decisions.md`.
