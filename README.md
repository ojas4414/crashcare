# CrashCare (working name)

**Unstop Road Safety Hackathon 2027 · Theme 03: Emergency Care that Saves Crash Victims**

Routes seriously injured highway crash victims to the nearest hospital that can actually treat them, not just the nearest one, and keeps one timeline on the operator screen, designed to be shared with 108/112, NHAI and the receiving hospital. In v1 it is a single demo service: the hospital sees only a pre-alert card, and nothing is integrated with 108, 112 or NHAI.

> **DEMO ONLY: hospital tiers are ASSUMED, not verified, and are not a rating of any hospital. Not for real dispatch.**

> Build of 11–19 Dec 2026. Simulated results are labelled SIMULATED; assumptions are labelled ASSUMPTION. Detection is an offline prototype and is not evaluated.

## 1. Theme and problem
Theme 03: Emergency Care that Saves Crash Victims. Demo place: NH-65 in Telangana, 150 km from the Hyderabad Outer Ring Road towards Kodad.

On non-urban national highways, a seriously injured crash survivor can lose time twice: the crash may go unreported for minutes, and the ambulance takes them to the nearest hospital, which may not be able to treat them. CrashCare targets both delays; the effect is estimated only in simulation, under stated assumptions.

Full problem, metric, scope and evidence: [`docs/problem.md`](docs/problem.md).

## 2. Solution overview
Alerts from several sources (designed to accept NHAI VIDES and 112 feeds; v1 has two sources, replayed camera events and operator-entered calls, which go in through `POST /t3/incidents`; the screen has no call-entry form) → human confirmation → capable-hospital matching → ambulance routing (OSRM) → one timeline, designed to be shared with 108/112, NHAI and the hospital (v1: operator screen, plus a hospital pre-alert card).

Novelty: NHAI says take victims to the nearest hospital; PM-RAHAT/112 points to the nearest designated hospital, and "designated" means AB PM-JAY empanelment or NHA designation (a payment status), not trauma capability. We define "capable", route seriously injured victims to the nearest capable hospital, and measure it.

**What a dispatcher sees (built Day 6; open `/t3/ui/operator.html` on the running service):** for each confirmed incident, the nearest emergency department and the recommended hospital side by side, the ETA difference, a one-sentence reason, and the minutes from crash to first hospital (M3) next to minutes to a capable hospital (M2). A human confirms every alert and accepts every assignment; CrashCare never dispatches on its own.

**Tier key.** T1, T2 and T3 are project capability bands, not an official grading. T2 (assumed-capable) means a 24x7 emergency department, surgeon, orthopaedic surgeon, anaesthetist, operating theatre, CT, blood and an ICU with ventilator; T3 stabilises and refers. Tiers in this demo are ASSUMED for 9 hospitals and shown as `assumed T2`; the real hospital file has no confirmed tier. T1 is not used in v1.

## 3. How it works
CrashCare is a separate lightweight service in `theme3/` (FastAPI, SQLite, port 8100); no torch or xgboost is needed to run it. Detection is an offline prototype that is not evaluated (recall and false-alarm rate not measured); the demo replays pre-made events as JSON.

```
 ALERT SOURCES                  theme3 service (FastAPI :8100)                      SCREENS
 camera events (replayed JSON)  --------------------------------------------
   -> replay.py --POST /t3/events-->  incidents.py  state machine, timestamps T0..T_capable
 operator call entry                        |   a human confirms every alert
   --POST /t3/incidents------------>        v
                                      rules.py   assign() and compare_destinations()   (pure functions)
                                            |      uses eta.py: precomputed OSRM matrix, else straight line (ESTIMATE)
                                            v
                                      db.py (SQLite, t3_ tables)    hub.py (one hub per channel)
                                                                       |
                                                                       +-- /ws/t3 ------------------> operator screen
                                                                       +-- /ws/t3/hospital/{id} ----> hospital Stage-1 screen
                                      handoff stub (simulated; no 108/112 integration)

 simulator/ imports the same assign(), compare_destinations() and eta.py: the dashboard and the report cannot disagree about the rule.
```

Flow: alert in (camera event or operator-entered call) → operator confirms or rejects → the rule recommends a destination and an ambulance (nearest free by ETA) → operator accepts (this is T_dispatch) → crew legs are advanced with a demo clock labelled "simulated" → the hospital that should be warned gets a Stage-1 pre-alert (ETA, alert level, crew priority, mechanism flags, transfer flag; no patient detail) → the timeline gives M1, M2 and M3.

The rule (clinician-approved wording in [`docs/problem.md`](docs/problem.md) 2.3): for a RED or YELLOW incident go to the nearest assumed-capable (T2 or above) hospital if it is within 60 min and within 30 (RED) or 20 (YELLOW) min of the nearest emergency department; otherwise go to the nearest emergency department, flag transfer and pre-alert the capable one. GREEN goes to the nearest emergency department. A "stabilise first" tick by the operator always sends to the nearest. A designated (PM-RAHAT) hospital is preferred only among capable hospitals within a margin, never at the cost of a lower tier. All caps and margins are ASSUMPTIONS.

**Failure demo.** With `CRASHCARE_DEMO=1`, `POST /t3/demo/fault {"matrix_off": true}` makes every ETA a straight-line estimate: the ETA SOURCE chip turns amber and reads ESTIMATE, `/t3/health` reports `eta_source: straightline`, and nothing else breaks. `{"matrix_off": false}` restores it. The operator screen has a demo-only "DEMO: fault injection" button that does the same. A matching test is in `theme3/tests/test_eta.py`.

## 4. Setup and run
Tested on Python 3.12 (the clean run); other versions are untested. Needs nothing else; the demo makes no network calls.

```powershell
git clone https://github.com/ojas4414/crashcare.git; cd crashcare
py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r theme3\requirements.txt
python -m pytest theme3\tests -q                 # tests
$env:CRASHCARE_DEMO = "1"; python -m theme3.app   # service on http://127.0.0.1:8100
```
On Linux or macOS: `python3 -m venv .venv && . .venv/bin/activate`, `CRASHCARE_DEMO=1 python -m theme3.app`.

In a browser open `http://127.0.0.1:8100/t3/ui/operator.html`, press **Reset**, then **Demo case 1** or **Demo case 2**, **Confirm**, **Accept assignment**. Use **Open hospital screen** (pick a hospital) in the top bar for the Stage-1 screen. To replay the shipped event file instead: `python -m theme3.replay theme3\data\events --url http://127.0.0.1:8100 --speed 1`.

Other commands: `python -m theme3.simulator.report` (writes `docs/impact/report.md`), `python theme3\scripts\slo_check.py` (the SLO gates), `python theme3\scripts\check_clips.py` and `check_firewall.py` (the register and wording checks), `python theme3\scripts\clean_run.py` (builds the ZIP, extracts it, installs into a new venv, runs the tests and a replay). The ZIP builder (`build_zip.py`) needs OpenCV to regenerate the two synthetic clips; running the service does not.

## 5. Data and components

| Data | File | Source | Status |
|---|---|---|---|
| Hospitals near the NH-65 stretch (497 rows) | `data/hospitals_nh65.csv` | OpenStreetMap candidates within 20 km of the road (ODbL, © OpenStreetMap contributors) plus 8 hospitals researched by hand from cited pages | Capability fields are `unverified` unless a page was read; no tier is confirmed. PM-JAY empanelment is `unknown` except two values from an aggregator. |
| Hospital tier overlay (9 hospitals) | `data/hospital_tier_overlay.csv` | Chosen by the project team | **ASSUMED**, only so that matching can be shown. Never copied into the hospital file. |
| Ambulance bases (6) | `theme3/data/ambulances.csv` | Synthetic, about 25 km apart | **ASSUMPTION**; not real 108 or NHAI base locations. |
| Travel-time matrix (159 nodes, 25,122 directed pairs) | `theme3/data/eta_matrix.json` | OSRM public demo server, car profile, free-flow, built once offline by `theme3/scripts/build_eta.py` | The matrix was fetched from the public OSRM demo server on 2026-12-13 (free-flow, car profile); the OSM snapshot date of that server is unknown. Optimistic for night travel and loaded ambulances; assumptions in [`docs/eta-assumptions.md`](docs/eta-assumptions.md). |
| Crash events | `theme3/data/events/` | Replayed CrashEvent JSON | The shipped event comes from a synthetic clip's ground-truth boxes and is badged `replayed` and `synthetic`. The two demo cases (`theme3/data/cases/`) are hand-written events with no source clip. |
| Clips | `eval/clips/` (regenerated by `theme3/detection/make_synthetic.py`) | Two drawn synthetic clips | Register and licences: [`docs/eval-clips.md`](docs/eval-clips.md). No real footage. |

**Components (all new, in `theme3/`):** `contracts.py` (event, incident and handoff shapes, hand validation), `db.py` (SQLite, six `t3_` tables), `incidents.py` (state machine, idempotent transitions, M1/M2/M3 timestamps), `hub.py` (operator and per-hospital WebSocket channels), `eta.py` and `seed.py` (matrix lookup, straight-line fallback, seed loading), `rules.py` (`assign()`, `choose_destination()`, `compare_destinations()`), `proposal.py` (glue from an incident to a proposal), `replay.py`, `app.py` (port 8100), `detection/` (offline prototype). `simulator/` (four arms, common random numbers; report in [`docs/impact/report.md`](docs/impact/report.md)); override and `route()` are in `app.py` and `eta.py`. The operator decision screen and the hospital Stage-1 screen are in `static/` (see [`docs/ui-notes.md`](docs/ui-notes.md); not browser-tested interactively).

**Detection status.** Detection is an offline prototype and is not evaluated: the plumbing was tested on two synthetic clips, the detector found 0 vehicles on them, and recall and false-alarm rate were not measured. The demo replays pre-made events.

## 6. Results, including where it fails
**Every number below is SIMULATED, with ASSUMED tiers for 9 hospitals chosen by the project team (not a finding), free-flow OSRM travel times, and an assumed stabilise-and-refer delay D = 90 min (no Indian measurement). Detection is not evaluated: coverage and recall are assumptions.** The full report, with the overlay file hash, every parameter and its label, and all tables, is [`docs/impact/report.md`](docs/impact/report.md). There is no single headline gain: the gain depends on p, the share of serious casualties whose nearest emergency department is not capable, which is unpublished for NH-65.

Metrics: M1 crash to dispatch, M2 crash to a capable hospital, M3 crash to the first hospital, always shown together (the system can make M3 later).

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped (the 9 assumed tiers). Per-patient means among patients the rule moves to a different hospital than the nearest emergency department (46% of serious casualties in this scenario, because half of them have a nearest emergency department that is not capable by assumption). D = 90 min (ASSUMPTION A11).*

| if p is | mean M2 gain per serious casualty (min) | mean M3 cost per serious casualty (min) |
|---|---|---|
| 0.05 | 4.6 | 0.3 |
| 0.10 | 9.2 | 0.7 |
| 0.20 | 18.4 | 1.3 |
| 0.30 | 27.6 | 2.0 |
| 0.50 | 46.0 | 3.3 |

*Approximate: p times the per-moved-patient mean (DERIVED); p on NH-65 is unpublished. If p is x and D is 90 min, the simulated gain is the row for x.*

*SIMULATED, assumed tiers (9 hospitals). The same quantity as D changes, over all serious casualties, three assumed-tier scenarios.*

| overlay scenario | D = 30 | D = 60 | D = 120 | D = 240 | mean M3 cost |
|---|---|---|---|---|---|
| shipped | 16.3 | 28.9 | 54.1 | 104.5 | 3.0 |
| all nearest-ED capable | -0.5 | -0.5 | -0.5 | -0.5 | 0.5 |
| sparse capable hospitals (only the two end hospitals T2) | 21.2 | 33.6 | 58.4 | 108.1 | 4.9 |

The mean M2 gain over all serious casualties grows about 0.4 min per minute of D (46% of serious casualties are moved in the shipped scenario), and D is an assumption; and the system looks best where the real hospital landscape is worst, which we do not know.

**Where it fails or does not help**
- **When the nearest emergency department is already capable** the rule moves no one for capability. In the all-capable scenario the only moves come from preferring a designated hospital, which costs time and gains nothing (the preference vanishes at margin 0).
- **When the capable hospital is too far** (beyond the caps) the rule keeps the nearest emergency department, flags transfer and pre-alerts the capable one; the delay of the stabilise-and-refer step is then not avoided. The second demo case shows this.
- **M3 gets later** for every patient who is bypassed past the nearest emergency department (3.0 min on average over all serious casualties in the shipped scenario).
- **Detection** adds minutes only where nobody calls and only under assumed coverage and recall; it is not evaluated (the detector found 0 vehicles on the two synthetic clips).
- **Night, rain, fog and rural roads.** Night is reported as a separate slice (report section 3), but its ETAs are free-flow, so night and loaded-ambulance speeds are optimistic; rain and fog are not modelled; no rural-road conditions were validated.
- **Detection is not evaluated**, so every detection gain is an assumption; **free-flow ETAs** and **assumed tiers** (9 hospitals, chosen by us) mean every minute figure is conditional on them.
- **Not simulated:** over-triage of patients who did not need a bypass, S1/S2 and ambulance cycle time, a pre-alert benefit, crew capability, live hospital status, the cashless benefit of a designated hospital, and any mortality effect. Minutes are not deaths.

**Reliability gates (MEASURED, loopback, one machine, replayed and synthetic events; with this few samples a maximum is not a p99).** From [`docs/slo-results.md`](docs/slo-results.md): event to `incident.created` received: n = 30, p50 23 ms, max 74 ms (target 2 s); confirm to `assignment.proposed` received: n = 30, p50 38 ms, max 140 ms (target 1 s); 5 events posted during a 30 s database lock: 5 rows, 5 incidents, none lost or duplicated.

## 7. Demo and pitch links
Demo video (2 min or less): https://drive.google.com/drive/folders/1T6cuhUDY5CdEOfU8UvSv9uvjQglvZb_C?usp=sharing (script: [`docs/demo-script.md`](docs/demo-script.md)). Pitch deck (9 slides): [`docs/deck.pdf`](docs/deck.pdf) (https://github.com/ojas4414/crashcare/blob/main/docs/deck.pdf). PoC ZIP: the file submitted with this entry, built by `theme3/scripts/build_zip.py`, which refuses to build while a link placeholder is still in this file.

## 8. Team
Ojas (solo builder). The code was written with AI coding agents (Claude Code), directed and run by Ojas; see Credits and AI assistance below.

---

## Prior work and reuse
CrashCare is built on ClearPath, an earlier project by the same author; its original README is in [`docs/prior-work.md`](docs/prior-work.md). Baseline: git tag `clearpath-baseline` (commit `991bb50`); everything after it is hackathon work, see `git diff --stat clearpath-baseline`. ClearPath's own files (models, data, `main.py`, `index.html`, `db.py`) are unchanged; the baseline diff touches only `README.md` and `.gitignore` among existing files, and the rest is added (`theme3/`, `docs/`, `data/hospitals_nh65.csv`, `data/hospital_tier_overlay.csv`, `eval/`, `CLAUDE.md`, `.claude/agents/`).

**What is copied from ClearPath: no code, no CSS, no files.** A line-by-line comparison of `theme3/db.py`, `theme3/hub.py` and every file in `theme3/static/` against ClearPath's `db.py`, `main.py` and `index.html` (at `clearpath-baseline`, `991bb50`) finds one shared line: the standard idiom `c.row_factory = sqlite3.Row` in `theme3/db.py`. What is reused is design, not text: the ideas below were taken from ClearPath and the code written again.

| Piece | Treatment | Where | Commit |
|---|---|---|---|
| WebSocket fan-out (`AlertHub` idea: one hub, a queue per client) | Rewritten from the idea; ClearPath's hub also carries a Bengaluru corridor rotation, so it is not shared | `theme3/hub.py` | `c75dbac` |
| Database layer (`db.py`: one connection helper, SQLite) | Rewritten; SQLite only, own `t3_` tables; ClearPath code is not imported | `theme3/db.py` | `c75dbac` |
| Dashboard (`index.html`: Leaflet map, Chart.js, WebSocket client) | Not used: written fresh as plain HTML, CSS and JS with a tile-free SVG map and no libraries, CDN, fonts or tiles | `theme3/static/` | `355c49f` |
| Docker / Compose | Not used yet | n/a | n/a |
| Detection (`video-platform`, own earlier work, no licence file yet) | Reference only; nothing copied | `theme3/detection/` | `59449ea` |
| Incidents, rules, ETA, replay, proposal glue, simulator, hospital data, tests | New | `theme3/`, `data/` | `c75dbac` onwards |

Third-party: map and hospital data © OpenStreetMap contributors (ODbL; `data/hospitals_nh65.csv` is a derived database and is shared under the same licence; the dashboard map footer carries the credit); OSRM public demo server for the one-off matrix build; **Ultralytics YOLO (AGPL-3.0) is an optional, separately installed dependency of the detection prototype only**; weights are never committed or shipped and the demo needs neither.

## Credits and AI assistance
- Map and hospital data: © OpenStreetMap contributors, ODbL.
- Travel times: the OSRM public demo server, used once to build `theme3/data/eta_matrix.json` and `routes_demo.json` (derived from OpenStreetMap data, so the same ODbL credit applies).
- Ultralytics YOLO (AGPL-3.0): optional, separately installed, detection prototype only; weights are not committed or shipped.
- ClearPath: earlier project by the same author; design ideas only (see Prior work and reuse).
- AI assistance: the code and documents were written with AI coding agents (Claude Code), directed and run by Ojas, who makes the decisions. Claims were checked by review passes saved in `docs/reviews/`.

## Scalability and cost
- **Scales:** the software, OSRM per state, the tier rule. **Does not scale by itself:** the hospital capability registry (manual verification), integration with each state's 108 operator, camera coverage outside ATMS, 24x7 operator attention, local protocols.
- **Cost, no quotes obtained.** No licence fees. Hosting, DERIVED example: AWS t3.large (Mumbai) at USD 0.0896 an hour on demand ([price aggregator](https://www.doit.com/compute/spot/ap-south-1/t3.large), retrieved 2026-12-15, not AWS's own page) is 0.0896 x 24 x 365 / 12, about USD 65 a month per VM before storage, transfer and tax; OSRM sizing for a state is untested (ASSUMPTION). Hospital audit: 0.5 to 1 staff-day per hospital per round (ASSUMPTION); staff-day price, 108 integration, cameras and an extra operator seat are to be quoted.

## Privacy (design; retention and blurring are not built)
Event metadata and blurred snapshots only; no face or number-plate tracking. In v1 no snapshot is stored and no blurring or purge code exists: the shipped events carry `snapshot_ref: null`. The design is a 24-hour retention for unconfirmed or rejected snapshots (demo value, ASSUMPTION A13; real values to be set with the deployer and checked against the DPDP Act, 2023). Operator and hospital channels carry no patient-level clinical detail: alert level, an incident-level crew priority, mechanism flags and ETAs only. Free text exists only in the call location label ("place or landmark only"); operator ids are restricted to `op1` to `op99`.

## Limitations (full list in [`docs/problem.md`](docs/problem.md) section 6)
- **No authentication.** The hospital channel token is a typo guard, not access control. Nothing here is "secured".
- **No escalation.** An unconfirmed alert changes colour after 60 and 120 s but nothing pages anyone.
- **No 108/112/NHAI integration.** The handoff is a stub marked simulated; real adoption needs agreement from the state 108 operator, NHAI and hospitals.
- **Hospital tiers are ASSUMED** for 9 hospitals; real capability fields are mostly unpublished. The "capable" label is only as good as its last verification.
- **ETAs are free-flow OSRM minutes**, optimistic at night and for loaded ambulances; the straight-line fallback (x1.3 detour at 60 km/h) is the author's assumption and is badged ESTIMATE.
- **Detection is not evaluated** (see section 5). Camera detection is designed for stretches where nobody calls and no ATMS-style alerts exist; its benefit here is an assumption.
- **Results are simulated minutes**, not observed outcomes; they depend on the stabilise-and-refer delay (A11), which has no Indian measurement.
- **Bypassing the nearest hospital costs time to first care (M3);** the caps and the stabilise-first override limit this but do not remove it.
- **Not clinical advice.** Not for real dispatch.
