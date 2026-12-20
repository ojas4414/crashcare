# CrashCare: the nearest hospital that can actually treat the injury
Theme 03, Emergency Care that Saves Crash Victims. Decision support for the existing 108/112 control room.
- NHAI says take victims to the nearest hospital. PM-RAHAT/112 points to the nearest designated hospital, and "designated" is a payment status, not trauma capability.
- We define "capable", route seriously injured victims to the nearest capable hospital, and measure it (M1 crash to dispatch, M2 crash to a capable hospital, M3 crash to the first hospital).
- Concession: Telangana's TERI plan already sends 108 patients to the nearest trauma care centre; its capability criteria are not published. Our difference is a computable rule with bypass limits.

---
# The problem: time is lost twice
- Per crash, national highways are the deadliest roads: about 42 deaths per 100 crashes vs 36 on all roads (DERIVED from MoRTH 2023).
- Two-wheeler riders 42.5% and pedestrians 17.7% of national-highway deaths (DERIVED).
- Late reporting on quiet stretches; its size on Indian highways is not measured (ASSUMPTION, tested in simulation).
- Nearest hospital, not capable hospital: in a Mumbai tertiary centre, transferred major-trauma patients arrived a median 5.1 h after injury, with higher odds of death (OR 1.87, observational).
- Demo place: NH-65, Hyderabad ORR towards Kodad, 150 km.

---
# The solution: five steps, a human in every one
Alert in -> Human confirms -> Capable-hospital match -> Route and pre-alert -> One timeline
- Alerts: operator-entered calls and replayed camera events (NHAI VIDES / 112 feeds are designed for, not built).
- Match: nearest emergency department shown beside the nearest assumed-capable hospital, with extra minutes, reason, PM-RAHAT flag.
- Bypass limits (ASSUMPTION, clinician-advised): at most 30 min (RED) or 20 min (YELLOW) extra, 60 min total; crew can override or stabilise first.
- The system never dispatches on its own. 108 is integrated with, not replaced.

---
# What is built (proof of concept)
- A running service (FastAPI, SQLite, WebSocket): dispatcher decision screen and hospital pre-alert screen.
- One shared rule, used by the dashboard and the simulator, so they cannot disagree.
- Idempotent incident state machine with M1, M2, M3 timestamps.
- Measured on one machine, 30 samples each: event to incident p50 23 ms (max 74 ms); confirm to proposal p50 38 ms (max 140 ms); no events lost in a 30 s database lock.
- Failure demo: with the travel-time file off, the system says ESTIMATE and carries on.
- 91 automated tests; clean-run from a ZIP passes on one machine.
- Detection is an offline prototype and is NOT evaluated; the demo replays events.

---
# Impact (SIMULATED, assumed tiers for 9 hospitals)
No single headline: the gain depends on p, the share of serious casualties whose nearest emergency department cannot treat them (unpublished for NH-65). D = 90 min stabilise-and-refer delay is an ASSUMPTION.

| p | 0.05 | 0.10 | 0.20 | 0.30 | 0.50 |
|---|---|---|---|---|---|
| M2 gain (min) | 4.6 | 9.2 | 18.4 | 27.6 | 46.0 |
| M3 cost (min) | 0.3 | 0.7 | 1.3 | 2.0 | 3.3 |

SIMULATED, assumed tiers (9 hospitals), shipped scenario, per serious casualty, approximate. Minutes are not deaths; no lives-saved figure is claimed.

---
# Impact depends on assumptions, and where it fails
SIMULATED, assumed tiers (9 hospitals): M2 gain over all serious casualties as D changes.

| scenario | D=30 | D=60 | D=120 | D=240 | M3 cost |
|---|---|---|---|---|---|
| shipped | 16.3 | 28.9 | 54.1 | 104.5 | 3.0 |
| all nearest-ED capable | -0.5 | -0.5 | -0.5 | -0.5 | 0.5 |
| sparse capable hospitals | 21.2 | 33.6 | 58.4 | 108.1 | 4.9 |

- Where the nearest hospital is already capable the system adds delay and no gain.
- Bypassing costs time to first care (M3). Not modelled: rain and fog, night road conditions, over-triage, ambulance cycle time. Free-flow travel times are optimistic.

---
# Feasibility and pilot
- Deployer: state health department with the state 108 operator (in Telangana the Aarogyasri Trust holds the network); NHAI and 112 as data partners. Nothing has been discussed with any agency.
- Phase 0: hospital capability audit, about 4 to 6 weeks (ASSUMPTION).
- Phase 1: shadow mode on one 100 to 150 km stretch for three months (ASSUMPTION): the system recommends, people act as today, every recommendation is logged. A pilot like this does not measure mortality.
- Example no-go (ASSUMPTION, to agree with the sponsor): drop matching on a stretch if too few serious casualties first went to a non-capable hospital while a capable one was in reach.

---
# Scalability and cost
- Scales: the software, OSRM per state, the tier rule.
- Does not scale by itself: the hospital capability registry (manual verification), 108 integration per state, camera coverage outside ATMS, 24x7 operator attention, local protocols.
- Cost (no quotes obtained): no licence fees. Hosting, DERIVED example: AWS t3.large (Mumbai) USD 0.0896 per hour (price aggregator, retrieved 2026-12-15) x 24 x 365 / 12 is about USD 65 per month per VM; OSRM sizing for a state is untested (ASSUMPTION).
- Hospital audit: 0.5 to 1 staff-day per hospital per round (ASSUMPTION); everything else to be quoted.

---
# Roadmap, limits, credits
- Next: audit real hospital capability; evaluate detection on real footage; shadow-mode pilot; 108 and NHAI integration; metadata retention and blurring (design only so far); authentication.
- Limits: hospital tiers are ASSUMED; ETAs are free-flow; detection not evaluated; results are simulated minutes, not outcomes; not for real dispatch.
- Privacy: event metadata only; no face or number-plate tracking.
- Credits: map and hospital data (c) OpenStreetMap contributors (ODbL); OSRM demo server; Ultralytics YOLO (AGPL-3.0, optional). Built on the ideas of our earlier ClearPath project (code written again).
- The code was written with AI coding agents (Claude Code), directed and run by Ojas.
