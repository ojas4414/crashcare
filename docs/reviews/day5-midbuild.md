# Day 5 mid-build review (2026-12-13)

Two independent reviews, saved by the main session (the reviewers were read-only or text-only). Findings and what was done about them are in `docs/decisions.md`, "Day 5 review response".

---

## Part A. trauma-ems-clinician: medical correctness of rules.py, report.md, params.py

Summary. The destination logic in `choose_destination()` matches the approved table for RED and YELLOW, including the caps, the stabilise-first override and the designation margin. Three spec mismatches: GREEN has no designation preference (6); a GREEN or `mode=nearest` incident with `stabilise_first` never reaches the override branch (5); `ed_24x7` defaults to "yes" when missing (7). Several reason sentences state things that are not true or not supported. No outright blockers; finding 1 is the closest.

**A. Reason sentences and codes (`rules.py`)**
1. [should fix, high] `reason_code` "life_threat_override" discloses a clinical finding (2.3: `stabilise_first` names the routing action, not the finding). Rename to `stabilise_first`; update `choose_destination`, `sentence`, tests, dashboard mapping.
2. [should fix] The stabilise-first sentence always says "transfer flagged"; when the nearest ED is T1/T2 `transfer_flag` is False. Make the tail depend on `transfer_flag`.
3. [should fix] `designated_preferred` wording is false ("Nearest capable hospital ..."); it is a designated T2+ hospital up to the margin beyond the nearest capable one. Reserve "Nearest capable" for `capable_within_caps`.
4. [should fix] "transfer avoided" asserts an outcome (use "no inter-hospital transfer expected"); imperatives from a recommending tool (start with "Recommended:"); "Priority GREEN" is used for a provisional level from P3 (use "Crew priority GREEN" when final, "Alert level P3 (provisional)" otherwise); "is itself capable (T2)" and "No capable hospital is available" present assumed tiers as fact and imply live availability (say assumed-tier; "no T2-or-above hospital is in the ETA data"); write ETAs as "about N min (free-flow estimate)".
5. [should fix] GREEN and `mode=nearest` bypass the stabilise-first branch: no pre-alert to a capable hospital. Move the `if stabilise:` check above the GREEN and mode checks, or set `prealert` there.
6. [should fix, spec mismatch] 2.3 designation rule 2 includes "GREEN/P3 among T3+" at C + 15; the code skips designation for GREEN. Clinician's view: keep the code and amend the spec (a payment-status detour for a minor injury has no clinical benefit); record in decisions.md.
7. [should fix] `h.get("ed_24x7", "yes")` treats a missing field as open. Safe default: `== "yes"`. Latent, seed data is complete.
8. [note] Caps, margin, UNKNOWN to YELLOW, P1 to RED, T1 as T2+, pre-alert targets are all correct.

**B. Report wording**
9. [should fix] Sections 3, 4, 5 hide D = 90, the number that drives every gain. Add to each caption "at stabilise-and-refer delay D = 90 min (ASSUMPTION A11, no Indian measurement); see 6.1 for 30 to 240". Rewrite: "If p is x and D is 90 min, the simulated mean M2 gain is the p = x row."
10. [should fix] Section 5 treats a minute of M2 gain and a minute of M3 cost as equal; add "Equal weighting is a convention for this table; the two minutes are not clinically equivalent." Show negative break-even as "none: gain exceeds cost for every D >= 0".
11. [should fix] Section 7's "Indian evidence ... is mixed" is unsourced. Safer: "Minutes are not deaths. We do not claim any mortality or survival effect." Also add: pre-alert benefit not modelled; crew capability (BLS vs ALS) and en-route deterioration not modelled; over-triage burden not modelled; hospital capability is a static assumed tier, not live status; two-wheeler/pedestrian status does not enter beyond the alert level.
12. [note] Keep: SIMULATED stamp, "No single headline gain", "not a rating of any hospital", the all-capable scenario's tie-break harm, M3 beside M2.
13. [note, clinically important] In "all nearest-ED capable", 10% of patients are moved purely for a payment flag at a mean M3 cost of about 4 min with negative M2 gain. Spec 2.4 promised a margin sweep {0, 10, 20}; none is in the report. Consider a RED margin of 0.
14. [note] Labels claim sweeps not shown: `scene_min` (5-20), `busy` ({0, 0.15, 0.3}), `serious_share` (0.4/0.66, and Q11 is the head-injury fraction, out of v1), caps (A15), margin (A16). Add the sweeps or change labels to "sweep planned, not run".

**C. Simulator defaults**
15. [should fix, labelling] Crew priority is an oracle: serious casualties are RED (GREEN with probability `undertriage`), never YELLOW, so the generous RED cap applies to all and inflates the matching gain. Label accordingly and add a RED/YELLOW split sweep.
16. [note] Undertriage is per incident in the code or per patient? State which.
17. [note] `stabilise_share` 0.05 is unanchored and unswept; say "reduces the matching gain".
18. [note] `refer_delay_min` 90 and `redispatch_min` 0 defensible; add to the D label that it includes stabilisation time. Never call M2 "time to definitive care".
19. [note] Other defaults plausible; `entrapment_share` 0.1 has no A-number.

**D. What a clinician would still object to:** the framing "M2 gain of 46 min" without D; a payment flag moving RED patients; assumed tiers on named hospital ids on a live dashboard without a standing "assumed tier, not verified" label; the `cap_exceeded` path only pre-alerts C and does not check its acceptance (state that the pre-alert is advisory).

---

## Part B. red-team-judge: Day 5 mid-build review

Scope and limits. Read-only; did not run code, tests or the firewall; could not verify the README claim that ClearPath files are unchanged apart from README.md and .gitignore; read the generated report, not a fresh run.

**1. Score now: 55/100** (Impact 14/25, PoC 9/20, Novelty 7/10, Technical soundness 7/10, Problem and evidence 8/10, Feasibility and pilot 6/10, Demo 2/10, Scalability and cost 2/5). Projected 70 to 75 if the section 2 fixes land by Day 7.

**2. Top weaknesses (cheapest fix)**
1. The simulator mostly returns its own assumptions, and Table 3 reads as a headline (about +6 Impact). Gain rises about 0.42 min per minute of D (16.3, 28.9, 54.1, 104.5 at D = 30, 60, 120, 240). Fix: put "the matching gain is approximately (share moved for capability) x D; D has no Indian measurement" under Table 3; lead with the sweep 6.1 and the p table; print the overlay composition (5 T2, 4 T3, which are designated).
2. The "pessimistic" scenario is mislabelled and undefined (about +2): it shows the largest gain because it is pessimistic about hospitals, not about the system; the report never prints the scenario definitions. Rename "sparse capable hospitals (only the two end hospitals T2)", print the three definitions, add "the system looks best where the real hospital landscape is worst; we do not know which applies".
3. Promised outputs are missing (about +4): S1 and S2 per arm; detection-vs-matching decomposition; detection break-even (R vs L plus F); sweeps for A6, A15, A16, scene time; ambulance cycle time and over-triage cost. The simulator only simulates serious casualties, so over-triage is not modelled: add it or say "over-triage cost is not simulated".
4. Break-even D is negative in every scenario and untested (about +2). The negative values come from geometry (baseline drives back and forth) and equate M2 minutes with M3 minutes. Add "share of moved patients whose M2 is worse than baseline" at D=0 and D=30; state the equal-weight assumption; add a numeric check at D=0.
5. README overclaims and is stale (about +3): line 5 "one shared timeline for 108/112, NHAI and the receiving hospital" (one demo service, no integration); line 19 lists NHAI VIDES as a source (not implemented); line 46 says the simulator is not built; no privacy or retention section; no snapshot-purge or blur code exists (design, not built).
6. Demo risk: the dashboard is not built; freeze is end of Day 7. Show `synthetic` and `replayed` badges and say "detection not evaluated"; never put "detection" next to a result; do not show Table 3 or "pessimistic" in the video; show the p sweep.

**3. Circularity.** Disclosed well: the stamp on every table (enforced by test), overlay hash, who chose the tiers, "p unpublished", "D has no Indian measurement", the all-capable scenario showing harm, section 7 non-claims. Not disclosed enough: the calibration "OK" is by construction (`mobilisation_min` is tuned to land in 25-35, then the check prints "OK"; relabel "tuned to"); the NHAI-rule regime is nearly a no-op (drops mobilisation delay; the 10-minute clamp does little with bases 25 km apart); crew re-triage uses simulation ground truth, so the result inherits perfect triage; `serious_share` label claims a sweep that is not run and the parameter changes no metric; D is the whole gain and should be stated in the first paragraph; the cashless (PM-RAHAT) benefit is not simulated.

**4. Correctness.** Common random numbers: correct (`draws()` pulls every random number per crash up front; reused across arms, regimes, scenarios, sweep points); no seed-to-seed spread reported. Three overlay scenarios implemented as claimed; naming and definitions are the problem. Break-even algebra correct; `nearest_capable` is inferred from `m2 == m3` (fragile). The p table is approximate (tie-break moves stay fixed); add "approximate".

**5. Privacy and firewall.** Operator channel mostly clean (whitelist `operator_view`, forbidden-key test, enumerated override codes, Stage-1 pre-alert carries level, crew priority, mechanism flags, ETA only). Leak: free-text `actor` (up to 40 characters) is accepted on every POST, stored in the timeline and `override_log[].by`, broadcast to operators. Hospital token is sha256 of a public default salt (README says typo guard; keep prominent). Firewall regex gaps: single-digit denominators ("6 of 9 hospitals"), words ("five of the nine"), "%" and "kilometres", file types other than .md/.html/.txt (a .pptx/.pdf deck is invisible; add a manual Day 9 line). ODbL share-alike for the derived hospital CSV is not mentioned. Check Unstop's prior-work rule and record it. Reconcile the disclosure wording (README "rewritten, pattern only" vs CLAUDE.md/decisions.md "reuses ClearPath's dashboard and WebSocket code"). Ultralytics/video-platform/detection disclosure: good.

**6. Verified bugs (by reading)**
- B1 `rules.py:90`: stabilise-first sentence always says "transfer flagged" though `transfer_flag` can be False.
- B2 `rules.py:52`: `transfer_flag` is True for every T3 destination, including `green_nearest` and `mode_nearest`; set it only for `cap_exceeded`, `no_capable_found` and the stabilise-first override.
- B3 `incidents.py:78-82, 186, 227`: `propose()` is called only at confirm and accept, never at depart, so the crew priority and `stabilise_first` entered at depart never recompute the recommendation; the `final` stage cannot occur live while the simulator assumes it. Re-propose and publish `assignment.updated` at depart (about 10 lines).
- B4 `app.py:48-50`, `incidents.py:156`: free-text `actor` stored and returned.
- B5 `incidents.py:141`: override allow-list includes `actor`.
- B6 `incidents.py:160-161`: if `doc["assignment"]` exists but no `t3_assignments` row, `row["assignment_id"]` raises TypeError (500, not 409).
- B7 `sim.py:67`: `nearest_capable` from `m2_min == m3_min`; use the tier flag.
- B8 `test_simulator.py:54`: break-even asserted only if `be >= 0`, never true for shipped.
- B9 `params.py:44`: `serious_share` label claims a sweep not run.
- B10 `report.py:64`: calibration "OK" by construction.
- B11 `README.md:46`: stale (simulator not built).
- B12 `report.py`: no S1, S2, decomposition, detection break-even, A6/A15/A16 sweeps.
- Possible, unverified: `incidents.stamp` calls `max(known)` on an empty list if `sim_minutes` is given when only `t0` is set.

**7. Unsupported or overclaimed:** README lines 5, 19, 14 ("measures the result in simulation" for both delays), 84 ("Camera detection helps only where nobody calls ..."), 64 (ClearPath files unchanged; unverified); report Table 3, "pessimistic", calibration "OK", negative break-even without the equal-weight caveat; problem.md line 190 promises not delivered, E15 keep out of the deck, E28 possible prior Tamil Nadu rule (try once more to read G.O.(Ms) 46 or say "we could not read it"), E1 vs E24 inconsistency about whether the MoRTH PDF was read.

**8. Verified correct:** rules logic matches the spec (caps, margin, GREEN path, unknown-ED excluded, designation never crosses a tier); the 42 vs 36 deaths per 100 figure; override behaviour; no "N of M km" figure in README by reading.

**9. Before the Day 7 freeze:** (1) B3, B1, B2, B4/B5; (2) report changes: rename and define scenarios, caveat under Table 3, add S1/S2, decomposition, detection break-even, share worse off, over-triage not simulated; (3) README: fix stale and overclaimed lines, add privacy and retention (design, not built), clean-clone setup, the real `git diff --stat`; (4) dashboard with the banner and a "detection not evaluated, synthetic, replayed" badge; (5) extend the firewall regex and add a manual slide check.
