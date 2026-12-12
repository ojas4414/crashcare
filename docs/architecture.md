# CrashCare architecture and interface contracts

Owner: tech-lead-architect. Version 1, 2026-12-12 (Day 2). Status: proposed; Ojas to confirm. Contracts are frozen on Ojas's confirmation; after that, changes go through `docs/decisions.md`.
Labels as in `docs/problem.md`: SIMULATED, ASSUMPTION, DERIVED, MEASURED. Anything marked **(unsure)** needs a check before it is relied on.

## 1. Shape of the system

One small FastAPI service in `theme3/` (port 8100, so it can run beside ClearPath on 8000). It never imports ClearPath's `main.py`, so no torch or xgboost is needed. Detection is offline: it writes CrashEvent JSON files, and a replay script feeds them to the service as if they were live. The simulator imports the same `assign()` and ETA code as the service, so the dashboard and the SIMULATED report cannot disagree about the rule.

```
 ALERT SOURCES                      theme3 service (FastAPI, :8100)                        SCREENS
 camera clips                       ------------------------------------------------
   -> offline detector              incidents.py   state machine + T0..T_capable
   -> events/*.json                       |  operator confirms (human, always)
   -> replay.py ---POST /t3/events-->     v
 operator call entry --POST /t3/incidents--> assign.py: assign(incident, ambulances,
 [stub] NHAI/112 alert -same endpoint-->     hospitals, eta_matrix, params)  [pure]
                                          |        uses rules.py (section 2.3 rule)
                                          |        uses eta.py: eta_matrix(), route()
                                          |             precomputed JSON -> live OSRM -> straight line (flagged)
                                          v
                                    db.py (t3_* tables)   hub.py (fan-out, one hub per channel)
                                          |                    |
                                          |                    +--/ws/t3 -----------------> operator dashboard (static/index.html)
                                          |                    +--/ws/t3/hospital/{id} ---> hospital incoming-patient screen
                                          +--> handoff stub (JSON log + optional webhook; SIMULATED 108/112 integration)

 simulator/sim.py  --- imports assign() and eta.py directly (no HTTP, no DB, no WebSocket) ---
```

Critical path (Brooks: protect one coherent path): detect -> CrashEvent -> incident -> confirm -> assign -> route -> dashboard -> timeline. Everything else is secondary.

## 2. Reused from ClearPath (patterns, with disclosure) vs new

| Piece | Treatment | Notes |
|---|---|---|
| WebSocket fan-out (`AlertHub`, per-client queue) | Pattern, rewritten in `theme3/hub.py` | Separate hub instances per channel. ClearPath's `/ws/alerts` also carries a Bengaluru corridor rotation, so it is not shared. |
| DB layer (`db.py`: `_conn()`, `PH`, `_SERIAL`, `USE_PG`, `backend()`) | Pattern, mirrored in `theme3/db.py` | Postgres if `DATABASE_URL` starts with "postgres", else SQLite file `crashcare.db`. Own `t3_` tables. Not imported, so `theme3/` runs on its own. |
| Dashboard (`index.html`: Leaflet setup, WebSocket client) | Pattern only | New `theme3/static/index.html`. No edits to the ClearPath page. |
| Docker / Compose | Pattern | New `theme3/Dockerfile` (python slim, no torch) and `theme3/docker-compose.yml`. Existing files untouched. |
| `video-platform` detection | Reference only, offline | Not cloned yet. Its output is CrashEvent JSON. Origin, licence and commit hash to be recorded before reuse. |
| Everything else (events, incidents, assign, rules, ETA, routes, simulator, hospital screen, handoff stub) | New | |

The README disclosure section should list exactly this table.

## 3. Proposed `theme3/` layout

```
theme3/
  app.py              FastAPI app, routes, lifespan (loads seed data)
  contracts.py        validate_event(), validate_incident_input(), builders for dicts (no pydantic models)
  incidents.py        state machine, timestamp setting, M1/M2/M3 helpers
  assign.py           assign() (pure)
  rules.py            destination rule from problem.md 2.3 (pure; caps and margins in a params dict)
  eta.py              eta_matrix(), route(), straight-line fallback, OSRM client (urllib, 2 s timeout)
  hub.py              Hub class, one instance per channel
  db.py               connection layer + t3_ tables
  handoff.py          108/112 handoff stub (log + optional webhook)
  replay.py           feeds events/*.json to POST /t3/events at a speed factor
  data/
    eta_matrix.json   precomputed, shipped (built by geospatial-routing-engineer)
    routes_demo.json  cached route geometries for the demo incidents
    ambulances.csv    bases and units (synthetic until sourced; labelled)
    tier_overlay.csv  OPTIONAL hospital tier labels marked ASSUMPTION/synthetic (see open question 1)
    events/           CrashEvent JSON from offline detection, one file per clip
  static/index.html   operator dashboard; hospital.html for the hospital screen
  simulator/          sim.py, params.py, report.py (Day 5)
  scripts/            existing NH-65 data scripts (domain lead)
  Dockerfile, docker-compose.yml, requirements.txt
```

The hospital seed stays where it is: `data/hospitals_nh65.csv` (497 rows). Loaded read-only at startup; nothing in the service rewrites it. The `tier` column is authoritative; the service does not recompute it (single source: `theme3/scripts/nh65_build.py`).

IDs: crash points `P000`..`P149` (one per km, km 0 to 149 of the NH-65 segment); hospitals `H001`.. (as in the CSV); ambulance bases `B01`..; ambulances `A01`... Every location in the service is snapped to the nearest crash point, so every ETA lookup is a table lookup. (Decision: avoids live routing on the demo path. Cost: up to 0.5 km of error and eastbound-carriageway only, as in `README_nh65.md`.)

## 4. Interface contracts

All times are UTC ISO-8601 strings with "Z". All durations are minutes as floats. Python dicts with these keys; no type annotations in code. Unknown extra keys are ignored on input and kept out of output. `schema_version` is 1 on every top-level object.

### 4.1 CrashEvent (detector output; one JSON file or POST body)

| Field | Type | Notes |
|---|---|---|
| `schema_version` | int | 1 |
| `event_id` | string | Unique and stable (for example `cam07-clipA-000123`). Idempotency key: a repeat POST returns the existing incident with 200. |
| `camera_id` | string | |
| `rule` | string | Name of the detection rule; at most 2 values in v1 (defined by ml-cv-engineer). |
| `ts` | string | Frame timestamp of the detection. Used as the T0 estimate (`t0_basis` = "frame_timestamp"). |
| `detected_at` | string | When the pipeline emitted the event. `detected_at - ts` is pipeline latency L (MEASURED offline). |
| `lat`, `lon` | float | Camera position. |
| `point_id` | string or null | Crash point the camera maps to; the service snaps from lat/lon if null. |
| `confidence` | float | 0 to 1. |
| `severity_hint` | string | "UNKNOWN" or "P2" only. A camera can never send P1 or P3; the service rejects them with 422. |
| `snapshot_ref` | string or null | Relative path to a blurred, downscaled image. No raw video is stored. |
| `clip_ref` | string or null | Short clip the operator views in the control room, not stored by the service. In the demo it points at a shipped sample clip, flagged as a recording. **(unsure: licence of eval clips, see red-team section 7.)** |
| `source_clip` | string | Evaluation clip id, for traceability. |
| `replayed` | bool | True for every demo event. |

### 4.2 Incident

| Field | Notes |
|---|---|
| `incident_id` | "INC-" + counter or short uuid |
| `source` | "camera", "call" (108/112/1033 entered by the operator), "atms" (stub) |
| `source_ref` | `event_id` for camera, free text for call |
| `status` | state machine below |
| `level` | "P1", "P2", "P3", "UNKNOWN". Camera: UNKNOWN or P2 only. Call: any, set by the operator. UNKNOWN is handled as P2 by `rules.py`. |
| `level_set_by` | "camera", "operator" |
| `location` | `{point_id, km, lat, lon, label}` |
| `camera_id` | or null |
| `t0_basis` | "ground_truth" (simulation), "frame_timestamp" (camera), "operator_estimate" (call; the operator may type an estimate, else `t_report` is used and M1 is flagged "not measurable") |
| `ts` | `{t0, t_report, t_confirm, t_dispatch, t_scene, t_depart, t_hosp1, t_capable}`; each is a time or null |
| `triage` | null until `t_depart`, then "RED", "YELLOW", "GREEN" (crew re-triage, entered by the operator in the demo) |
| `immediate_threat` | bool; the section 2.3 override trigger (airway, uncontrolled bleeding, cardiac arrest) |
| `serious` | bool or null. **Ground truth, simulation only.** Never set in live use. |
| `ambulance_id` | or null |
| `assignment` | current Assignment (4.5) or null |
| `first_hospital_id`, `first_hospital_capable` | set at `t_hosp1` |
| `transfer` | `{needed, to_hospital_id}`; needed when the first hospital is not capable |
| `override_log` | list of `{at, by, field, from, to, reason}` (the reason is mandatory) |
| `reject_reason` | when REJECTED |
| `simulated_motion` | bool; true if the demo clock moved the ambulance, not a crew |
| `version` | int, +1 on each change (optimistic concurrency for two operators) |

**State machine** (timestamps in brackets are set on entry; all transitions append to `t3_timeline` with actor and time):

```
REPORTED [t_report] --confirm--> CONFIRMED [t_confirm] --accept assignment--> DISPATCHED [t_dispatch]
   |                                                                               | arrive at scene
   +--reject--> REJECTED (terminal)                                                 v
                                                                               ON_SCENE [t_scene]
                                                                                    | leave with patient (+ triage)
                                                                                    v
                                                                              TRANSPORTING [t_depart]
                                                                                    | arrive at first hospital
                                                                                    v
                                                          AT_HOSPITAL [t_hosp1; t_capable too if capable]
                                           capable --------------------> CLOSED
                                           not capable --> TRANSFER --arrive at capable--> AT_CAPABLE [t_capable] --> CLOSED
```

Rules: a camera incident cannot leave REPORTED except by an operator action (`confirm` or `reject`); no assignment is accepted before CONFIRMED. A call-entered incident is created already as REPORTED and the operator confirms it in the same screen (one click). `t_dispatch` is set when the operator accepts the assignment; the crew notification is the handoff stub (decision for A7; see section 9). Backwards transitions are not allowed; a mistake is fixed with a new `override_log` entry.

**Metric helpers** (in `incidents.py`, used by the simulator too): `m1 = t_dispatch - t0`, `m2 = t_capable - t0`, `m3 = t_hosp1 - t0`, each in minutes; M2 and M3 are reported for serious casualties only (`serious` true, simulation).

### 4.3 Ambulance

`{ambulance_id, base_id, name, lat, lon, point_id, kind ("108" or "NHAI"), state ("free" or "busy"), source ("synthetic" or a citation)}`. Only free/busy exists in v1 (decided). A busy ambulance is skipped by `assign()`; the simulator sets state, the dashboard shows it, nothing else changes it.

### 4.4 Hospital

One dict per CSV row, same column names as `data/hospitals_nh65.csv`: `id, osm_id, name, lat, lon, source, source_url, pmjay_empanelled, ed_24x7, surgeon_24x7, ortho_24x7, anaesthetist_24x7, ot_24x7, ct_24x7, blood, icu_ventilator, neurosurgery_24x7, t3_basics_24x7, tier, tier_basis, notes`. Capability fields are "yes", "no" or "unverified"; `blood` is "bank", "storage", "none" or "unverified"; `tier` is "T0", "T1", "T2", "T3" or "unverified".

Added by the loader (never stored in the CSV): `capable` = tier in (T1, T2); `designated` = `pmjay_empanelled == "yes"` (PM-RAHAT deems AB PM-JAY empanelled hospitals designated [E12]; only two values are known today, so this is mostly unknown); `point_id` snap; `tier_label` = "sourced" or "ASSUMPTION/synthetic" if the tier came from `tier_overlay.csv`. `unverified` is never selectable as capable and never as N (nearest T3+). In v1 T1 is treated as T2 (decided).

### 4.5 Assignment

```
{
 schema_version, incident_id, stage ("provisional" or "final"), status ("proposed", "accepted", "overridden"),
 ambulance: {ambulance_id, eta_to_scene_min},
 nearest:     {hospital_id, tier, eta_min, designated},      # N: nearest T3+ from the scene
 recommended: {hospital_id, tier, eta_min, designated},      # equals nearest when the rule says go to N
 eta_diff_min,            # recommended.eta_min - nearest.eta_min (C - N); 0 if the same hospital
 transfer_flag,           # true if the destination is below T2 (patient will need onward transfer)
 prealert_hospital_id,    # the capable hospital to pre-alert; null if none
 reason_code,             # "capable_within_caps", "cap_exceeded", "no_capable_found", "green_nearest", "life_threat_override", "designated_preferred", "mode_nearest"
 reason,                  # human-readable sentence the dashboard shows verbatim
 inputs: {level_used, triage, caps: {abs_min, extra_min}, margin_min, tier_required},
 eta_source,              # "precomputed", "osrm", "straightline"; straightline shows an ESTIMATE badge
 override: null or {by, at, field, from, to, reason}
}
```

The reason text is built from `inputs` only, for example "Nearest capable (T2) hospital is 14 min further than the nearest ED (T3), within the 20 min cap for P2/UNKNOWN; transfer avoided." Wording is a UX task; the contract is that it is a complete sentence with the numbers in it. Designation never crosses a tier and is only a tie-break inside the margin (problem.md 2.3).

### 4.6 Function signatures

```
eta_matrix(sources, targets)
    sources, targets: lists of {id, lat, lon}
    returns {"minutes": {source_id: {target_id: float}}, "source": "precomputed" | "osrm" | "straightline", "meta": {...}}
    Lookup order per pair: precomputed file by id, then live OSRM (only if OSRM_URL is set), then straight line.
    If any pair fell back, "source" is the weakest source used.

route(a, b)
    a, b: {id, lat, lon}
    returns {"minutes": float, "distance_km": float, "geometry": [[lat, lon], ...], "source": "cached" | "osrm" | "straightline"}
    Straight line is a 2-point geometry; the dashboard draws it dashed.

assign(incident, ambulances, hospitals, eta_matrix, params=None)
    incident: Incident (4.2); ambulances: list (4.3); hospitals: list (4.4); eta_matrix: result of eta_matrix()
    params (optional dict): {"mode": "capable" | "nearest", "caps": {"red": {"abs": 60, "extra": 30}, "yellow": {"abs": 60, "extra": 20}},
                             "margin": {"red": 10, "yellow": 15}, "triage": None | "RED" | "YELLOW" | "GREEN", "immediate_threat": False}
    returns Assignment (4.5)
    Pure: no I/O, no clock, no randomness, no mutation of its inputs. Same inputs, same output.
```

`mode` "nearest" returns the nearest hospital as the recommendation; it is the baseline arm of the simulator and the "nearest" column of the dashboard. `params` exists so the simulator can run the section 2.4 sweeps without a second implementation of the rule. Ambulance choice: nearest free ambulance by ETA to the scene (ties by id).

Level used: if `triage` is given (crew re-triage at `t_depart`), RED/YELLOW/GREEN is used (stage "final"); else the alert-time level maps P1 to RED, P2 and UNKNOWN to YELLOW, P3 to GREEN (stage "provisional"). Rule and numbers are those in problem.md 2.3 and are not restated here.

## 5. Channels and messages

Both channels are server-to-client only. Operator actions are REST calls. Envelope: `{"type", "seq", "ts", "payload"}`; `seq` is per-hub and increases by 1, so a client can detect a gap and call `GET /t3/snapshot`.

**`/ws/t3` (operators, control room, NHAI view).** No health data on this channel.
- `hello` (server info, `eta_source` mode, `tier_labels_synthetic` flag)
- `snapshot` (on connect: open incidents, ambulances)
- `incident.created`, `incident.updated` (full Incident; includes the `ts` timestamps)
- `assignment.proposed`, `assignment.updated` (accepted or overridden)
- `ambulance.updated`
- `prealert.status` (only `{incident_id, hospital_id, stage, sent_at}`; no clinical content)
- `system.status` (for example `eta_source` degraded to straightline, OSRM down)

**`/ws/t3/hospital/{hospital_id}?token=...` (receiving hospital only).**
- `prealert.stage1` (provisional: ETA, alert-time level, mechanism text, "possible capable-hospital transfer" flag)
- `prealert.stage2` (after crew re-triage: age band, sex, injuries, vitals; health data)
- `prealert.cancelled`
Every connect and every Stage-2 send is written to `t3_access_log`. Stage-2 content is never written to the general channel, the timeline or the handoff log. In the demo, Stage-2 values are typed by the operator from a scripted scenario and labelled SIMULATED. The token is a per-hospital static value from the seed (demo-grade; ASSUMPTION; real auth is out of scope and goes in the README limitations).

**REST (minimal):** `POST /t3/events` (CrashEvent), `POST /t3/incidents` (operator entry), `POST /t3/incidents/{id}/confirm`, `/reject`, `/assignment/accept`, `/assignment/override`, `/advance` (scene, depart with triage, hospital, capable), `GET /t3/snapshot`, `GET /t3/incidents`, `GET /t3/health`. Exact bodies are the backend's to finish from section 4.

## 6. ETA assumptions and OSRM fallback

- Precomputed matrix is free-flow OSRM car-profile minutes (as in `README_nh65.md`), from OSM snapshot 2026-12-11 or later. This is optimistic for night NH travel and ambulance speed is not modelled (A12). `eta.py` takes an `ambulance_speed_factor` (default 1.0; ASSUMPTION; swept in the simulator).
- Matrix content: sources = crash points (150) and ambulance bases; targets = hospitals (all CSV rows with `ed_24x7 != "no"`, geospatial engineer to confirm size) and crash points (base to scene). Directional, as OSRM answers. Includes `meta`: OSRM version, OSM snapshot date, profile, build date.
- Order of use: precomputed file first (deterministic, so demo and simulator agree), live OSRM only for ids not in the file and for route geometry, straight line last.
- Live OSRM is optional. It runs only if `OSRM_URL` is set, with a 2 s timeout and no retry on the request path. Public demo server is for building the matrix only, not for the demo.
- Straight-line fallback: haversine distance x 1.3 detour at 60 km/h. **Both numbers are my ASSUMPTION** (not sourced), kept in one constant and swept. Whenever it is used: `eta_source` = "straightline", the dashboard shows an ESTIMATE badge, `system.status` is broadcast, and the reason text says so. Cap checks on straight-line ETAs are advisory; the operator confirms anyway.
- Failure demo (stretch): kill OSRM, show the badge and that nothing else breaks. The default demo path never needs OSRM, so a clean ZIP run cannot fail on it.

## 7. Demo path: what is real and what is faked

| Day (date) | Real | Faked or stubbed (and labelled) |
|---|---|---|
| 2 (12 Dec) | Hospital CSV (497 rows), contracts, this document | Everything else |
| 3 (13 Dec) | App skeleton, `db.py`, `hub.py`, `POST /t3/events`, incident created, WebSocket to a plain page; first real CrashEvent files from the detector if ready | Events hand-written if detector is late (fallback decided in the red-team cut list); ETAs straight-line |
| 4 (14 Dec) **end-to-end skeleton** | Replay -> incident -> operator confirm -> `assign()` -> Assignment on map -> timeline timestamps, all through the real service and WebSocket | Hand-written events; straight-line ETAs; synthetic ambulances; tiers from `tier_overlay.csv`; simulated ambulance motion |
| 5 (15 Dec) | Precomputed ETA matrix shipped; full `rules.py` (caps, margins, override, designated tie-break); simulator v1 using `assign()` | Ambulance bases synthetic unless sourced; detector events real if ML delivered |
| 6 (16 Dec) | Dashboard decision screen (nearest vs recommended, ETA difference, reason, override log); hospital screen and pre-alert channel; M1-M3 timeline panel; simulator sweeps | Stage-2 data scripted; handoff is a stub |
| 7 (17 Dec) | Failure demo (OSRM down), clean-ZIP test, README, simulator report | 108/112 integration stays SIMULATED |
| 8 (18 Dec) | **Integration freeze at start of day**; video and deck on the frozen build | |
| 9 (19 Dec) | Submit; only fixes for blockers | |

Never faked silently: detection is replayed (flagged `replayed`), ambulance motion is simulated (flagged `simulated_motion`), tier labels from the overlay are flagged on the dashboard, 108/112 handoff is a stub. These flags must be visible in the video.

## 8. Simulator reuse

`simulator/sim.py` generates synthetic incidents (dicts of type 4.2 with `t0_basis` "ground_truth" and `serious` set), copies the ambulance list per run, and calls `assign()` with `params` per arm: baseline and detection-only use `mode="nearest"`; matching-only and full use `mode="capable"`. It reads travel times from the same `eta_matrix()` result (precomputed, so no network). It then applies the section 2.4 delays, scene time, stabilise-and-refer delay and transfer leg itself, fills `ts`, and computes M1-M3 with the helpers in `incidents.py`. Reporting delay, confirmation delay, coverage and recall are sampled in the simulator, not in `assign()`. Common random numbers: the simulator draws one set of random values per crash and reuses it across arms. The simulator never touches HTTP, the DB or the hub. Outputs are stamped SIMULATED.

## 9. Decisions made here and open questions

Cross-component choices are logged in `docs/decisions.md` (entry 2026-12-12). Short list: separate hub and port; dicts plus hand validation instead of pydantic models (so the code stays annotation-free); location snapping to km points; precomputed-first ETA; `assign()` pure with `params` and `mode`; `T_dispatch` = operator accepts the assignment (this is my answer to A7, to be confirmed by Ojas and the domain lead).

Open for Ojas:
1. **Hospital tiers in the demo.** `hospitals_nh65.csv` has 0 confirmed tiers, so `assign()` on the real file can never find a capable hospital. Options: (a) ship `tier_overlay.csv` with tiers marked ASSUMPTION/synthetic for about 8-10 hospitals and show a banner on every screen (recommended; keeps the demo and simulator running, honest if labelled); (b) wait for the phone audit (unlikely to finish by Day 5); (c) demo on the real file and show "no capable hospital known" (honest, but there is no matching to show). The domain lead should agree the wording.
2. **Validation without type annotations.** FastAPI's usual pydantic models need annotations. Recommended: accept dict bodies and validate in `contracts.py`. Alternative: allow pydantic models in `contracts.py` only.
3. **Manual incidents have no T0.** For calls, T0 is an operator estimate or absent, so M1 is only measurable in simulation. This is by design; confirm you are happy with it.
4. **Ambulance motion in the demo** is driven by a demo clock using matrix ETAs (flagged), with operator buttons to advance. Alternative: operator clicks only. Recommended: demo clock plus buttons.
5. **Freeze on Day 8** (role brief) while video and deck are also Day 8. Alternative: freeze end of Day 7. I recommend end of Day 7 if the schedule allows; it is your call.
6. **Map tiles need internet.** A clean-ZIP run offline would show a blank map. Option: draw the stretch polyline and points without tiles (recommended as fallback), tiles when online.

## 10. For backend-distributed-systems (details I did not decide)

- Table definitions for `t3_incidents` (JSON text plus indexed status and time), `t3_events`, `t3_assignments`, `t3_timeline` (append-only), `t3_ambulances`, `t3_access_log`, `t3_handoff`; SQLite and Postgres compatibility as in ClearPath's `db.py`.
- Idempotency and ordering: `event_id` uniqueness, `version` checks on transitions (409 on conflict), and whether two camera events near the same point and time (for example within 2 minutes; the number is unsure) merge into one incident.
- WebSocket details: heartbeat, slow-client queue limit (ClearPath's queues are unbounded), reconnect and `seq` gap recovery, per-hospital token check.
- Replay script behaviour: preserve original gaps scaled by a speed factor; re-run safe because of idempotency.
- The demo clock that moves ambulances: where it lives, how to pause it, how it marks `simulated_motion`.
- Snapshot retention job (24 h for unconfirmed or rejected; legal hold for confirmed) and what the access log records.
- Handoff stub payload and optional webhook; payload must carry no Stage-2 data.

## 11. For sre-reliability (details I did not decide)

- Failure-mode rows for: OSRM down or slow; precomputed matrix missing or stale; DB unavailable (SQLite locked); WebSocket client lag or disconnect; detector emits duplicates or a burst; operator absent (alert unconfirmed for N minutes, who is notified; threshold is unsure); hospital channel not connected when a pre-alert is sent; two operators acting on the same incident.
- SLOs for the demo build (for example confirm-to-assignment latency, event-to-dashboard latency) and how they are measured; no numbers are set yet.
- Health endpoint contents (`/t3/health`): DB backend, ETA source mode, hub client counts, last event time, tier-overlay flag.
- Clean-ZIP checklist: Python 3.12 venv install from `theme3/requirements.txt`, Docker path, offline behaviour including map tiles, start-up time.
- One failure demo to script (OSRM down -> ESTIMATE badge) and what is shown in the video.
