# Red-team review, Day 2: architecture (CrashCare, Theme 03)

**Date:** 2026-12-12 (Day 2 of 9)
**Reviewer:** red-team-judge (independent; reports to Ojas; read-only)
**Reviewed:** `docs/architecture.md` (confirmed by Ojas), `docs/architecture-backend.md` (proposed), `docs/failure-modes.md` (proposed), against `docs/problem.md`, `docs/decisions.md`, `docs/status.md`, `docs/eval-clips.md`, `docs/reviews/day1-scope.md`, `docs/submission-guidelines.md`, `data/hospital_tier_overlay.csv` and the header and first rows of `data/hospitals_nh65.csv`.
**Spot-checked:** that ClearPath's `index.html` really loads external CDN assets (5 matches for unpkg/jsDelivr/Google in the file; the SRE finding stands); that `theme3/` holds only the NH-65 data scripts and no service code yet; table, row and gate counts (9 tables, 15 failure rows, 11 SLOs, 14 checklist items, 9 overlay rows: all match across the documents).
**Not verified:** the contents of any external source. Nothing here relies on a new outside source. No agent contact or Unstop rule was checked this session (the Unstop prior-work question in problem.md section 10 is still open).
**Approved decisions:** I follow all of them. I disagree with none outright. Where an approved decision creates a risk I say so (items 3.1, 4.2), but I do not treat it as overridden.

---

## 0. Verdict in six lines

1. The design is coherent and unusually honest: one critical path, a pure `assign()`, precomputed ETAs first, health data kept off the general channel, and every number in the three documents I checked carries a label. The overlay banner, the firewall and the "replayed / simulated_motion / stub" flags are the right instincts.
2. The risk has moved from "no design" to "too much design for 5 build days". The two new files add roughly 9 tables, 15 failure modes, 11 SLOs, a health endpoint, a breaker, a fault endpoint, a retention job, an outbox, a demo clock, and a 14-item checklist, all due before a freeze at the end of Day 7. Nothing in `theme3/` is built except data scripts.
3. The biggest honesty problem is not in the new files. It is that the overlay is *engineered* to make the nearest ED not capable (decisions.md and problem.md say so for Nakrekal), and the simulator will run on that overlay. The Impact headline would then return a gap that we chose. The firewall protects the "N of M km" figure, not the simulated M2 gain.
4. The demo needs a counterfactual ("nearest, then transfer" vs "direct") that exists in no contract. And the SRE failure demo is scripted at about 90 s inside a 2-minute video (20 s problem, 70 s solution, 30 s impact).
5. Three contradictions need an owner today: T_dispatch wording (problem.md 2.1 and A7 are unchanged), "no health data on `/ws/t3`" against the full Incident carrying `triage` and `immediate_threat`, and "never shown unblurred" / "no raw video stored" against `clip_ref` playing a shipped clip in the dashboard.
6. Score: 64 of 100 (plan-implied, nothing running), up from 53. Most of the gain is paper: Feasibility, Technical soundness and Scalability documents now exist. PoC and Demo are unchanged in substance and carry the risk.

---

## 1. Score out of 100 (official marking), as it stands now

"Plan-implied": the documents are scored as if executed as written; no code runs yet.

| Criterion | Max | Day 1 | Now | Reason |
|---|---|---|---|---|
| Impact | 25 | 16 | **15** | The chain from feature to interval to outcome is clear and the ablation is good. But the hoped-for real-data anchor came out as "0 to 100%" (honest, but it means p is not anchored), and the demo overlay sets p by construction. The in-demo counterfactual does not exist in the contracts. One point lost for the unanchored p. |
| PoC | 20 | 11 | **12** | Clean-ZIP checklist, offline plan and ETA-first design are good for "runs from the ZIP". But no service code, no detector, no confirmed clip, and scope grew since the Day 1 cut list. |
| Novelty | 10 | 5 | **6** | The PIB-sourced "nearest designated is a payment status, not capability" line is sharper and defensible. Still unproven on real data (no confirmed tier in 497 rows) and the shared timeline is conceded. |
| Technical soundness | 10 | 5 | **8** | Idempotency, merge rule, write-then-broadcast, snapshot recovery, outbox, bounded queues, honest limits (F-table section 6). Lost points: overbuild, unresolved contradictions across three files, and a few mislabels (3.8). |
| Problem and evidence | 10 | 8 | **8** | Stretch chosen, data gap reported honestly, 34 evidence rows. Hospital capability is unpublished; crash counts are one news article. |
| Feasibility and pilot plan | 10 | 2 | **7** | Section 8 now exists: sponsor, shadow mode, go/no-go criteria, cost lines marked "to be quoted". Lost: nobody contacted, thresholds are all ASSUMPTION A18. |
| Demo | 10 | 5 | **5** | Still no script. The only scripted demo (failure demo, about 90 s) cannot fit the 2-minute budget next to the novelty demo. |
| Scalability and cost | 5 | 1 | **3** | Section 8.4 and 8.5 give scales/does-not-scale lines. No per-stretch figure (correctly, none invented). |
| **Total** | **100** | **53** | **64** | Realistic ceiling with the fixes below: about 72 to 76. |

### Top 3 fixes, ranked by marks gained

**Fix 1: Make the "nearest vs capable" comparison and the simulator headline robust to the overlay.** Estimated gain +4 to +6 (Impact +3, Novelty +1, Demo +1 to +2). Effort: about 0.5 to 1 day.
- Add one shared pure function (for example in `rules.py`) that returns, for one incident and one scene point: M2 and M3 if sent to the nearest, and M2 and M3 if sent direct, using the section 2.4 delays (A11 stabilise-and-refer, transfer leg). The dashboard shows it on the decision screen; the simulator calls the same function. Today the transfer arithmetic lives only in `sim.py` (architecture.md section 8), so the "dashboard and report cannot disagree" claim covers the destination choice but not the minutes.
- In the simulator report, show the gain as a function of p (the share of serious casualties whose nearest ED is not capable) and of the overlay, not as one number: run at least three overlay scenarios (the shipped 5 T2 / 4 T3, all nearest-ED capable, and a pessimistic one), and print the break-even D and p. Stamp every table "SIMULATED, assumed tiers (9 hospitals), p = x".
- The README sentence for the headline should read "if p is x, the simulated gain is y; p on NH-65 is unpublished (0 to 100%)", never "CrashCare reduces M2 by y".

**Fix 2: Re-plan the five build days around a cut list, and time-box detection.** Estimated gain +4 to +6 (PoC +3, Demo +1, Technical +1 to +2), mostly by avoiding an unfinished demo. Effort: about 1 hour of decisions; section 2 below has the list. Without it, Day 7 holds the README, the simulator report, the clean-ZIP run on a second machine, the failure-demo rehearsal, the SLO runs and four backend test suites.

**Fix 3: Rewrite the demo budget now, and put the failure demo in a 10 to 15 s cut-in (the full 8-step script goes in the README).** Estimated gain +2 to +3 (Demo +2, Technical +1). Effort: 1 to 2 hours. The 70 s solution segment must hold: replayed detection, operator confirm, the decision screen with nearest vs recommended and the counterfactual, the hospital pre-alert, and the banner. The failure-modes section 5 script alone is "about 90 s".

**Cheap fix 4 (1 to 2 hours, protects Technical marks):** one "Amendments to architecture.md" section (see 3.12) so the frozen contracts and the two new files stop disagreeing.

---

## 2. Can one person build this by the end of Day 7?

**Short answer: no, not all of it.** The build days to freeze are Day 3 to Day 7 (13 to 17 Dec): five days, and Day 3 also owes the idea document. Treat "one person" as Ojas plus agents that propose; per CLAUDE.md Ojas writes the structure and every line still has to be run and tested by him. The effort labels below (S, M, L) are my judgement, not measured.

**What the documents ask for before the freeze:**

| Area | Items | Size (judgement) |
|---|---|---|
| Core | app, contracts validation, `db.py`, 9 tables, hub with `seq`/epoch/heartbeat, incidents state machine, `assign()`, `rules.py`, `eta.py` | L |
| Data | ETA matrix (150 points x bases x hospitals), `routes_demo.json`, ambulances (synthetic), overlay loader | M |
| Detector | clone video-platform, 2 rules, eval clips (none collected), blurred snapshots, event JSON | L, and the least de-risked |
| Simulator | `sim.py`, `params.py`, `report.py`, sweeps, CRN, break-even | L (carries 25 marks) |
| Screens | operator dashboard (decision screen, timeline, health strip, offline map), hospital screen | L |
| Backend extras | idempotent replay with run ids, merge rule, versions and 409, ambulance claim, superseded assignments | M |
| SRE extras | circuit breaker, fault injection, 15 failure modes, health endpoint with about 11 groups, retention job, outbox, demo clock, 11 SLO measurements | L |
| Finish | README (8 sections plus disclosure), clean-ZIP on a second machine, architecture diagram, tests, idea document | M |

**What to cut first, in order (each one is a decision for Ojas; none changes the Theme 03 story):**

1. **Postgres support and the Docker path as a supported route.** `db.py` that must work on two engines doubles DDL and test work, and one of them will never be run by a judge from the ZIP. SQLite only, venv as the primary run; Docker only if it passes C9, otherwise say "untested". (Saves M.)
2. **The Stage-2 channel, or all of it except a static scripted screen.** Stage-2 is the only health data in the system, the reason for the access log, the memory-only rule, the token and several tests. A hospital screen with Stage-1 (ETA, level, mechanism, "possible transfer" flag) shows the shared-timeline claim. If Stage-2 is cut, `t3_access_log` and the Stage-2 leak test can go too, and the privacy risk falls with it. (Saves M; removes the largest privacy surface.)
3. **The circuit breaker, the live OSRM client, and `osrm_off`.** The ZIP will not ship OSRM, the default path never calls it, and the failure demo only needs `matrix_off` falling to straight line with the ESTIMATE badge. A breaker protects a path nobody runs. (Saves M; also removes F1's breaker spec and the `eta.osrm_*` health fields.)
4. **`demo_clock.py` as a server task.** Replace it with a client "auto-advance" button that calls the same `advance` endpoint on a timer, with a `sim_minutes` field so `ts` carries incident time. No pause/speed endpoint, no stuck-clock failure mode (F10), no background task. (Saves S to M.)
5. **`t3_replay_runs`, the `X-Replay-Run` header, `--run` resume and the rebasing offset (F9).** Keep `event_id` idempotency (cheap, and it is the visible proof); for video takes use `POST /t3/demo/reset` and replay from the start. (Saves S, removes a known gap in F9.)
6. **`t3_snapshots` and the hold machinery as a table.** If the ZIP ships a few sample blurred images, the retention job proves nothing a judge can see. Keep a 20 to 30 line purge function (age, and "incident confirmed" read from the incident), a test with `RETENTION_HOURS=1 min`, and a README statement. Or mark retention "designed, not built" and say so. (Saves S to M.)
7. **Outbox bookkeeping (`attempts`, `next_try_at`, `delivered_at`, webhook with backoff) and F14.** For a stub that always logs, write one `t3_handoff` row with `simulated: true` and the payload whitelist and its leak test. Keep the whitelist test; drop the retries. (Saves S.)
8. **The health endpoint from about 11 groups to about 5 fields, and the strip from 6 chips to 3** (ETA SOURCE, TIERS: ASSUMED, LIVE/STALE). (Saves S.)
9. **SLO measurement from 11 gates to 3** (S-1 event to screen, S-2 confirm to proposal, S-6 DB-outage invariant). The others are labelled ASSUMPTION and nobody will check them; measured gates with "n = ..." are worth more than eleven stated ones. (Saves S.)
10. **`version` + 409 + `already_applied` UI on every mutating call.** One operator in the demo. Keep the idempotent state transition (a transition to the state already reached is a no-op) and the conditional ambulance claim; skip the 409 re-render UI and the `conflict` timeline kind. (Saves S.)

**Do not cut (the critical path and the marks):** events -> incident -> confirm -> `assign()` -> decision screen with nearest vs recommended and the counterfactual -> timeline; the simulator; the overlay banner and firewall; the clean-ZIP run; the README. **Keep (small, high value):** the offline map as a plain SVG polyline (no library, so no vendoring); idempotency by `event_id`; the `replayed` / `simulated_motion` / `assumed Tn` flags; the unattended-alert colours (dashboard only).

**The detector deserves a decision today.** `video-platform` is not cloned, `eval/` does not exist, and `docs/eval-clips.md` is empty. If there is no confirmed, own or synthetic clip by the end of Day 3, detection in the demo is replayed JSON only, the README says "detection not evaluated; recall and false-alarm rate not measured", and the S3 sentence is removed. Do not carry an unmeasured S3 into the deck.

**Day 7 is overloaded.** Architecture.md puts the failure demo, clean-ZIP test, README and simulator report on Day 7; backend adds four test suites; SRE adds a second-machine run, two rehearsals and SLO measurement. Day 6 holds the whole dashboard, the hospital screen, the sweeps and, per SRE, the fault endpoint, breaker and strip. Move the simulator report and README drafting earlier, or accept the cuts above.

---

## 3. Consistency across the three documents, problem.md and decisions.md

Format: location, contradiction, suggested resolution.

| # | Locations | Contradiction | Fix |
|---|---|---|---|
| 3.1 | problem.md 2.1 (`T_dispatch` row) and A7 (section 5) vs architecture.md 4.2/section 9, decisions.md (2026-12-12) | problem.md still says "assigned **and its crew is notified**" and A7 still says "Tech lead to confirm". The decision is "operator accepts the assignment". The backend file flagged it (B-9, decisions Status line); it is not fixed. A second effect: with `T_dispatch` at operator accept, the demo has no crew-notification step, and the handoff stub is *called* the notification. A real 108 "vehicle assigned" step has one. | Domain lead updates 2.1 and A7 today. Add one line: in the simulator both arms use the same call-handling-to-dispatch value (A4), so the definition cannot bias M1 between arms. Do not describe the stub as "crew notified". |
| 3.2 | architecture.md section 6 last bullet and A-3 vs failure-modes.md section 5 | A-6 says failure demo = "kill OSRM" and calls it a stretch; failure-modes says that shows nothing and needs `POST /t3/demo/fault`. decisions.md adopted the fault endpoint. architecture.md (confirmed) was not amended. | Add to the amendments section (3.12). |
| 3.3 | failure-modes.md section 5 ("about 90 s") vs submission-guidelines.md (video 2 min: about 20 s / 70 s / 30 s) and problem.md section 3 ("stretch: one degradation") | The failure demo is scripted at a length that is most of the whole video, and problem.md still lists it as stretch. | Cap it at 10 to 15 s in the video; full script in README. Record the change in decisions.md. |
| 3.4 | architecture.md 5 ("No health data on this channel") and 4.2 (Incident has `triage`, `immediate_threat`, `serious`) vs 5 (`incident.updated` = "full Incident") and problem.md Q9 (triage colour is a **Stage-2** field) and backend `t3_incidents.doc` ("full Incident") | The operator channel and the DB carry triage colour and the immediate-threat flag. Q9 classes triage colour as Stage-2 (health) data. Backend says "no health data touches disk, the timeline or the handoff log". Also `Assignment.inputs.triage` is broadcast by `assignment.updated`, and the reason text is built from `inputs`. | Either reclassify triage colour and immediate-threat as operational routing inputs (clinician to say yes or no; they carry no age, sex, injury or vital sign) and reword to "no patient-level clinical details on `/ws/t3`", or strip them from the operator broadcast. State which in architecture.md 5. Also keep `serious` out of any live broadcast (simulation ground truth). |
| 3.5 | architecture.md 4.1 (`clip_ref`: operator views a shipped sample clip) and 2 vs eval-clips.md (line 3: "never shown unblurred"), problem.md 3 item 10 ("no raw video persisted") | The demo plays a clip in the control room, which the register says must never be shown unblurred. The ZIP would ship the clip. | Decide: the demo dashboard plays only `own` / `synthetic` clips, or a blurred version. Say plainly in the README that the demo ships clips and the product would not store them. |
| 3.6 | architecture.md 5 (`prealert.status` = `{incident_id, hospital_id, stage, sent_at}`) vs failure-modes F7 (needs `delivered_to` or "queued_no_client") | The F7 fallback ("telephone the hospital") cannot be shown without a field the contract lacks. | Amendment: add `delivered_to`. If Stage-2 and the hospital channel are cut (2.2 above), this becomes moot. |
| 3.7 | architecture.md 5 (REST list: `GET /t3/snapshot`, `/t3/incidents`, `/t3/health`) vs backend (`GET /t3/hospital/{id}/snapshot?token=`, `GET /t3/snapshots/{ref}`, `GET /t3/incidents/{id}`, `POST /t3/demo/reset`, `/t3/demo/clock`) vs failure-modes (`POST /t3/demo/fault`) | The hospital channel snapshot endpoint, the image endpoint and three demo endpoints are in no contract. B-8 question 4 asks Ojas to accept them. | Accept the first two, list all in the amendments; mark demo endpoints `CRASHCARE_DEMO=1` only. Note: `GET /t3/snapshots/{ref}` has no auth listed (see 5.4). |
| 3.8 | failure-modes.md S-4 ("2 s is SOURCED in A-6") | The 2 s OSRM timeout in A-6 is a design constant, not a sourced value. Labelling it SOURCED breaks the "every number has a source or the word assumption" rule in a file that otherwise follows it well. | Relabel ASSUMPTION. |
| 3.9 | architecture.md 3 (tier overlay at `theme3/data/tier_overlay.csv`, columns implied as `tier`) vs the actual file `data/hospital_tier_overlay.csv` (`assumed_tier`, `assumed_ed_24x7`, `assumed_designated`, `status`) vs failure-modes C1 (`data/hospital_tier_overlay.csv`) and architecture.md 4.4 (`designated` = `pmjay_empanelled == "yes"`) | Path and schema differ; the loader mapping is undefined: the overlay supplies `assumed_designated` and `assumed_ed_24x7`, which the real file's `designated` and `ed_24x7` fields never get. Also the matrix target set "all CSV rows with `ed_24x7 != "no"`" is about all 497 rows (all unverified), though only 9 can ever be N or C. | Fix the path in A-3, state the field mapping (overlay overrides `tier`, `ed_24x7` and the designation flag in memory only, with `tier_label` = "ASSUMPTION/synthetic"). Size the matrix to overlay hospitals plus any sourced-ED hospitals. |
| 3.10 | architecture.md 6 (matrix: sources = crash points + bases; targets = hospitals + crash points) vs problem.md 2.6 ("T_NC = re-dispatch plus the N to C transfer leg") | The transfer leg needs hospital-to-hospital ETAs. They are not in the matrix, so the baseline arm cannot be computed from the shipped file. | Add hospitals as sources (9 x 9 for the overlay set is tiny). Check this before Day 5. |
| 3.11 | architecture-backend.md 2.2 ("frame time, not arrival time, so replay speed does not matter") vs 4.1 (window divided by replay speed) | The first sentence is only true because of the division in 4.1. | One-line fix. |
| 3.12 | architecture.md header ("proposed; Ojas to confirm") vs decisions.md, CLAUDE.md (confirmed); backend file claims "does not change" it but lists 6 disagreements; SRE adds the fault endpoint, health fields, `prealert.status` field | A confirmed, frozen contract plus two files that each amend it, with no single list. An implementer must merge three documents. | Add "Amendments (v1.1)" to architecture.md listing: `superseded` status, hospital snapshot and image endpoints, demo endpoints, `delivered_to`, `ts` = incident time under the demo clock, `demo_clock.py` and the new tables in the layout, health endpoint fields, overlay path and mapping, whether `triage` is on the operator channel. Update the header status. |
| 3.13 | decisions.md ("reuses ClearPath's dashboard and WebSocket code, with disclosure") and CLAUDE.md vs architecture.md 2 ("Pattern, rewritten", "Not imported") | One says reuse of code, the other says rewritten patterns. The disclosure must match what actually happens. | Decide at commit time; the README table copies A-2. If any line is copied, say "copied and adapted from ClearPath `hub.py`/`db.py`, commit hash". |
| 3.14 | decisions.md busy timeout (2 s "if accepted") vs backend B-1 (5 s) | Still open. | Accept 2 s (see 7). |

Counts that **do** agree: 9 tables (decisions, backend), 15 failure rows, 11 SLOs, 14 checklist items, 9 overlay rows (five T2, four T3, verified against the CSV), 497 hospital rows.

---

## 4. Honesty and overclaim risks

**4.1 Overlay and banner: good, with three gaps.**
- The banner wording is strong ("DEMO ONLY: hospital tiers are ASSUMED, not verified, and are not a rating of any hospital. Not for real dispatch."), and the `assumed Tn` label rule and the fixed `basis` wording are clean.
- *Gap 1: the overlay is shaped to produce the demo.* decisions.md says Nakrekal is T3 because "the demo needs one nearest-ED that is not assumed-capable", and problem.md says five T2 / four T3 means "the nearest ED is often not the assumed-capable one". That is honest about intent, and it is exactly why the simulator must not present its gain as a finding (Fix 1). A judge will ask "who chose the tiers?"; the answer must be on the results page, not only in problem.md.
- *Gap 2: Nakrekal `assumed_ed_24x7 = yes`.* The overlay basis says "tier unknown", but it asserts a 24x7 ED for a hospital whose opening is only pre-inauguration news. The text "says nothing about opening" is not true of a yes in a column. Either use `unknown` and let the demo's nearest ED come from another T3, or keep the yes and say in the README that the field is an assumption for that row.
- *Gap 3: 9 real, named hospitals on screen.* Clinician approved. The remaining risk is a cropped screenshot or deck slide without the banner. Add the banner to exported images and to the video lower-third for the whole decision-screen segment.

**4.2 The firewall.** The hash check (F12c) proves the gap script does not read the overlay. It does not cover the simulator, the README sentences, the deck, or a future edit that merges overlay tiers into `nh65_gap.py`'s input. Add: (a) the simulator report header prints the overlay file hash and "tiers: ASSUMED, 9 hospitals"; (b) output of the gap script must be byte-deterministic (no timestamps), or the hash test will fail for the wrong reason; (c) a grep test over README, deck text and the idea document for any "N of M km" figure outside problem.md 2.6. Also note: the real-file figures (150 of 150 km, 90 of 150 km) are DERIVED and both versions are reported; the idea document must say "unpublished", as decisions.md already recommends.

**4.3 Simulated and replayed labelling.** The flag set is complete: `replayed`, `simulated_motion`, `tier_labels_synthetic`, `simulated: true` in the handoff payload, "demo timing, replayed" for M1. Two risks remain.
- `ts` fields hold *incident time* while the demo clock runs (backend 4.2), so a screenshot of the timeline can show "14 minutes" that took 14 real seconds. The UI must show the "simulated" label next to every duration it computes from `ts`, in the video too.
- The live timeline's M1 in the demo measures how fast Ojas clicks. The label "demo timing, replayed" is right; do not put that M1 in any slide next to simulator output.

**4.4 Numbers without a source or label.** I found none unlabelled in the three documents except the S-4 "SOURCED" mislabel (3.8). Checked and fine: merge window 120 s, breaker 30 s, queue 100, flood 20 per 60 s, retention 10 min, 60 s / 120 s unattended, speed 60, straight-line 60 km/h x 1.3, SLO targets (all ASSUMPTION). Two to tighten: the "up to 0.5 km of snapping error" in architecture.md 3 is DERIVED from a 1 km grid and should say so; "S-5 35 s" is DERIVED correctly. Also the phone-reported alert level (P1/P2/P3) distribution is not in the simulator parameter table (problem.md 2.4): it chooses between the 30-min and 20-min caps, so add it as an assumption with a sweep.

**4.5 SLOs are gates, not claims.** The SRE framing ("n = a few dozen, p99 is the maximum") is honest. Keep it out of the README as promises. If any SLO number appears in the deck, label it "measured on n = x replayed events on one laptop".

**4.6 Detection claims.** If no confirmed clip exists, the README must not carry a recall figure or an S3 figure (see 2). A false-alarm rate from staged clips is not a false-alarm rate for NH CCTV at night.

**4.7 Degraded ETAs.** On straight-line ETAs (60 km/h assumption) the 20 and 30 minute caps can still decide the destination (F1: "the destination can change"). This is advisory and flagged, which is acceptable. Add one line in the reason text: "bypass decision made on estimated ETAs".

---

## 5. Privacy and ethics (Redmon lens)

**5.1 Stage-2 health data.** Memory-only per hospital hub, never in timeline, handoff or access log (field names, size and 12 hex of a hash only): a good design. Three caveats. (a) See 3.4: triage colour and immediate-threat are outside this protection today. (b) Free text leaks around the design: the mandatory override `reason`, the `label` field of a call-entered location, "mechanism text" in Stage-1, and the Assignment `reason`, are all stored in `doc` and the timeline. An operator will type "not breathing". Use enumerated reasons plus a short free text that is excluded from the broadcast, or warn in the form and treat it as sensitive. (c) The simplest mitigation is the cut in 2.2 (no Stage-2 in v1).

**5.2 Snapshot retention and legal hold.** The 24 h rule for unconfirmed or rejected is clear and testable. The weakness is "hold = 1 on confirm": every confirmed incident's snapshot is kept indefinitely, release is "manual SQL", and no period is stated (A13 is ASSUMPTION and "until reset" in the demo). That makes a legal hold the default for everything confirmed, which is not purpose limitation. Better: confirmed snapshots are retained for a stated period (ASSUMPTION, set with the deployer, not less than the deployer's medico-legal need), a hold extends it on a recorded request, and the access log records who requested it. Also the backend stores what it is given and never verifies blur; a test that the shipped sample snapshots are blurred (checked by a person, noted in the register) is the minimum. DPDP Act obligations remain unverified; keep that sentence in the README.

**5.3 Access log.** `t3_access_log` records `actor_id` "operator" for snapshot and image views and has no authentication behind it, so it cannot say *who*. An audit log that cannot attribute is a log of events, not of accountability; call it an "access event log" and say in the README that attribution needs real operator accounts. `override_log.by` is the same: free-typed names.

**5.4 Token in URL.** The mitigations are right for a demo (`--no-access-log`, app log without query strings, token checked before accept). But the token is `sha256(HOSPITAL_TOKEN_SALT + hospital_id)[:16]` with the salt printed in the README, so anyone can compute any hospital's token. It is not a secret; it is a typo guard. The README must say "no authentication in v1" and must not use the phrases "secured", "authenticated" or "access-controlled". The browser also keeps the token in history and on any Referer; `/ws/t3`, `/t3/health` and `GET /t3/snapshots/{ref}` have no auth, so a confirmed-incident image is fetchable by anyone who can reach the port. Bind to localhost by default and say so.

**5.5 Clip register.** State today: no clips, no `eval/`, `video-platform` unrecorded. Is "unverified clips excluded from the demo and video" enforceable? Partly.
- Enforceable by script (add `theme3/scripts/check_clips.py`, run in C1): parse the register table; every `source_clip` in `events/*.json` and every media file in the ZIP must appear with status `confirmed`, `own` or `synthetic`; fail on any unregistered or `unverified` file; fail if `clip_ref` points outside that set.
- Not enforceable by script: screenshots, the video, the deck, and what Ojas plays during a live demo. Add a manual checklist line for each, signed off on Day 8.
- Two gaps in the rule itself. (1) "confirmed" is defined as "licence read and allows use"; redistribution inside a ZIP on Google Drive is a different permission from evaluation use. Change to "allows redistribution". (2) The rule excludes unverified clips from the *demo and video* but not from *evaluation*: a recall figure in the README from clips whose licence is unknown can still be published. State "evaluated on N clips not redistributed" and list their sources in the register anyway.
- Real crash clips show real victims. Even a confirmed licence does not settle dignity. Prefer `own` / `synthetic` for anything shown, which also fixes 3.5.

**5.6 Function creep.** Purpose limitation is in problem.md 3 item 10 and the architecture has no export, no identity, no plate or face fields. Good. One line to add to the README: location plus time plus camera id is itself a record; metadata retention "until reset" in the demo, real period unset (A13).

---

## 6. Novelty and demo

**Does the architecture let the demo show "nearest vs capable" convincingly in 2 minutes?** Mostly yes, with one missing piece and one budget problem.
- *Supports:* a decision screen with nearest, recommended, ETA difference and a reason sentence built from `inputs` (A-4.5), the banner on every screen, replayed events, a flagged simulated ambulance. That is the Day 1 "best demo moment" minus the counterfactual.
- *Missing:* the divergent timelines (direct vs nearest, stabilise, transfer) that make the referral cost visible. No contract returns it (see Fix 1). Without it the viewer sees a longer drive to a "capable" hospital with only text to say why that is better, which looks like a cost.
- *M3 must be on screen.* Show the first-hospital delay (+B min) next to the M2 saving; hiding it would be the one honest-looking mistake that a skeptical judge catches.
- *Show a case where the rule says no.* One of the two incidents should be "cap exceeded, go to nearest, flag transfer, pre-alert the capable hospital". It proves the rule is not "always bypass", and it is cheap (the logic exists).
- *Budget:* 20 s problem, 70 s solution, 30 s impact. Suggested 70 s: replay and confirm (15 s), decision screen with the two-timeline comparison and the banner (35 s), pre-alert and shared timeline (10 s), failure cut-in (10 s). Impact 30 s: SIMULATED table with p and the sensitivity band. Hard parts live: replay, assign and route from the shipped matrix, and the fault injection are all real code paths.
- *Novelty on screen:* the one sentence "NHAI says nearest; PM-RAHAT says nearest designated, a payment status; we define capable and measure it" belongs in the first 20 s. Demonstrate it with the 497-row table showing 0 confirmed tiers (the unpublished-capability finding) before the overlay appears, so the audience knows the overlay is a stand-in.

**Does the Day 5 simulator reuse `assign()` as claimed?** Largely yes for the *destination decision*, not for the *minutes*.
- Yes: `assign()` is pure with `mode` and `params`; arms 1 and 2 use `mode="nearest"`, arms 3 and 4 `mode="capable"`; the same `eta_matrix()` output. Caps, margins and designation tie-break are in `params`, so section 2.4 sweeps need no second implementation of the rule.
- No (partly): the stabilise-and-refer delay, transfer leg, scene time and handover are applied in `sim.py` only. Put them in one shared function (Fix 1) or "the dashboard and the report cannot disagree" is false for the numbers a judge reads.
- Missing data: hospital-to-hospital ETAs (3.10).
- Runtime: 1,000 crashes x 20 seeds x 4 arms is 80,000 `assign()` calls per parameter setting; with one-at-a-time sweeps over about 25 settings that is about 2 million calls in Python (my arithmetic from problem.md 2.4, not measured). The destination depends only on the scene point (150 values) and the level, not on the ambulance, so memoise the destination part, or split `assign()` into "choose ambulance" and "choose destination". Purity makes this safe. Decide before Day 5, not on it.
- Unlisted parameter: the alert level the operator assigns for phone-reported crashes (P1/P2/P3) (4.4).
- `assign()` takes `incident.serious` only through the simulator, and `mode="nearest"` returns the nearest T3+ (generous to baseline, as problem.md says); keep that stated in the report.

---

## 7. Open questions for Ojas: my answers

**architecture.md section 9 (items 1 to 6, all decided on 2026-12-12; stated here only where I add something):**
1. Overlay: **yes**, as approved. Add the Nakrekal `ed_24x7` wording fix (4.1) and the "who chose the tiers" line on the results page.
2. Dicts and hand validation: **yes**.
3. No T0 for manual incidents outside simulation: **yes**. The tradeoff is that a real pilot's M1 needs T0 from the 108 call record; say so in README limitations.
4. Demo clock: **yes, but client-driven** (2.4), not a server task.
5. Freeze end of Day 7: **yes, and only with the cut list**; otherwise move it to Day 8 morning for fixes only.
6. Offline map: **yes**, plain SVG, no library.

**architecture-backend.md section 8:**
1. Auto-merge, W = 120 s ASSUMPTION, same or adjacent point, rejected not merged: **yes.** One camera firing repeatedly on one crash is the likely case and flooding the operator costs S3. Keep the window one constant and report it. Drop the "related incident banner" if time is short.
2. Stage-2 in memory only: **yes** (and see the stronger option: no Stage-2 in v1).
3. `--no-access-log` for the demo: **yes**, necessary but not sufficient (5.4): also no query strings in the app log, and bind to localhost.
4. Additions: **yes** to the hospital snapshot endpoint, `POST /t3/demo/reset`, `superseded`, and `t3_access_log` if Stage-2 stays. **No** (defer) to `t3_replay_runs`, a server `demo_clock.py`, and `t3_snapshots` as a table (2.5, 2.4, 2.6).
5. Unconfirmed indicator in the dashboard only: **yes.**

**failure-modes.md and decisions.md (2026-12-12 SRE entry):**
- Indicator only (amber 60 s, red 120 s), no server escalation: **yes.** A mocked SMS would be theatre. The README limitation must say plainly that if no screen is open, nothing notifies anyone.
- Circuit breaker: **no** (cut, 2.3).
- Fault-injection endpoint: **yes, one flag** (`matrix_off`) behind `CRASHCARE_DEMO=1`, video says "fault injected".
- `/t3/health` contents and 11 SLO gates: **reduce** (2.8, 2.9); keep the status/reasons, db, eta mode, overlay flag, retention last run.
- Vendored libraries: **yes, by using none** (SVG).
- 14-item clean-ZIP checklist: **yes**, keep all. It is the cheapest insurance on 20 PoC marks; do the second-machine run once, on Day 7 morning, not at the end.
- Overlay firewall by hash: **yes**, with the additions in 4.2.
- Busy timeout 2 s: **yes** (trivial). Also keep the test that no healthy client disconnects during a DB stall.
- Overlay count of 9 and the dropped specialty hospital (decisions.md, Status "Ojas to confirm"): **yes**.

---

## 8. Day 1 items: status

Closed since Day 1: stretch picked (NH-65); tiers confirmed; feasibility, pilot and cost written (problem.md 8); simulator moved to Day 5; M3 added; night as a slice; README replaced with disclosure planned; PIB wording corrected; scope cut list accepted; hospital data task done and honestly reported.
Still open: the Unstop prior-work, IP and AI-use rules (problem.md section 10); `video-platform` origin, licence and commit; third-party licence check for any detector weights (Ultralytics); a demo script; a real eval-clip set; the DPDP Act check.

---

## 9. Final-checklist items to carry forward (Day 5 and later)

- README: 8 sections; disclosure table copied from architecture.md A-2 and corrected for 3.13; banner text at the top; limitations section (no real auth, no escalation, no 108 integration, assumed tiers, free-flow ETAs, unmeasured detection if applicable).
- ZIP: no `.db`, no unregistered clips (script from 5.5), `eval-clips.md` complete, no real victim imagery in the ZIP or deck.
- Video: 2 min, banner visible during the whole decision-screen segment, "replayed", "simulated" and "fault injected" labels visible, results shown with p.
- Results page: "SIMULATED, assumed tiers", overlay hash, p, break-even D, and the sentence about who chose the tiers.

---

**status.md entry (one line):**
`- 2026-12-12 red-team-judge: Day 2 architecture review of architecture.md, architecture-backend.md and failure-modes.md; score 64/100 (Day 1: 53), top fixes: overlay-robust counterfactual and p-based sim report, scope cut list for the Day 7 freeze, demo budget with 10 to 15 s failure cut-in (docs/reviews/day2-architecture.md)`
