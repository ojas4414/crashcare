# Decision log

## 2026-12-11: Problem focus for CrashCare
- **Decision:** Focus on seriously injured crash survivors on non-urban national-highway stretches at night (18:00–06:00). The failure chain is late or absent reporting, followed by first transport to the nearest, non-capable hospital and then onward referral. The headline metric is M2, crash-to-capable-hospital minutes. M1, crash-to-dispatch minutes, is the leading sub-interval. Both are SIMULATED as with vs without the system, using a 4-arm ablation (baseline, detection-only, matching-only, full). No lives-saved figure will be claimed. Details are in `docs/problem.md`.
- **Options considered:**
  1. **Detection delay only.** Rejected. NHAI ATMS already specifies automated accident detection on NHs, and there is no Indian measurement of night reporting delay, so the claim would rest on a single unverified assumption.
  2. **Wrong-hospital first transport only.** This has the strongest Indian evidence (transfer OR 1.87, Dharap 2017; nearest-hospital-then-referral pattern, Giribabu 2024). But on its own it does not use the camera pipeline we are building on.
  3. **Ambulance dispatch or response delay.** Rejected. NHAI already mandates 10-minute response within 10 km, the 108 operators own this, and a hackathon build cannot move fleet size.
  4. **Urban crashes.** Rejected. National highways have the highest deaths per crash (about 42 per 100 in 2023, derived from MoRTH figures).
  5. **Chosen: options 1 and 2 as one chain, measured by one outcome interval (M2).** The ablation arms show how much each part contributes.
- **Reason:** This is the narrowest problem the planned product (detection, then capable-hospital matching, then routing, then dashboard) can credibly move. It is backed by Indian evidence on referral harm, it fits the NHAI/108/112 processes and PM-RAHAT designated hospitals rather than replacing them, and the ablation keeps each feature honest about its own effect.
- **Owner:** road-safety-domain-lead (medical definitions pending trauma-ems-clinician sign-off; Ojas to confirm on Day 1).
- **Status:** Approved by Ojas, 2026-12-11.

## 2026-12-11: Positioning — capable-hospital matching + shared timeline
- **Decision:** The headline is capable-hospital matching plus one shared incident timeline for 108/112, NHAI and the receiving hospital. Detection is one of several alert sources (NHAI VIDES alerts, 112 calls, bystander/SMS, our own camera detection for stretches without coverage) and stays in the demo. Novelty line: NHAI's ambulance guidelines and PM-RAHAT's 112 flow both direct victims to the *nearest* (designated) hospital; we route seriously injured victims to the nearest *capable* one. *(Novelty line sharpened and sourced later the same day; see "Novelty wording and source".)*
- **Options considered:**
  1. **Detection as the headline.** Rejected: NHAI VIDES/ATMS already detects incidents and alerts ambulances on national highways.
  2. **Detection-agnostic, no camera in the demo.** Rejected: most honest but least visual, and drops the existing pipeline.
  3. **Chosen: matching + shared timeline as headline, detection as one alert source.**
- **Reason:** Puts the claim where the Indian evidence is strongest (referral/transfer harm) and where existing NHAI and PM-RAHAT flows leave a gap, while keeping the camera pipeline for uncovered stretches.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Hospital capability tiers and severity/default-routing rule
- **Decision:**
  - **Hospital tiers** (full definitions in `docs/problem.md` section 2.3):
    - T1 comprehensive: T2 plus 24x7 neurosurgery.
    - T2 definitive trauma: 24x7 emergency department, general surgeon, orthopaedic surgeon, anaesthetist, operating theatre, CT, on-site blood and an ICU with a ventilator.
    - T3 stabilisation.
    - T0 not a destination.
    - "Capable" for M2 and S1 means T2 or higher.
  - **Alert-time severity levels:**
    - P1 likely life-threatening (human report only).
    - P2 high-risk mechanism.
    - P3 likely minor (human report only; a camera can never set it).
    - UNKNOWN, **handled as P2**.
    - The crew's re-triage at the scene (CDC/ACS 2021 red/yellow) sets the final destination.
  - **Routing:**
    - RED/P1: go to the nearest T2+ hospital (T1 if head-injury signs) if it is ≤ 60 min away and ≤ 30 min beyond the nearest T3+.
    - YELLOW/P2/UNKNOWN: the same, with a ≤ 20 min margin.
    - Otherwise: go to the nearest T3+, set `transfer_flag` and pre-alert the capable hospital.
    - Override to the nearest 24x7 emergency department if there is an immediate life threat the crew cannot manage.
  - **Designation:** never cross a tier to reach a designated hospital. Prefer a designated hospital at the same tier if it is within C + 10 min (P1) or C + 15 min (others).
- **Options considered:**
  1. **Nearest hospital for everyone.** This is the status quo under the NHAI rule and PM-RAHAT/112, and it keeps the referral delay.
  2. **Absolute journey cap only** (NICE-style 60 min). Allows long bypasses with basic-life-support crews.
  3. **Extra-minutes cap only.** Ignores very long total journeys.
  4. **Chosen: both caps, plus a life-threat override.**
  - Tier structure options:
    1. A single capable/not flag: loses the head-injury need.
    2. **Chosen: three tiers** mapped to MoHFW Levels I/II/III.
    3. Full ACS levels: no Indian verification data.
- **Reason:**
  - Indian evidence links inter-hospital transfer, not prehospital time alone, with death (Dharap 2017).
  - Going direct reaches definitive care sooner, by at least the stabilise-and-refer delay. The caps limit the cost of delaying first hospital care.
  - Defaulting UNKNOWN to P2 handling avoids both referral delay and a blanket-P1 alarm fatigue.
  - The 60-min cap follows NICE NG39. The 30/20-min caps and the 10/15-min designation margins are ASSUMPTION (clinician-proposed) and are swept in the simulation.
- **Owner:** trauma-ems-clinician.
- **Status:** Proposed; Ojas to confirm. Dispatch-optimisation-or to agree the designation margins before Day 5.
- **Update:** Tiers confirmed by Ojas, 2026-12-11, with the T1 neurosurgery preference out of v1 (see "Hospital tiers confirmed" below).

## 2026-12-11: Novelty wording and source
- **Decision:** Keep "nearest designated". Novelty line: "NHAI says take victims to the nearest hospital; PM-RAHAT/112 points to the nearest designated hospital, and 'designated' means AB PM-JAY empanelment or NHA designation (a payment status), not trauma capability. We define 'capable', route seriously injured victims to the nearest capable hospital, and measure it." Used in CLAUDE.md, README and problem.md.
- **Options considered:** (1) "nearest designated", per the primary source; (2) "nearest suitable", per the red-team review (Day 1, section 4 item 1).
- **Reason:** The primary source is the PIB press release PRID=2228172 (14 Feb 2026): "dial 112 to obtain details of the nearest designated hospital". "Nearest suitable" is a secondary paraphrase (Autocar India, 16 Feb 2026). Designation is AB PM-JAY empanelment (hospitals not empanelled can be designated under NHA guidelines), a payment status that says nothing about trauma capability. The red-team review carries a correction note.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Night is a reporting slice, not the problem boundary
- **Decision:** The problem covers all hours; night (18:00–06:00) is reported as a key slice of the results. A1 (longer night reporting delay) stays an assumption.
- **Options considered:** (1) night as the boundary, stated as a hypothesis; (2) all hours with night as a slice (red-team recommendation).
- **Reason:** The night focus rests on unmeasured A1 and one single-centre association (E5), and the referral harm that the strongest evidence supports is not specific to night.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Hospital tiers confirmed; neurosurgery out of v1
- **Decision:** The clinician's T0–T3 tiers and routing rule are confirmed. The T1 (24x7 neurosurgery) preference is out of v1; neurosurgery stays as a seed-data field.
- **Options considered:** (1) full rule including the T1 head-injury preference; (2) T2+ as the single capable target in v1 (red-team recommendation).
- **Reason:** One fewer assumption (head-injury fraction) and one fewer routing branch for a 9-day build, without losing the data for later.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Highway stretch chosen on Day 2
- **Decision:** Pick the demo stretch on Day 2 instead of Day 4, so the idea document (due end of Day 3) can name it.
- **Options considered:** (1) Day 4, with the seed data; (2) Day 2 (red-team recommendation).
- **Reason:** The idea document's "road users and place" point needs a named stretch.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Scope cuts
- **Decision:** Accept the red team's cuts. The bystander web app, SMS gateway and offline crew app move to Future work. Keep 2 detection rules, a simple ambulance state model, and move the simulator to Day 5.
- **Options considered:** (1) the full plan in `docs/COMMANDS.md`; (2) the red-team cut list (Day 1 review, section 6).
- **Reason:** One builder, 9 days. The cut items add no simulated minutes, and the simulator drives the 25 Impact marks.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Architecture option 3, separate lightweight service
- **Decision:** CrashCare is a separate lightweight service in `theme3/`; no torch/xgboost is needed to run the demo. It reuses ClearPath's dashboard and WebSocket code, with disclosure. Detection runs offline on recorded clips and its outputs ship as JSON.
- **Options considered:** (1) `theme3/app.py` imports ClearPath's app; (2) one `include_router` line in `main.py`; (3) separate service (see `docs/status.md`, Day 1 baseline check).
- **Reason:** PoC marks depend on a clean run from the ZIP, and the CrashCare demo uses none of the congestion models (red-team recommendation).
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Counter-metric M3
- **Decision:** Add M3 = crash → first hospital (`T_hosp1 − T0`), reported next to M2 in every table and arm.
- **Options considered:** (1) M2 only; (2) M2 with M3 beside it (red-team recommendation).
- **Reason:** Bypassing the nearest hospital delays the start of any hospital care; M2 cannot show that harm by construction.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: README replaced; ClearPath content moved to prior work
- **Decision:** Replace the README with a CrashCare README using the 8 official sections (placeholders for now). Move ClearPath's README to `docs/prior-work.md` under "Prior work, reused with disclosure". Remove the hackathon badge and the congestion-impact claim completely.
- **Options considered:** (1) keep the ClearPath README; (2) replace it, with disclosure (red-team recommendation).
- **Reason:** The ClearPath README presented the wrong product and a claim that isn't CrashCare's.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Feasibility and pilot framing
- **Decision:** Position CrashCare as decision support for the state 108 dispatcher. The recommended sponsor is the state health department (in Telangana, with the Aarogyasri Trust holding hospital/PM-RAHAT data); NHAI (ATMS, NHAI Care, 1033) and 112 ERSS are data partners. If the stretch is on the Project Sanjeevani corridor, the pilot is proposed through that programme. Pilot: Phase 0 hospital capability audit, then 3 months in shadow mode, with go/no-go criteria stated in advance (problem.md section 8.3). Costs are listed as sourced, ASSUMPTION or "to be quoted"; no prices are invented.
- **Options considered:** (a) state health + 108 (chosen as sponsor); (b) NHAI: owns cameras and highway ambulances but no hospitals, and its rule says "nearest"; (c) 112 ERSS: police-led; (d) Sanjeevani corridor: fastest route to a pilot, but one corridor and NGO-implemented (used as the vehicle, not the owner).
- **Reason:** The decision CrashCare improves (which hospital) belongs to the health system; detection and response time, which NHAI owns, are not our claim. Shadow mode is the honest answer to "is this simulated?".
- **Owner:** road-safety-domain-lead (clinician to review the 8.3 safety criteria).
- **Status:** Adopted by the domain lead; Ojas may override.

## 2026-12-11: Demo stretch is NH-65, Hyderabad ORR towards Kodad
- **Decision:** NH-65, Telangana section from the Hyderabad Outer Ring Road towards Kodad; a 120–150 km segment is picked in Day 2 work. NH-44 is rejected.
- **Options considered:** (a) a segment of the Project Sanjeevani corridor on NH-44 (domain-lead recommendation); (b) NH-65.
- **Reason:** Project Sanjeevani already runs an integrated trauma and rescue pilot on the 251 km Hyderabad–Adilabad stretch, so the baseline there is strong and the gain small.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Positioning relative to Project Sanjeevani
- **Decision:** CrashCare complements Project Sanjeevani: it is the capable-hospital matching and shared timeline layer a Sanjeevani-style corridor needs, and NH-65 is the natural next corridor. Recorded in problem.md section 8.1.
- **Options considered:** (1) ignore it; (2) present CrashCare as an alternative; (3) present it as a complement.
- **Reason:** Sanjeevani already covers alerting and pre-alerts; our claim is the destination decision.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Pilot sponsor confirmed
- **Decision:** State health department as sponsor, with NHAI and 112 as data partners. SaveLIFE Foundation / Project Sanjeevani is named as the reference model, not as a partner (no contact made). Supersedes the "propose the pilot through Sanjeevani" part of "Feasibility and pilot framing".
- **Options considered:** state health + 108; NHAI; 112 ERSS; the Sanjeevani corridor programme.
- **Reason:** The destination decision belongs to the health system.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-11: Day 2 hospital data task
- **Decision:** The domain lead lists every hospital within 20 km of the chosen segment (OpenStreetMap + PM-JAY empanelled list), tags the capability tier where known, computes "on N of M km, the nearest ED is not capable", and saves it to `data/hospitals_nh65.csv` and `docs/problem.md`.
- **Options considered:** do it with the Day 4 seed data; do it on Day 2.
- **Reason:** It is the one measured, non-simulated fact, and the idea document is due on Day 3.
- **Owner:** Ojas (approved 2026-12-11).

## 2026-12-12: Nakrekal hospital, Korlapahad wording, Sanjeevani wording, data fallback
- **Decision:**
  1. The Nakrekal new 100-bed hospital (unverified; the news reports call it a hospital with a trauma centre, kept only in the data source and notes columns; inauguration scheduled 5 Sep 2026; only pre-inauguration news seen) gets tier "unverified" in `data/hospitals_nh65.csv`. The headline figure "on N of M km the nearest ED is not capable" is computed twice, with Nakrekal unverified (counts as not capable) and as capable, and both are reported in problem.md.
  2. No claim that the Korlapahad centre left an unfilled gap unless a source shows it is still unfilled. E33 stays only as "planned, stalled in 2026 dispute".
  3. Feasibility wording: "CrashCare is designed so it could plug into a Sanjeevani-style corridor." We have not seen how Sanjeevani selects hospitals, and nobody there has endorsed this.
  4. If the PM-JAY empanelled list can't be downloaded within 20 minutes, use OpenStreetMap hospitals and check each one's emergency department from its website; unconfirmed tiers are "unverified". Never guess a tier.
- **Options considered:** treat Nakrekal as capable (optimistic, unverified); treat it as not capable only (hides the uncertainty); report both (chosen).
- **Reason:** One unverified hospital can change the headline figure, so the sensitivity is shown instead of picked.
- **Owner:** Ojas (approved 2026-12-12). Supersedes the "complements" and "natural next corridor" wording in "Positioning relative to Project Sanjeevani".

## 2026-12-12: NH-65 hospital data outcome (fallback used)
- **Decision:** The PM-JAY / Aarogyasri list could not be downloaded within 20 minutes, so `data/hospitals_nh65.csv` uses OpenStreetMap hospitals. Headline figure, both versions (DERIVED): A (Nakrekal unverified) 150 of 150 km, trivially, since no tier is confirmed; B (Nakrekal capable) 90 of 150 km. Idea document states no single percentage; it cites the lack of published hospital capability data.
- **Options considered:** quote 60%; quote a 0–100% range; state that capability is unpublished (chosen).
- **Reason:** Only 5 of 5,467 capability fields are sourced; either number would mostly reflect audit coverage.
- **Owner:** Ojas (approved 2026-12-12 as fallback rule); wording for the idea document is a recommendation.

## 2026-12-12: CrashCare technical contracts (Day 2)
- **Decision:** (1) Separate WebSocket hubs: `/ws/t3` for operators with no health data, `/ws/t3/hospital/{id}` for pre-alerts; service on port 8100. (2) Contracts are plain dicts validated in `theme3/contracts.py`, not pydantic models, so the code stays annotation-free. (3) Every location is snapped to a 1 km crash point (`P000`..`P149`), so ETAs are table lookups. (4) ETA order is precomputed matrix, then optional live OSRM, then a flagged straight-line fallback (haversine x 1.3 at 60 km/h, both ASSUMPTION). (5) `assign(incident, ambulances, hospitals, eta_matrix, params)` is pure; `params["mode"]` ("nearest" or "capable") and the caps and margins let the simulator reuse it for all four arms. (6) `T_dispatch` = the operator accepts the assignment (answer to A7; crew notification is the handoff stub). (7) The hospital `tier` column is authoritative; the service does not recompute it. (8) Demo tier labels, if needed, come from an optional `tier_overlay.csv` marked ASSUMPTION/synthetic and shown on every screen. Full text in `docs/architecture.md`.
- **Options considered:** shared hub with ClearPath vs separate; pydantic models vs dicts; live OSRM on the demo path vs precomputed first; separate rule code in the simulator vs one shared `assign()`; `T_dispatch` at operator accept vs at crew acknowledgement (no crew app in v1).
- **Reason:** One coherent critical path, a clean run from the ZIP without network, the same rule in the dashboard and the simulator, and health data kept off the general channel.
- **Owner:** tech-lead-architect.
- **Status:** Confirmed by Ojas, 2026-12-12 (items 6 and 8: wording still to be agreed by the domain lead).

## 2026-12-12: Hospital tier overlay for the demo
- **Decision:** Option (a). Ship `data/hospital_tier_overlay.csv` with assumed tiers for 8–10 hospitals. Every screen and the README show a banner: assumed tiers, not verified. The domain lead and clinician agree the banner wording. The headline "N of M km" figure uses only the real hospital file (`data/hospitals_nh65.csv`), never the overlay. Nakrekal stays "unverified" in the real file.
- **Options considered:** (a) overlay of assumed tiers with a banner; (b) wait for a phone audit (unlikely before Day 5); (c) demo on the real file with "no capable hospital known" (honest, but no matching to show).
- **Reason:** The real file has no confirmed tier, so `assign()` could never find a capable hospital. The overlay lets the demo show matching, and the banner and the real-file-only headline keep the claim honest.
- **Owner:** Ojas (approved 2026-12-12).

## 2026-12-12: Schedule freeze and the five smaller architecture items
- **Decision:** Freeze at the end of Day 7. Also accepted: `T_dispatch` is the moment the operator accepts the assignment; contracts are plain dicts; manual incidents have no M1 outside simulation (labelled in the UI and docs); the demo ambulance clock is simulated and flagged `simulated_motion`; the offline map is drawn without tiles.
- **Options considered:** freeze end of Day 8 (video and deck also due); freeze end of Day 7 (chosen). Pydantic models vs plain dicts. Operator clicks only vs a flagged simulated clock.
- **Reason:** Leave Day 8 for the video, deck and final checks; keep code annotation-free; make a clean-ZIP demo work offline.
- **Owner:** Ojas (approved 2026-12-12).

## 2026-12-12: Day 2 review sequence and clip rule
- **Decision:** backend-distributed-systems writes `docs/architecture-backend.md` (tables, idempotency, WebSocket details); sre-reliability then writes `docs/failure-modes.md` (failure table, SLOs); neither edits `architecture.md`, both link to it. red-team-judge then reviews `architecture.md` and both files, returns text, and the main session saves it to `docs/reviews/day2-architecture.md`. Every evaluation clip is listed with source and licence in `docs/eval-clips.md`; any clip with an unverified source or licence is excluded from the demo and video until confirmed; synthetic or self-recorded clips are the fallback.
- **Options considered:** one combined document; separate documents with `architecture.md` frozen (chosen).
- **Reason:** Keeps the confirmed architecture stable and each owner's file separate.
- **Owner:** Ojas (approved 2026-12-12).

## 2026-12-12: Overlay wording clinician-approved; overlay file created
- **Decision:** Banner strengthened to "not a rating of any hospital, not for real dispatch". Tiers are always shown as "assumed Tn". The overlay has 9 hospitals, no T1 or T0: Kamineni LB Nagar set to T2 (no neurosurgery claim), Mother Teresa Orthopaedic dropped (a specialty hospital, so any tier reads as a judgment), Nakrekal T3 with ED assumed yes. Basis uses fixed "Assumed for demo" wording, never "likely". `data/hospital_tier_overlay.csv` created from these rules; the real hospital file is untouched.
- **Options considered:** 10 hospitals with a T1 and a named specialty hospital (domain-lead draft); 9 hospitals without them (clinician).
- **Reason:** A named hospital next to a tier can be read as a judgment on a real facility; the overlay exists only so matching can be demonstrated.
- **Owner:** trauma-ems-clinician; Ojas to confirm the dropped hospital and the count of 9.
- **Status:** Proposed; Ojas to confirm.

## 2026-12-12: Backend details (Day 2)
- **Decision:**
  - Single worker, with a `t3_` schema of nine tables and no hospitals table.
  - Idempotency key is `event_id`, or `run_id:event_id` for replays.
  - Camera events merge into open incidents at the same or adjacent point within 120 s (ASSUMPTION); REJECTED incidents are not merged into.
  - Every mutating call sends `version`: a mismatch where the target state is already reached returns 200, any other returns 409.
  - Ambulance claim is a conditional update inside the accept transaction.
  - Per-hub `seq` plus `epoch`; bounded queues (100) with disconnect on overflow; snapshot-based recovery.
  - Stage-2 held in memory only.
  - Handoff is an outbox with a whitelist payload.
  - Retention uses `t3_snapshots` with a hold set at confirmation.
  - The demo clock is a background task that writes incident-time `ts` and flags `simulated_motion`.
- **Options considered:** never merge; last-write-wins versions; Stage-2 persisted in a table; inline webhook; unbounded or drop-oldest queues; wipe the DB on every replay. Details are in `docs/architecture-backend.md`.
- **Reason:** safe retries, no silenced real crash, no health data on disk, and the demo path needs no network.
- **Owner:** backend-distributed-systems.
- **Status:** Proposed; Ojas to confirm (open questions 1 to 5 in the file). Also needs `problem.md` 2.1 to say T_dispatch = operator accepts.

## 2026-12-12: Failure modes, SLO gates and the failure demo (Day 2)
- **Decision:**
  - The unattended-alert indicator is dashboard-only: amber at 60 s, red with a sound at 120 s. A server log line is written at each crossing, and `/t3/health` reports `oldest_unconfirmed_age_s` and `operator_clients`. There is no server escalation, SMS or phone call in v1. The escalation chain goes in the README limitations.
  - `eta.py` gets a circuit breaker: after a failure, no live OSRM call for 30 s (ASSUMPTION), then one probe.
  - The failure demo uses a fault-injection endpoint (`POST /t3/demo/fault`, only when `CRASHCARE_DEMO=1`) that makes the precomputed matrix unavailable and OSRM unreachable. The video says the fault is injected. Stopping a real OSRM would show nothing, because the default path never calls it.
  - The `/t3/health` contents, 11 SLO gates (all ASSUMPTION or DERIVED, none measured yet) and a 14-item clean-ZIP checklist, including the offline run, are adopted from `docs/failure-modes.md`.
  - The dashboard vendors any library it needs, or uses none, so it works offline. The ClearPath page loads Leaflet, Chart.js and fonts from CDNs.
  - The overlay firewall is checked by running the gap script with and without the overlay and comparing output hashes.
  - If accepted, the SQLite busy timeout is 2 s instead of 5 s.
- **Options considered:** indicator only, versus indicator plus a server broadcast, versus a full escalation chain with SMS or phone; failure demo by stopping OSRM only, versus fault injection; 5 s versus 2 s busy timeout.
- **Reason:** One person and 9 days cannot build or test real escalation, and a mocked SMS would be theatre. The default demo path never touches OSRM, so only fault injection makes the failure visible. The silent failures that matter most (stale matrix, retention not running, overlay leaking into the headline figure) get checks.
- **Owner:** sre-reliability.
- **Status:** Proposed; Ojas to confirm (open questions in `docs/failure-modes.md` and the Day 2 review).

## 2026-12-12: Day 2 review cuts and fixes
- **Decision:**
  1. All 10 cuts from `docs/reviews/day2-architecture.md` section 2: SQLite only (no Postgres; Docker only if it passes the clean-ZIP checklist); no Stage-2 channel and no `t3_access_log` (the hospital gets a Stage-1 pre-alert only: ETA, level, mechanism, possible-transfer flag); no circuit breaker or live OSRM client; client-driven demo clock; no `t3_replay_runs` (`event_id` idempotency stays, a reset endpoint serves retakes); snapshot purge is a small function, not a table; handoff stub is one row with `simulated: true` and the whitelist test kept; `/t3/health` reduced to about 5 fields and 3 chips; 3 SLO gates (S-1, S-2, S-6); no 409 re-render UI, but idempotent transitions and the conditional ambulance claim stay.
  2. One shared pure function in `rules.py` returns M2 and M3 for "nearest then transfer" vs "direct". The dashboard decision screen and the simulator both call it. The simulator report shows the gain as a function of p and of three overlay scenarios (shipped, all nearest-ED capable, pessimistic), prints the overlay file hash, break-even D and p, and says who chose the tiers. It never prints a single headline gain.
  3. Demo: the failure cut-in is 10-15 s in the video, with the full script in the README. The demo shows M3 next to M2 and includes one case where the rule says "go to nearest, flag transfer".
  4. Amendments: the tech lead adds "Amendments (v1.1)" to `architecture.md` resolving review items 3.2-3.14. The domain lead fixes T_dispatch in `problem.md` 2.1 and A7. The clinician rules on triage colour and `immediate_threat` (default: reclassify as an operational alert level P1/P2/P3 with no clinical detail, and remove `serious` from every live broadcast). Nakrekal `assumed_ed_24x7` is `unknown` in the overlay. Hospital-to-hospital ETAs are added to the matrix. S-4 is relabelled ASSUMPTION.
  5. Clips: the demo and video show only `own` or `synthetic` clips; "confirmed" means the licence allows redistribution; `theme3/scripts/check_clips.py` fails on unregistered or unverified media in the ZIP. If there is no own/synthetic/confirmed clip by the end of Day 3, detection is replayed JSON only, the README says "detection not evaluated", and the S3 claim is removed.
  6. Firewall: the gap script output must be deterministic; `theme3/scripts/check_firewall.py` fails if an "N of M km" figure appears outside problem.md 2.6 (and the allowed log files), if the gap script mentions the overlay, or if two runs differ.
  7. `docs/COMMANDS.md` Day 3-7 rewritten: Day 3 starts with the idea document, then the core service; simulator report and README drafting move earlier.
- **Options considered:** build everything in the architecture and the two new documents before the Day 7 freeze; cut as above (chosen).
- **Reason:** Five build days cannot hold the full design; the cuts protect the critical path (events to incident to confirm to `assign()` to decision screen to timeline), the simulator, the banner and firewall, the clean-ZIP run and the README.
- **Owner:** Ojas (approved 2026-12-12). Supersedes the conflicting rules in `architecture-backend.md` and `failure-modes.md`; the amendments list them.

## 2026-12-12: Clinical content on the operator channel (clinician ruling)
- **Decision:** `/ws/t3`, the DB, the timeline and the handoff carry no patient-level clinical detail. Allowed: alert level P1/P2/P3/UNKNOWN, incident-level `crew_priority` RED/YELLOW/GREEN (one value per incident, no criteria or counts), the operator-ticked boolean `stabilise_first`, mechanism flags, a casualty count and enumerated override codes (CREW_REQUEST_STABILISE_FIRST, ROAD_BLOCKED_OR_ETA_WRONG, HOSPITAL_CALLED_NOT_ACCEPTING, LOCAL_PROTOCOL, OTHER). `triage` is renamed `crew_priority`; `immediate_threat` is replaced by `stabilise_first`. There is no free-text override reason. `serious` is simulation ground truth only, and a test fails if it appears in a payload built from a live incident. The hospital pre-alert is Stage 1 only, with no snapshot; Stage 2 is future work.
- **Options considered:** strip colour and threat from the operator broadcast (rejected: the operator loses the reason for a destination change); keep free text but exclude it from broadcast (rejected: it is still stored).
- **Reason:** The destination rule needs a priority and a routing trigger, not a diagnosis.
- **Accepted risk:** an operator may type patient details into the call-entered location label (free text, length-limited, "place or landmark only").
- **Owner:** trauma-ems-clinician; Ojas approved the default on 2026-12-12.

## 2026-12-12: Architecture v1.1 amendments
- **Decision:** `docs/architecture.md` gains an "Amendments (v1.1)" section that merges the Day 2 review cuts and fixes: ten cuts (6 tables), a shared `compare_destinations()` in `rules.py`, the clinician's ruling above, overlay path and field mapping, own/synthetic clips only, a client-driven demo timer, 3 SLO gates. It lists the rules in `architecture-backend.md` and `failure-modes.md` that it supersedes. Where an amendment conflicts with sections 1 to 11, the amendment wins.
- **Options considered:** edit three documents separately; one amendments list (chosen).
- **Reason:** An implementer should not have to merge three documents.
- **Owner:** tech-lead-architect; approved by Ojas 2026-12-12.

## 2026-12-13: Day 3 decisions
- **Decision:** (1) A19 confirmed: phone-reported alert level defaults to P2, swept P1 to P3. (2) Q9 wording fixed: "pre-alert sends appear as timeline events with no clinical content". (3) `triage`/`immediate_threat` renamed to `crew_priority`/`stabilise_first` in architecture.md 4.2, 4.5, 4.6 in place. (4) Clip rule: detection stays only if `check_clips.py` passes with at least one own, synthetic or confirmed clip by the end of Day 3; detection v0 is time-boxed to 3 hours. (5) The idea document (`docs/idea-doc.md`) states the NH-65 hospital gap only as "capability is unpublished"; overlay and simulator numbers appear only as SIMULATED or ASSUMPTION with p; no invented cost figures.
- **Reason:** Keeps the idea doc inside the evidence firewall and caps detection effort.
- **Owner:** Ojas (approved 2026-12-13).

## 2026-12-13: Day 4 decisions
- **Decision:** (1) Demo detection is replayed JSON only. Detection is an offline prototype and is not evaluated (plumbing tested on two synthetic clips, detector found 0 vehicles, recall and false-alarm rate not measured); S3 claims removed from the docs. No more detection time; optional on Day 8 at most: one own real-traffic clip, vehicle detection only. (2) Starlette handlers confirmed for `theme3/app.py`. (3) `contracts.py` carries a `synthetic` flag for events built from ground-truth boxes; the dashboard and timeline show a "synthetic" badge next to "replayed". (4) AGPL: weights are never committed or shipped; Ultralytics is an optional, separately installed dependency listed in the README; `video-platform` is own work with no licence file yet, and no licence was chosen. (5) The ZIP builder (`theme3/scripts/build_zip.py`) regenerates the two synthetic mp4s and `check_clips.py` must pass on the built ZIP.
- **Options considered:** spend more time on a real-footage detector evaluation (rejected: schedule); keep S3 as conditional (rejected: no clip supports it).
- **Reason:** Protects the simulator, dashboard and README on the critical path, and keeps every public claim backed.
- **Owner:** Ojas (approved 2026-12-13).

## 2026-12-13: Day 5 decisions and review response
- **Decision:** (1) "(c) OpenStreetMap contributors" in the README and the dashboard map footer; README states the ETA matrix came from the public OSRM demo server on 2026-12-13, free-flow car profile, OSM snapshot date unknown. (2) `check_firewall.py` fails on overlay-derived coverage counts ("147 of 150", "6 of 9 hospitals", "60% of the stretch", point ids) in README, idea-doc and files named deck, video, slides or pitch; they may stay in working notes. A manual line is needed on Day 9: read every slide and the video script against the firewall (the script cannot read .pptx or .pdf). (3) Built: `route()` from cached OSRM geometry (`theme3/data/routes_demo.json`, 102 demo routes), the override endpoint (five enumerated codes, no free text, `actor` limited to op1..op99), the simulator (`params.py`, `sim.py`, `report.py`), report in `docs/impact/report.md`. (4) Mid-build review run (clinician and red-team), saved in `docs/reviews/day5-midbuild.md`.
- **Fixed from the reviews:** reason code `life_threat_override` renamed `stabilise_first` and moved above the GREEN branch; `transfer_flag` only when a transfer is expected; reason sentences reworded (assumed tiers, free-flow estimate, "Recommended:", no outcome claims); missing `ed_24x7` no longer counts as open; free-text `actor` removed; re-proposal at crew departure (`depart`); override guard (no 500); tier flag instead of `m2 == m3` in the simulator; report: scenario definitions printed, "pessimistic" renamed "sparse capable hospitals", D = 90 stated on every table, calibration called tuned, break-even equal-weight caveat and share of moved patients worse off, section 7 extended, labels that promised sweeps now say "planned, not run"; README overclaims removed, privacy section added (design, not built), ODbL share-alike noted.
- **Accepted risks / not done (Ojas to decide):** S1 and S2 per arm, the detection-vs-matching split, the detection break-even and sweeps over A6, A15, A16 and scene time are not in the report (Day 6 if time); over-triage is not simulated (stated in the report); crew priority is an oracle (RED or GREEN only; a RED/YELLOW split sweep is not run); no seed-to-seed interval; the designated-hospital tie-break for GREEN is not implemented (clinician advises amending `problem.md` 2.3 rule 2 to drop "GREEN/P3 among T3+"; not yet edited, needs Ojas); a RED designation margin of 0 is suggested but not applied; the Tamil Nadu G.O. (E28) is still unread; Unstop's prior-work rule is not yet recorded; ClearPath-code reuse wording must be reconciled when the dashboard lands.
- **Owner:** Ojas (approved 2026-12-13).

## 2026-12-13: Day 6 decisions
- **Decision:** (1) GREEN/P3 has no designation preference: removed from `problem.md` 2.3 rule 2 and Q8; `rules.py` already did not apply it, a test now pins it. (2) Simulator report extended (see report section 6); all new ranges are ASSUMPTION; detection break-even is a formula only; "over-triage not simulated" kept. (3) E28 (Tamil Nadu order) dropped: no claim, no further effort; the sentence about it was removed from the idea document. (4) Day 6 dashboard and hospital screen built with no external CDN; README reuse table states exactly what is copied from ClearPath.
- **Owner:** Ojas (approved 2026-12-13).

- **Day 6 disclosure outcome (2026-12-13):** a line comparison found no code copied from ClearPath (one shared standard idiom, `c.row_factory = sqlite3.Row`). The wording "reuses ClearPath's dashboard and WebSocket code" in CLAUDE.md, the architecture and earlier decisions is superseded: the README reuse table and the idea document now say the ideas were reused and the code rewritten. Open: the data name of H424 contains "trauma centre (new)" and appears beside "assumed T3" in the UI; review against the no-claims rule.
- **2026-12-13 (Ojas):** H424's display name is "Nakrekal new 100-bed hospital (unverified)" in data, UI and docs; the news claim stays only in the source and notes columns. S1/S2 and ambulance cycle time are not added to the simulator report and are listed under its limitations.
