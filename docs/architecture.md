# CrashCare architecture and interface contracts

Owner: tech-lead-architect. Version 1.1, 2026-12-12 (Day 2). Status: confirmed by Ojas 2026-12-12; v1.1 adds the Amendments section at the end (resolves `docs/reviews/day2-architecture.md` items 3.2 to 3.14 with the approved "Day 2 review cuts and fixes"). Where an amendment conflicts with sections 1 to 11, the amendment wins. Contracts are frozen; changes go through `docs/decisions.md`.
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
    (hospital_tier_overlay.csv lives in the repo-level data/ folder; see Amendment 3.9)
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
| `crew_priority` | null until `t_depart`, then "RED", "YELLOW", "GREEN"; one value per incident, set by the operator from the crew's report (no criteria, counts or injury detail) |
| `stabilise_first` | bool; ticked by the operator (the section 2.3 override trigger); which threat is never recorded or broadcast |
| `ambulance_id` | or null |
| `assignment` | current Assignment (4.5) or null |
| `first_hospital_id`, `first_hospital_capable` | set at `t_hosp1` |
| `transfer` | `{needed, to_hospital_id}`; needed when the first hospital is not capable |
| `override_log` | list of `{at, by, field, from, to, reason}` (`reason` is mandatory and is one of five codes: `CREW_REQUEST_STABILISE_FIRST`, `ROAD_BLOCKED_OR_ETA_WRONG`, `HOSPITAL_CALLED_NOT_ACCEPTING`, `LOCAL_PROTOCOL`, `OTHER`; no free text) |
| `reject_reason` | when REJECTED |
| `simulated_motion` | bool; true if the demo clock moved the ambulance, not a crew |
| `version` | int, +1 on each change (optimistic concurrency for two operators) |

**State machine** (timestamps in brackets are set on entry; all transitions append to `t3_timeline` with actor and time):

```
REPORTED [t_report] --confirm--> CONFIRMED [t_confirm] --accept assignment--> DISPATCHED [t_dispatch]
   |                                                                               | arrive at scene
   +--reject--> REJECTED (terminal)                                                 v
                                                                               ON_SCENE [t_scene]
                                                                                    | leave with patient (+ crew_priority)
                                                                                    v
                                                                              TRANSPORTING [t_depart]
                                                                                    | arrive at first hospital
                                                                                    v
                                                          AT_HOSPITAL [t_hosp1; t_capable too if capable]
                                           capable --------------------> CLOSED
                                           not capable --> TRANSFER --arrive at capable--> AT_CAPABLE [t_capable] --> CLOSED
```

Rules: a camera incident cannot leave REPORTED except by an operator action (`confirm` or `reject`); no assignment is accepted before CONFIRMED. A call-entered incident is created already as REPORTED and the operator confirms it in the same screen (one click). `t_dispatch` is set when the operator accepts the assignment; the crew notification is the handoff stub (decision for A7; see section 9). Backwards transitions are not allowed; a mistake is fixed with a new `override_log` entry.

**Metric helpers** (in `incidents.py`, used by the simulator too): `m1 = t_dispatch - t0`, `m2 = t_capable - t0`, `m3 = t_hosp1 - t0`, each in minutes; M2 and M3 are reported for serious casualties only; "serious" is simulation ground truth held by the simulator, not a field of the Incident.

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
 inputs: {level_used, crew_priority, stabilise_first, caps: {abs_min, extra_min}, margin_min, tier_required},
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
                             "margin": {"red": 10, "yellow": 15}, "crew_priority": None | "RED" | "YELLOW" | "GREEN", "stabilise_first": False}
    returns Assignment (4.5)
    Pure: no I/O, no clock, no randomness, no mutation of its inputs. Same inputs, same output.
```

`mode` "nearest" returns the nearest hospital as the recommendation; it is the baseline arm of the simulator and the "nearest" column of the dashboard. `params` exists so the simulator can run the section 2.4 sweeps without a second implementation of the rule. Ambulance choice: nearest free ambulance by ETA to the scene (ties by id).

Level used: if `crew_priority` is given (set by the operator at `t_depart`), RED/YELLOW/GREEN is used (stage "final"); else the alert-time level maps P1 to RED, P2 and UNKNOWN to YELLOW, P3 to GREEN (stage "provisional"). Rule and numbers are those in problem.md 2.3 and are not restated here.

## 5. Channels and messages

Both channels are server-to-client only. Operator actions are REST calls. Envelope: `{"type", "seq", "ts", "payload"}`; `seq` is per-hub and increases by 1, so a client can detect a gap and call `GET /t3/snapshot`.

**`/ws/t3` (operators, control room, NHAI view).** No patient-level clinical detail on this channel.
- `hello` (server info, `eta_source` mode, `tier_labels_synthetic` flag)
- `snapshot` (on connect: open incidents, ambulances)
- `incident.created`, `incident.updated` (full Incident; includes the `ts` timestamps)
- `assignment.proposed`, `assignment.updated` (accepted or overridden)
- `ambulance.updated`
- `prealert.status` (only `{incident_id, hospital_id, stage, sent_at}`; no clinical content)
- `system.status` (for example `eta_source` degraded to straightline, OSRM down)

**`/ws/t3/hospital/{hospital_id}?token=...` (receiving hospital only).**
- `prealert.stage1` (contents per Amendment 3.6: ETA, alert level or `crew_priority`, mechanism flags, `transfer_flag`; no free text, no snapshot)
- `prealert.cancelled`
There is no Stage-2 channel and no access log in v1 (Amendments, cut 2). The token is a per-hospital static value from the seed and a typo guard, not authentication (demo-grade; ASSUMPTION; goes in the README limitations).

**REST (minimal):** `POST /t3/events` (CrashEvent), `POST /t3/incidents` (operator entry), `POST /t3/incidents/{id}/confirm`, `/reject`, `/assignment/accept`, `/assignment/override`, `/advance` (scene, depart with `crew_priority`, hospital, capable), `GET /t3/snapshot` (operator state only), `GET /t3/incidents`, `GET /t3/incidents/{id}`, `GET /t3/health`; demo-only endpoints per Amendment 3.7. Exact bodies are the backend's to finish from section 4.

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
| 6 (16 Dec) | Dashboard decision screen (nearest vs recommended, ETA difference, reason, override log); hospital screen and pre-alert channel; M1-M3 timeline panel; simulator sweeps | Handoff is a stub; no Stage-2 |
| 7 (17 Dec) | Failure demo (OSRM down), clean-ZIP test, README, simulator report | 108/112 integration stays SIMULATED |
| 8 (18 Dec) | **Integration freeze at start of day**; video and deck on the frozen build | |
| 9 (19 Dec) | Submit; only fixes for blockers | |

Never faked silently: detection is replayed (flagged `replayed`), ambulance motion is simulated (flagged `simulated_motion`), tier labels from the overlay are flagged on the dashboard, 108/112 handoff is a stub. These flags must be visible in the video.

## 8. Simulator reuse

`simulator/sim.py` generates synthetic incidents (dicts of type 4.2 with `t0_basis` "ground_truth"; the simulator keeps its own "serious" ground truth beside each incident, never inside the Incident), copies the ambulance list per run, and calls `assign()` with `params` per arm: baseline and detection-only use `mode="nearest"`; matching-only and full use `mode="capable"`. It reads travel times from the same `eta_matrix()` result (precomputed, so no network). It then applies the section 2.4 delays, scene time, stabilise-and-refer delay and transfer leg itself, fills `ts`, and computes M1-M3 with the helpers in `incidents.py`. Reporting delay, confirmation delay, coverage and recall are sampled in the simulator, not in `assign()`. Common random numbers: the simulator draws one set of random values per crash and reuses it across arms. The simulator never touches HTTP, the DB or the hub. Outputs are stamped SIMULATED.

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

- Table definitions for `t3_incidents` (JSON text plus indexed status and time), `t3_events`, `t3_assignments`, `t3_timeline` (append-only), `t3_ambulances`, `t3_handoff` (6 tables); SQLite only.
- Idempotency and ordering: `event_id` uniqueness, `version` checks on transitions (409 on conflict), and whether two camera events near the same point and time (for example within 2 minutes; the number is unsure) merge into one incident.
- WebSocket details: heartbeat, slow-client queue limit (ClearPath's queues are unbounded), reconnect and `seq` gap recovery, per-hospital token check.
- Replay script behaviour: preserve original gaps scaled by a speed factor; re-run safe because of idempotency.
- The demo clock that moves ambulances: where it lives, how to pause it, how it marks `simulated_motion`.
- Snapshot purge function (24 h for unconfirmed or rejected; confirmed per Amendment A-8, 5.1).
- Handoff stub payload (one `t3_handoff` row, `simulated: true`, whitelist); payload must carry no clinical data and no `serious`.

## 11. For sre-reliability (details I did not decide)

- Failure-mode rows for: OSRM down or slow; precomputed matrix missing or stale; DB unavailable (SQLite locked); WebSocket client lag or disconnect; detector emits duplicates or a burst; operator absent (alert unconfirmed for N minutes, who is notified; threshold is unsure); hospital channel not connected when a pre-alert is sent; two operators acting on the same incident.
- SLOs for the demo build (for example confirm-to-assignment latency, event-to-dashboard latency) and how they are measured; no numbers are set yet.
- Health endpoint contents (`/t3/health`): DB backend, ETA source mode, hub client counts, last event time, tier-overlay flag.
- Clean-ZIP checklist: Python 3.12 venv install from `theme3/requirements.txt`, Docker path, offline behaviour including map tiles, start-up time.
- One failure demo to script (OSRM down -> ESTIMATE badge) and what is shown in the video.

## Amendments (v1.1, 2026-12-12)

Source: the red-team Day 2 review (`docs/reviews/day2-architecture.md`, items 3.2 to 3.14) and Ojas's approved cuts and fixes of 2026-12-12. This section is the single merged list; nobody needs to reconcile the three architecture files by hand. Item numbers below are the review's. Sections 4.2, 4.5, 4.6 were updated in place on 2026-12-13 to these names (`crew_priority`, `stabilise_first`, no `serious`, enumerated override reasons). Review item 3.1 (T_dispatch wording in problem.md) is the domain lead's edit; A-9 here already states the rule.

### Cuts adopted (ten, from review section 2)
1. SQLite only; no Postgres, no `USE_PG` path in `theme3/db.py`. Docker is "supported" only if it passes the clean-ZIP Docker item; otherwise the README says "untested".
2. No Stage-2 channel and no `t3_access_log`. The hospital gets a Stage-1 pre-alert only (contents in 3.6: no free text, no snapshot).
3. No circuit breaker, no live OSRM client. ETA = precomputed matrix, then flagged straight line. One fault flag, `matrix_off`, behind `CRASHCARE_DEMO=1`.
4. No server `demo_clock.py`. A client auto-advance button calls the same `advance` endpoint on a timer.
5. No `t3_replay_runs`, no `X-Replay-Run`, no `--run` resume. `event_id` idempotency stays; retakes use `POST /t3/demo/reset`.
6. No `t3_snapshots`. Snapshot purge is one small function (age, and "incident confirmed" read from the incident doc).
7. Handoff stub is one `t3_handoff` row with `simulated: true`; payload whitelist and its leak test kept; no retries, no webhook backoff.
8. `/t3/health` reduced to about 5 fields; the health strip to 3 chips (ETA SOURCE, TIERS: ASSUMED, LIVE/STALE).
9. Three SLO gates: S-1, S-2, S-6.
10. Idempotent transitions and the conditional ambulance claim stay; the 409 re-render UI, the `conflict` timeline kind and `already_applied` UI are skipped.

**Tables, recounted: 6** (`t3_events`, `t3_incidents`, `t3_timeline`, `t3_assignments`, `t3_ambulances`, `t3_handoff`). Removed from the 9: `t3_access_log`, `t3_snapshots`, `t3_replay_runs`. Hospitals still have no table.

### A-1 Resolutions by review item

**3.2 Failure demo and fault endpoint.** Section 6's last bullet ("kill OSRM") is replaced: the failure demo is `POST /t3/demo/fault {"matrix_off": true}` (only when `CRASHCARE_DEMO=1`). It makes `eta.py` skip the precomputed file, fall to straight line, show the ESTIMATE badge and the reason-text line "bypass decision made on estimated ETAs", and broadcast `system.status`. The video says "fault injected". There is no OSRM-down variant in v1 and no `osrm_off` flag.

**3.3 Failure demo length.** In the video the failure demo is a 10 to 15 s cut-in. The full script stays in the README. problem.md section 3 keeps it as a stretch item; this is recorded in `docs/decisions.md`.

**3.4 Triage colour, immediate_threat, `serious` (clinician ruling final; problem.md 2.3 and Q9).**
- Incident `triage` is renamed `crew_priority`: RED/YELLOW/GREEN or null, one value per incident (never per patient), set by the operator at `t_depart` from the crew's report; no criteria, counts or injury detail. `immediate_threat` is replaced by `stabilise_first` (bool) that the operator ticks; which threat is never recorded or broadcast. `assign()` params: `"triage"` becomes `"crew_priority"`, `"immediate_threat"` becomes `"stabilise_first"`.
- Assignment `inputs.triage` becomes `inputs.crew_priority`; `inputs.immediate_threat` becomes `inputs.stabilise_first`. The Assignment `reason` text may use only alert level, `crew_priority` and `stabilise_first` (plus ETAs and tiers).
- `level` (P1/P2/P3/UNKNOWN) stays as the alert-time level; `rules.py` maps P1 to RED, P2 and UNKNOWN to YELLOW, P3 to GREEN until `crew_priority` is set.
- Override reasons are enumerated codes only: `CREW_REQUEST_STABILISE_FIRST`, `ROAD_BLOCKED_OR_ETA_WRONG`, `HOSPITAL_CALLED_NOT_ACCEPTING`, `LOCAL_PROTOCOL`, `OTHER`. `override_log.reason` holds one of these; no free text. The call-entered location `label` stays free text, length-limited, with form text "place or landmark only". Mechanism is flags only (vehicle types, two-wheeler/pedestrian/cyclist, rollover, fire, ejection, entrapment, heavy vehicle); no free-text mechanism.
- `serious` is simulation ground truth only. It is removed from the Incident contract and never appears in any broadcast, stored incident, timeline row or handoff payload. A test fails if `serious` appears in any payload built from a live incident.
- Channel rule (section 5) is reworded from "no health data on this channel" to "no patient-level clinical detail".

**3.5 Clips.** `clip_ref` (4.1) may point only at `own` or `synthetic` clips in `docs/eval-clips.md`. Demo and video show only those. `confirmed` in the register means the licence allows redistribution (not just evaluation use). `theme3/scripts/check_clips.py` fails if any media file in the ZIP, any `source_clip` in `events/*.json`, or any `clip_ref` is unregistered, `unverified`, or outside `own`/`synthetic`/`confirmed`-with-redistribution; it runs in the clean-ZIP checklist. Screenshots, video and deck are a manual line signed off on Day 8. README says plainly that the demo ships clips and a product would not store them.

**3.6 `prealert.status` and Stage-1 content.** Contract is `{incident_id, hospital_id, stage: 1, sent_at, delivered_to}`; `delivered_to` is the count of connected hospital clients at send time, and 0 shows "hospital screen not connected: telephone the hospital" (simulated). Stage-1 (`prealert.stage1`) contains only: incident id, location, estimated T0 and T_report, mechanism flags, casualty count, alert level (which may become `crew_priority` at T_depart), ambulance call sign, ETA to scene then, after T_depart, ETA to that hospital, and `transfer_flag`. No snapshot in v1. A hospital screen that connects late is sent its current pre-alerts over the WebSocket itself.

**3.7 Endpoint list (replaces the REST line in section 5).** Contract: `POST /t3/events`, `POST /t3/incidents`, `POST /t3/incidents/{id}/confirm`, `/reject`, `/assignment/accept`, `/assignment/override`, `/advance`, `GET /t3/snapshot`, `GET /t3/incidents`, `GET /t3/incidents/{id}`, `GET /t3/health`. Demo-only (`CRASHCARE_DEMO=1`): `POST /t3/demo/reset`, `POST /t3/demo/fault`. Not built in v1: the hospital snapshot endpoint, the `GET /t3/snapshots/{ref}` image endpoint, `/t3/demo/clock`. The server binds to 127.0.0.1 by default.

**3.8 Mislabel.** failure-modes S-4 "SOURCED" is relabelled ASSUMPTION (the 2 s is a design constant). With the live OSRM client cut, S-4 and the 2 s timeout no longer apply to the build.

**3.9 Overlay path, mapping, matrix size.**
- Path is `data/hospital_tier_overlay.csv` (not `theme3/data/tier_overlay.csv`; section 3 and the layout are corrected). Columns: `hospital_id, name, assumed_tier, assumed_ed_24x7, assumed_designated, basis, status`. 9 rows.
- Loader mapping, in memory only; the real file is never rewritten: `tier` <- `assumed_tier`; `ed_24x7` <- `assumed_ed_24x7`; the designation flag (4.4 `designated`) <- `assumed_designated` (`unknown` stays unknown); `tier_label` = "ASSUMED" (shown as "assumed Tn"); `basis` is shown as given. `capable` = tier in (T1, T2) after the overlay. `Nakrekal` H424 now has `assumed_ed_24x7 = unknown`, so it is not selectable as N (4.4 rule: unverified or unknown is never N or C); the demo's nearest non-capable ED comes from the other T3 rows.
- Matrix target set (section 6) = overlay hospitals plus any hospital with a sourced `ed_24x7 = yes`; not all 497 rows. 4.4's `tier_label` values "sourced" / "ASSUMPTION/synthetic" become "sourced" / "ASSUMED".

**3.10 Hospital-to-hospital ETAs.** Section 6 matrix sources now also include hospitals (same set as the targets), so the transfer leg N to C is a lookup. Sources = crash points + ambulance bases + hospitals; targets = hospitals + crash points. The Day 5 matrix check includes "every N-to-C pair present".

**3.11 Replay merge-window sentence (replaces backend 2.2 item 3 text).** "The event `ts` is within W of the incident's `last_event_ts`. Replay divides the gaps between events by the speed factor, so the server divides W by the same factor (`X-Replay-Speed`); two events that merge at speed 1 therefore merge at any speed." (The old "frame time, not arrival time, so replay speed does not matter" is true only because of that division.) `X-Replay-Speed` stays; `X-Replay-Run` is gone.

**3.12 This list.** The header status is now confirmed + v1.1. Everything the review asked for is in this section: `superseded` Assignment status (kept, backend 2), endpoints (3.7), `delivered_to` (3.6), `ts` meaning under the demo timer (A-5), tables and layout (A-3), health fields (A-6), overlay path and mapping (3.9), crew_priority and stabilise_first on the operator channel (3.4).

**3.13 Reuse wording (replaces section 2's table note and the README rule).** `theme3/hub.py` and `theme3/db.py` are written fresh using ClearPath's patterns; no line is imported. If any line is copied, the README disclosure table must say "copied and adapted from ClearPath `<file>`, commit `<hash>`" for it, and the table lists exactly what is copied and what is rewritten. The phrase "reuses ClearPath's dashboard and WebSocket code" (status.md, decisions.md) is therefore true only to the extent that table says so; the README table is the authority.

**3.14 Busy timeout.** SQLite busy timeout is 2 s (ASSUMPTION), replacing backend B-1's 5 s. Keep the test that no healthy client disconnects during a DB stall.

### A-2 Shared counterfactual function (review Fix 1, section 6)
`rules.py` gains one pure function, no I/O, no clock, no randomness:
```
compare_destinations(incident, scene_point_id, hospitals, eta_matrix, params)
    returns {"nearest": {hospital_id, m2_min, m3_min},
             "direct":  {hospital_id, m2_min, m3_min},
             "gain_m2_min", "cost_m3_min", "reason_code"}
```
- "nearest then transfer": go to N (nearest T3+); if N is not capable, add handover, stabilise-and-refer delay (A11) and the N-to-C leg from the hospital-sourced ETAs (3.10). "direct": go to the destination `assign()` recommends (C, or N when the rule says go to N).
- Delays come from problem.md 2.4 and are passed in `params` (scene time, handover, stabilise-and-refer, call handling to dispatch); none is hard-coded. M2 and M3 are minutes from T0 (so reporting and dispatch delay are inputs in `params` too, defaulting to the incident's own `ts` when present).
- Callers: the dashboard decision screen (shows M3 next to M2, always) and `simulator/sim.py`. The simulator does not apply transfer arithmetic itself. This makes "the dashboard and the report cannot disagree" true for the minutes, not only the destination.
- `assign()` split (or memoised): `choose_destination(scene_point_id, level, params)` depends only on scene point (150 values) and level; `choose_ambulance(...)` depends on state. `assign()` calls both. The simulator memoises the destination part. Purity makes this safe; behaviour of `assign()` is unchanged.
- The alert level for phone-reported crashes (P1/P2/P3 share) is a simulator parameter (ASSUMPTION, swept), as problem.md 2.4's table lacks it; the domain lead adds it there.
- Simulator report: shows the M2 gain as a function of p (share of serious casualties whose nearest ED is not capable) and of three overlay scenarios (shipped 5 T2 / 4 T3, all nearest-ED capable, pessimistic); prints the overlay file hash, break-even D and break-even p, and "tiers chosen by the project team (assumed, for the demo), 9 hospitals, not a finding"; every table is stamped "SIMULATED, assumed tiers (9 hospitals), p = x". It never prints a single headline gain; README wording is "if p is x, the simulated gain is y; p on NH-65 is unpublished". Report is byte-deterministic apart from the stamp and refuses to print if any ETA pair fell back (failure-modes F2 check kept).

### A-3 Layout changes (section 3)
Removed from the layout: `data/tier_overlay.csv`, any `demo_clock.py`, Postgres branches in `db.py`, `OSRM client` in `eta.py`. Added: `scripts/check_clips.py`, `retention.py` with the purge function (about 20 to 30 lines, tested with `RETENTION_HOURS` at one minute), `compare_destinations()` in `rules.py`. `eta.py` is now: matrix lookup, straight-line fallback, `route()` from cached geometry. IDs and snapping unchanged; the "up to 0.5 km of snapping error" is **DERIVED** (half of the 1 km point spacing), not measured.

### A-4 Channels after the cuts (replaces section 5 text where it differs)
- `/ws/t3` (operators): `hello`, `snapshot`, `incident.created`, `incident.updated`, `assignment.proposed`, `assignment.updated`, `ambulance.updated`, `prealert.status`, `system.status`. No patient-level clinical detail. Incidents carry `level` and `crew_priority`, never `serious`.
- `/ws/t3/hospital/{hospital_id}?token=...`: `prealert.stage1` and `prealert.cancelled` only. Stage-2 is future work: no channel, no stage-2 message types, no `stage2_*` log kinds. The token is a typo guard, not authentication; README says "no authentication in v1" and never "secured" or "access-controlled". There is no free text in Stage-1 (mechanism is flags only).
- Server-to-client only; operator actions are REST.

### A-5 Demo timer and `ts`
No server clock. The dashboard's auto-advance button calls `POST /t3/incidents/{id}/advance` on a timer using matrix ETAs; operator buttons call the same endpoint. `advance` accepts `sim_minutes`; while it is used, `ts` carries **incident time** (labelled SIMULATED next to every duration computed from `ts`, in the video too). `simulated_motion` stays true. The live M1 in the demo is "demo timing, replayed" and never appears on a slide next to simulator output.

### A-6 Health, strip, SLOs
`/t3/health` fields (about 5): `status` ("ok" or "degraded" with reasons), `db_ok`, `eta_source`, `tiers_assumed` (overlay loaded), `last_event_at`. Strip chips: ETA SOURCE, TIERS: ASSUMED, LIVE/STALE. SLO gates: S-1 (event to screen), S-2 (confirm to proposal), S-6 (30 s DB outage: 0 events lost or duplicated), measured with n stated; none is a claim in the README or deck except as "measured on n = x replayed events on one laptop".

### A-7 Demo content (video and decision screen)
- The decision screen shows nearest vs recommended **and** M2 and M3 for both (from `compare_destinations`), with the banner, ETA source and `replayed` flags.
- The demo includes two incidents: one where the rule says go to the capable hospital, and one where it says "cap exceeded, go to nearest, flag transfer, pre-alert the capable hospital".
- Video budget: 20 s problem, 70 s solution (replay and confirm 15 s, decision screen with two timelines and banner 35 s, pre-alert and shared timeline 10 s, failure cut-in 10 to 15 s), 30 s impact (SIMULATED table with p).
- `T_dispatch` = the operator accepts the assignment. The handoff stub is called a "handoff" and is never described as "crew notified". Both simulator arms use the same call-handling-to-dispatch value (A4), so the definition cannot bias M1 between arms.

### A-8 Superseded rules in the two other files (not edited; this list wins)
`docs/architecture-backend.md`:
- 0 and 1: nine tables, `t3_access_log`, `t3_snapshots`, `t3_replay_runs` and Postgres compatibility are superseded by the 6 tables and SQLite only. B-1 busy timeout 5 s is superseded by 2 s.
- 2.1: idempotency key `run_id:event_id` is superseded by `event_id` alone.
- 2.2 item 3: merge-window sentence replaced (3.11). Merge rule, W = 120 s and no auto-merge into REJECTED stay.
- 2.3: `version` on every call, the 409 body, `already_applied` UI and the `conflict` timeline row are superseded by idempotent transitions (target state already reached returns 200) without a re-render UI. `version` may stay as an internal counter. The conditional ambulance claim in 2.4 stays.
- 3: Stage-2 memory-only hub, hospital token access log, `prealert.stage2`, the hospital snapshot endpoint and `stage2_*` log kinds are removed; `seq`, `epoch`, bounded queues, heartbeat and snapshot recovery stay.
- 4.1: `X-Replay-Run`, `--run` resume and run offsets are superseded; speed, rebasing and `X-Replay-Speed` stay. 4.2: the server demo-clock task is superseded by A-5.
- 5.1: retention table and legal-hold column are superseded by the purge function (confirmed incidents' snapshots are kept for a stated ASSUMPTION period, set with the deployer; a hold extends it; "hold = 1 forever" is not the default). 5.2: outbox with attempts, `next_try_at`, backoff and webhook retries is superseded by one `t3_handoff` row; the whitelist payload and its leak test stay.
- 9 (disagreements) is resolved by this section.

`docs/failure-modes.md`:
- F1 circuit breaker and live OSRM path: removed; F1 becomes `matrix_off` fault. F7 Stage-2 delivery: removed (late-connecting hospital screens are sent current Stage-1 pre-alerts over the WebSocket). F8 409 UI and `conflict` rows: reduced to the idempotent-transition test and the one-claim test. F9 replay resume and offset gap: removed (reset and replay). F10 demo-clock stuck: removed (no server clock). F11: purge function with the same test. F14 handoff webhook: removed.
- Section 2: gates S-3, S-4, S-5, S-7 to S-11 are no longer gates (S-7 unattended indicator remains as a dashboard behaviour, tested manually; S-5 and S-8 are checked once, not gated). Gates are S-1, S-2, S-6.
- Section 3: health fields per A-6. Section 4: checklist items for Postgres, Docker timing and OSRM are dropped or marked untested; `check_clips.py` is added. Section 5 failure-demo script: replaced by the `matrix_off` flag and a 10 to 15 s cut-in. S-4 mislabel fixed (3.8).

### A-9 Not resolved here
- `docs/problem.md` 2.1 `T_dispatch` row and A7, and the phone alert-level parameter in 2.4: the domain lead edits them (review 3.1).
- `video-platform` origin, licence and commit; no confirmed `own` or `synthetic` clip exists yet (`docs/eval-clips.md` is empty). If none by end of Day 3, detection in the demo is replayed JSON only and S3 is not claimed.
