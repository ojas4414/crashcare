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
| FastAPI app + CORS + lifespan | `main.py` | Patterns only | `theme3/` has its own app; it does not import `main.py`, which would pull in torch/xgboost. |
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

### Integration: option 3 (decided by Ojas, 2026-12-11; see `docs/decisions.md`)
CrashCare is a separate lightweight service in `theme3/`, with no torch/xgboost needed to run the demo. It reuses ClearPath's dashboard and WebSocket code, with disclosure. Detection runs offline on recorded clips and its outputs ship as JSON.
Not chosen: (1) `theme3/app.py` importing ClearPath's app; (2) an `include_router` line in `main.py`.

### Next
- Ojas: run the commands above and note the result here (pass/fail, build time).
- Clone `video-platform` as the detection reference.
- Tech lead: design `theme3/` as a separate service (option 3) in `docs/architecture.md`.
- Domain lead (Day 2): pick the NH-65 segment, build `data/hospitals_nh65.csv` and the "nearest ED not capable" fact (`docs/COMMANDS.md` 2.1b).
- 2026-12-12 tech-lead-architect: wrote the architecture and interface contracts (docs/architecture.md); confirmed by Ojas
- 2026-12-12 road-safety-domain-lead: drafted tier-overlay banner wording and overlay rules (docs/problem.md 2.6)
- 2026-12-12 trauma-ems-clinician: approved the banner with changes (stronger wording, "assumed Tn" labels, 9 hospitals) (docs/problem.md 2.6)
- 2026-12-12 main: created data/hospital_tier_overlay.csv (9 assumed tiers) and docs/eval-clips.md (no clips yet)
- 2026-12-12 backend-distributed-systems: wrote docs/architecture-backend.md covering tables, idempotency and merge rule, versions and ambulance contention, WebSocket details, replay and demo clock, retention and handoff stub (docs/architecture-backend.md)
- 2026-12-12 sre-reliability: wrote failure-mode table (15 rows), 11 demo SLO gates, /t3/health contents, clean-ZIP checklist, the OSRM-down failure demo script (needs a fault-injection switch) and non-goals (docs/failure-modes.md)
- 2026-12-12 red-team-judge: Day 2 architecture review of architecture.md, architecture-backend.md and failure-modes.md; score 64/100 (Day 1: 53), top fixes: overlay-robust counterfactual and p-based sim report, scope cut list for the Day 7 freeze, demo budget with 10 to 15 s failure cut-in (docs/reviews/day2-architecture.md)
- 2026-12-12 trauma-ems-clinician: ruled on operator-channel clinical content (alert level and incident-level crew priority allowed, stabilise_first boolean, enumerated override codes, serious ground-truth only) and set Stage-1-only pre-alert with Stage-2 as future work (docs/problem.md)
- 2026-12-12 tech-lead-architect: architecture.md v1.1 (confirmed): Amendments section resolving Day 2 review items 3.2-3.14, ten cuts applied (6 tables), compare_destinations() contract, superseded rules in the backend and failure-modes files listed (docs/architecture.md)
- 2026-12-12 main: logged the Day 2 cuts, added check_clips.py and check_firewall.py, rewrote the Day 3-7 plan (docs/COMMANDS.md)
- 2026-12-12 road-safety-domain-lead: Day 2 follow-up edits to problem.md: T_dispatch = operator accepts; Nakrekal ED unknown; simulator reports gain vs p and 3 overlay scenarios (no single headline); A19 added; Stage-1-only pre-alert; Day 3 clip conditional on S3/recall; firewall scripts named (docs/problem.md)
- 2026-12-13 tech-lead-architect: renamed triage/immediate_threat to crew_priority/stabilise_first in architecture.md 4.2/4.5/4.6, removed serious, Stage-2 and t3_access_log from sections 1-11, noted in Amendments (docs/architecture.md)
- 2026-12-13 road-safety-domain-lead: wrote the Unstop idea document covering the 8 required points, with the hospital-gap statement worded as "capability is unpublished", all impact numbers SIMULATED or ASSUMPTION, and no cost figures (docs/idea-doc.md)
- 2026-12-13 red-team-judge: reviewed the Unstop idea document against the marking table, problem.md evidence and the firewall rules; 43/70 showable (docs/reviews/day3-idea-doc.md)
- 2026-12-13 road-safety-domain-lead: revised docs/idea-doc.md after the Day 3 red-team review (formulas without numbers, prior-work and privacy paragraphs, "could not find" wording, 16-entry source list, cut to about 1,550 words) (docs/idea-doc.md)
- 2026-12-13 backend-distributed-systems: built the theme3 core service skeleton (contracts, SQLite 6 tables, state machine with idempotent transitions and M1/M2/M3 timestamps, two-channel hub, replay and reset); 26 tests pass (theme3/)
- 2026-12-13 ml-cv-engineer: detection v0 built (yolo26n + IoU tracker + 2 rules, offline, CrashEvent JSON); on 2 synthetic clips the detector found 0 vehicles, rules ran only on ground-truth boxes (1 event, P2); no recall or false-alarm claim; recommend replayed JSON only (theme3/detection/, docs/eval-clips.md)
- 2026-12-13 main (Day 4): decisions applied (replayed JSON only, S3 removed, synthetic flag, AGPL notes, ZIP builder); ETA matrix (159 nodes, 25,122 pairs incl. hospital-to-hospital, OSRM demo server, free-flow) with `matrix_off` fault; `rules.py` (`assign()`, `choose_destination()`, `compare_destinations()`); end-to-end skeleton (docs/eta-assumptions.md, theme3/tests/test_e2e.py)
- 2026-12-13 end-to-end skeleton, real vs faked. REAL: replayed CrashEvent JSON -> idempotent ingest and merge -> incident -> operator confirm -> `assign()` on the precomputed matrix -> `assignment.proposed` over `/ws/t3` -> accept (ambulance claim, handoff stub row) -> advance -> timeline rows -> `prealert.stage1` on the target hospital channel. FAKED: events come from the synthetic clip's ground-truth boxes (`synthetic: true`); ambulance motion is `sim_minutes` from the caller; crew priority is entered by hand; the handoff is a stub marked simulated; hospital tiers are assumed (9 hospitals); ambulance bases are synthetic. NOT BUILT: dashboard UI, override endpoint, `route()` geometry, simulator.
- 2026-12-13 main (Day 5): route() with cached geometry, override endpoint, simulator and report (docs/impact/report.md), firewall extended; clinician and red-team mid-build reviews (red-team score 55/100 before fixes) saved in docs/reviews/day5-midbuild.md; code and wording fixes applied, open items in docs/decisions.md
- 2026-12-13 main + control-room-ux (Day 6): operator decision screen and hospital Stage-1 screen (theme3/static, no CDN, tile-free SVG map), proposal/route/ui-config endpoints, two demo cases; simulator report extended (four-arm split, cap/margin/D sweeps); GREEN designation preference dropped; E28 dropped; 89 tests pass; UI not browser-tested interactively (docs/ui-notes.md)

## Day 7 (2026-12-15)
- Fault-injection demo button added; feature freeze from now (bug fixes, red-team fixes, docs only).
- Final red-team review saved (docs/reviews/day7-final.md, 62/100); fixes 1-3 and the four smaller items applied: demo script (250 words), idea-doc results/scalability/cost, Unstop rules in problem.md section 10, README credits and AI assistance, idea-doc.pdf (3 pages).
- build_zip.py now fails while VIDEO_LINK or DECK_LINK is in README.md.
