# CrashCare: Problem, Metric, Scope

Owner: road-safety-domain-lead (medical items need trauma-ems-clinician sign-off; see section 7). Last updated 2026-12-11 (rev. 2: clinician answers folded in, Day 1 red-team fixes, Ojas's Day 1 decisions, idea-document map).

**Theme:** Theme 03, Emergency Care that Saves Crash Victims (Haddon Matrix post-crash phase).

**Problem in 50 words:** On non-urban national highways, seriously injured crash survivors lose time twice: the crash may be reported late, and the ambulance takes them to the nearest hospital, which may not treat major trauma and refers them on. In Indian studies, transfer between hospitals, rather than time alone, was linked with death.

Labels used in this file:
- **SIMULATED**: a number produced by our simulator. It is not an observed outcome.
- **ASSUMPTION**: a parameter or claim we chose and have not verified. It must be swept or flagged.
- **DERIVED**: our own arithmetic on cited figures.
- **MEASURED**: measured by us on test clips or on our own pipeline.

---

## 1. Problem statement (the 60-second version)

> On **non-urban stretches of national highways**, a person who survives the initial impact with serious injuries loses time twice before reaching care that can treat their injuries. Per crash, national highways are where crashes are deadliest in India: about **42 deaths per 100 crashes in 2023, against 36 nationally** (DERIVED from MoRTH figures, [E1]). **First, the crash may go unreported for many minutes.** On non-urban stretches passers-by can be few, the victim may not be able to call, and fear of police hassle still stops bystanders from helping [E9]. We expect this delay to be longest at night, so night (18:00–06:00) is reported as a separate slice of every result; it is **not** the boundary of the problem. (The reporting delay, by day or night, has not been measured in India; it is assumption A1.) **Second, the ambulance takes them to the nearest hospital, which may not be able to treat major trauma and refers them onward.** A self-reported survey of 225 respondents (161 of them crash victims, mostly truck drivers, recruited through transport associations) found that patients were taken to the nearest hospital whether or not it had trauma facilities, that onward referral happened (reported by 22 respondents; no rate is given), and that total access time was about 60 minutes or more [E3]. A single-centre observational study at a Mumbai tertiary hospital found that transferred major-trauma patients reached the trauma centre after a median **5.1 h** and had higher odds of death (**OR 1.87**) [E4]. Telangana's own trauma-network plan (TERI, 2023; roll-out reported delayed) also has 108 bring patients to the **nearest** trauma care centre [E29]. On national highways in 2023, two-wheeler riders (42.5%), pedestrians (17.7%) and car/taxi/van occupants (16.7%) made up most of the deaths [E24]. Among victims still alive when help arrives, the deaths that faster definitive care can most plausibly prevent are from bleeding, airway or breathing failure, and bleeding inside the skull; these need surgery, blood, airway control or neurosurgery, not first aid alone (clinician-approved 2026-12-11, Q5). **CrashCare targets two intervals: minutes from crash to ambulance dispatch, and minutes from crash to arrival at a hospital that can actually treat the injury.** It also reports minutes from crash to the first hospital, because bypassing the nearest one has a cost.

**Haddon cell:** post-crash phase × environment. This covers the physical environment (roadside cameras, road network) and the social environment (108/112/1033 dispatch, hospital system, PM-RAHAT cashless scheme). We do not work on the pre-crash or crash phases.

**What is new compared with what exists (novelty line, Ojas-approved 2026-12-11).** NHAI says take victims to the **nearest** hospital [E11]; PM-RAHAT/112 points to the **nearest designated** hospital [E12], and "designated" means AB PM-JAY empanelment (a payment status), not trauma capability. We define "capable", route seriously injured victims to the nearest capable hospital, and measure it (S1, M2, with M3 as the harm check).

What already exists, and what we concede:
- **Detection and alerting.** NHAI's ATMS standards include cameras that detect accidents and alert patrol vehicles and ambulances [E10]. NHAI requires highway ambulances to reach a crash within 10 minutes (within 10 km) and to take victims to the nearest hospital within one hour **of ticket acceptance on NHAI Care** [E11], and the same report mentions an NHAI Incident Management System dashboard [E11] (per the red-team review; not re-read by the domain lead). Telangana's Project Sanjeevani pilot on NH-44 (Hyderabad–Adilabad) already has quick-response teams, real-time crash alerts and hospital pre-alerts [E30]. Camera detection is therefore **not** our novelty; it is one alert source, used only where ATMS or similar coverage is absent.
- **Shared timeline.** NHAI IMS and NHAI Care already timestamp tickets. Our timeline is the **measurement instrument** for M1–M3, not a claimed innovation.
- **State trauma networks.** Tamil Nadu (TAEI) [E27] and Telangana (TERI, trauma care centres along highways) [E29] organise trauma care into networks or levels. We found **no published operational definition** of which hospital a seriously injured highway victim should be taken to (a capability rule computed from verifiable fields, with bypass limits), nor a measure of how often the first hospital is capable. We have **not** seen the 108 or 112 SOPs, and experienced dispatchers may already choose from local knowledge. We therefore say "we found no published definition", never "nobody does this".

Our contribution is what happens **after** an alert, from any source:
- send the seriously injured patient to the nearest **capable** hospital within the clinician's bypass caps (section 2.3), preferring a PM-RAHAT-designated one only within a margin and never at the cost of a lower tier, and show the nearest and the recommended hospital side by side with the ETA difference and the reason
- encode a state's own protocol where one exists (for example a stabilise-first rule at a trauma stabilisation centre [E30]) instead of overriding it, and measure the result
- accept camera feeds from outside ATMS coverage (state CCTV, toll plazas, fleet dashcams)

**Demo geography:** **NH-65 in Telangana, from the Hyderabad Outer Ring Road towards Kodad** (Ojas, 2026-12-11); a 120–150 km segment is fixed on Day 2. News reporting gives over 160 crashes and about 40 deaths between Hyderabad and Kodad in 2025, with 17 black spots [E32] (news source, not an official count). NH-44 was rejected because Project Sanjeevani already runs on the Hyderabad–Adilabad stretch [E30]. Representativeness is ASSUMPTION A10. MoRTH publishes Telangana figures for all roads only [E24].

---

## 2. Primary metric

The metric is a **proxy for deaths**. Neither the system nor the simulator measures lives saved, and we do not publish a lives-saved number (see 2.5).

### 2.1 Timeline events (one incident timeline; every event gets a UTC timestamp)

| Event | Meaning |
|---|---|
| `T0 crash` | Moment of impact. In simulation this is ground truth. In a real deployment it is estimated from the video frame timestamp. |
| `T_report` | First time any channel creates an incident: camera detection event, or a phone call to 108/112/1033 that is logged. |
| `T_confirm` | A human operator confirms the incident is real. Camera alerts always need this step; no ambulance is dispatched on an unconfirmed detection. |
| `T_dispatch` | The moment the operator **accepts the assignment** of a specific ambulance in CrashCare. This stands for the 108 "vehicle assigned" step (ASSUMPTION A7 on the 108 workflow). The handoff stub (section 3, item 8) is a "handoff" to the existing dispatcher; the system never claims the crew was notified. In the simulator both arms use the same call-handling-to-dispatch value (A4), so this definition cannot bias M1 between arms. |
| `T_scene` | Ambulance arrives at the scene. |
| `T_depart` | Ambulance leaves the scene with the patient. |
| `T_hosp1` | Arrival at the first hospital. We record `hospital_id` and whether it is `capable`. |
| `T_capable` | Arrival at a capable hospital. Equals `T_hosp1` if the first hospital is capable. Otherwise it is the arrival time after the inter-facility transfer. |

### 2.2 Metric definitions

- **M1: crash-to-dispatch (minutes) = `T_dispatch − T0`.** This shows whether detection and alerting removed the reporting gap.
- **M2: crash-to-capable-hospital (minutes) = `T_capable − T0`.** This is the headline metric. It is computed for **serious** casualties only; non-serious casualties are reported separately.
- **M3: crash-to-first-hospital (minutes) = `T_hosp1 − T0`.** This is the **harm counter-metric** (Ojas, 2026-12-11). Bypassing the nearest hospital delays the start of *any* hospital care, which M2 cannot show by construction (clinician Q3). M3 is reported next to M2 in every table and for every arm, for serious casualties.

All three are reported for all hours, with night (18:00–06:00) and day as separate slices.

Secondary indicators, reported alongside M1–M3 and never instead of them:
- **S1:** share of serious casualties whose **first** hospital is capable. This tells us whether referrals were avoided.
- **S2:** share of serious casualties with M2 ≤ 60 min. The 60-minute threshold comes from the legal definition of "golden hour" in Motor Vehicles Act s.2(12A) [E13]. We use it as a reporting threshold, not as a medical cutoff (clinician Q4).
- **S3:** false camera alerts per camera-hour, measured on several hours of normal-traffic footage including night and vehicles parked on the shoulder, plus operator minutes spent rejecting them. This is the cost side, and it is always reported together with detection recall, never alone. **REMOVED (decision 2026-12-13):** S3 is not measured and no detection recall or false-alarm claim is made; detection is replayed JSON only ("detection not evaluated"). Operator confirmation time F stays an ASSUMPTION swept in the simulator.

### 2.3 Definition of "capable hospital", severity levels and destination rule (clinician-approved 2026-12-11; Q1, Q2, Q3, Q8)

**Hospital tiers.** These map loosely to the MoHFW trauma care facility levels I/II/III [E25]. A hospital is **capable** for a serious casualty if it is **T2 or T1**. M2 and S1 use this definition.

| Tier | Minimum resources (all 24x7) | Role |
|---|---|---|
| T1 Comprehensive | Everything in T2, plus neurosurgery (in-house, or on call and on site within 30 min, ASSUMPTION) | Preferred for suspected severe head injury |
| T2 Definitive trauma | Emergency department; general surgeon, orthopaedic surgeon and anaesthetist (in-house, or on call within 30 min, ASSUMPTION); operating theatre; CT; on-site blood bank (a blood storage unit is accepted but flagged, ASSUMPTION); ICU with ventilator | Minimum "capable" level |
| T3 Stabilisation | Emergency department with a doctor; airway management, chest drain, IV fluids; X-ray; blood storage | Stabilise and refer; **not** capable for M2 |
| T0 | No 24x7 emergency department (PHC, clinic, nursing home) | Never selected as a destination |

Seed-data fields per hospital: `tier`, `ed_24x7`, `surgeon_24x7`, `ortho_24x7`, `anaesthetist_24x7`, `ot_24x7`, `ct_24x7`, `neurosurgery_24x7`, `blood` (bank / storage / none), `icu_ventilator`, `pmrahat_designated`, and a `source` for each field (or ASSUMPTION/synthetic). The tier is computed from the fields, not entered by hand.

> **v1 note (Ojas, 2026-12-11; tiers confirmed).** The T1 neurosurgery preference is out of v1. `neurosurgery_24x7` stays in the seed data and is shown on the alert, but v1 routing treats T1 as T2+: wherever the rules below say "T1 if head-injury signs", v1 uses T2+. The head-injury fraction sweep (Q11) is dropped from v1. The clinician's rule text below is unchanged so that T1 can be switched on later.

**Severity levels at alert time.** These use only what is knowable before the crew arrives. Video can show the **mechanism** of a crash, not the injuries.

| Level | Who can set it | Signals |
|---|---|---|
| **P1** likely life-threatening | A human report only (caller, bystander, patrol, operator) | Not responding; not breathing normally or struggling to breathe; heavy bleeding that won't stop; trapped or pinned; person thrown from the vehicle or run over; someone dead at the scene; fire with people inside |
| **P2** high-risk mechanism, injuries unknown | Camera or human | Two-wheeler rider, pedestrian or cyclist struck by a motor vehicle; person lying on the road; rollover or overturn; run-off-road; heavy vehicle involved; fire; more than one vehicle or casualty |
| **P3** likely minor | A human report only | Everyone walking and talking, low speed, no vulnerable road user involved. **A camera can never set P3.** |
| **UNKNOWN** | Default for a confirmed camera event with no P2 signal | **Handled as P2** |

- Every confirmed incident (P1, P2 or UNKNOWN) gets an ambulance. The operator confirmation step (`T_confirm`) guards against false alarms; the severity level does not.
- The alert-time level sets the **provisional** destination and the pre-alert.
- The **final** destination is set by the crew's re-triage at the scene, recorded at `T_depart`:
  - **RED**: CDC/ACS 2021 red criteria, i.e. abnormal physiology or high-risk anatomy [E17].
  - **YELLOW**: mechanism criteria or crew concern.
  - **GREEN**: everything else.
  - (clinician-approved 2026-12-12) In the system, RED/YELLOW/GREEN is a **routing priority** for the incident, not a clinical record. It is one value per incident (the highest priority among the patients), set by the operator from the crew's radio or phone report. The criteria met, the patient count per colour and any patient detail are never entered. The wording "triage colour" is therefore dropped from the operator-visible data; call it "crew priority".

**Destination rule.**
- Let **N** = ETA from the scene to the nearest T3 or higher hospital, and **C** = ETA to the nearest hospital at the required tier.
- All caps below are ASSUMPTION (clinician-proposed); the 60-minute cap is anchored to [E18].

| Level | Required tier | Go to C if | Otherwise |
|---|---|---|---|
| RED / P1 | T2+ (T1 if head-injury signs; fall back to T2 if no T1 qualifies) | C ≤ 60 min **and** C − N ≤ 30 min | Go to N, set `transfer_flag`, pre-alert C |
| YELLOW / P2 / UNKNOWN | T2+ | C ≤ 60 min **and** C − N ≤ 20 min | Go to N, set `transfer_flag`, pre-alert C |
| GREEN / P3 | T3+ | Always go to the nearest T3+ | n/a |

**Override: stabilise at the nearest hospital first.** Go to the nearest 24x7 emergency department, whatever the triage level, if the crew reports an immediate threat to life that it cannot manage on the way:
- an airway it cannot keep open with basic manoeuvres
- external bleeding not controlled by pressure or a tourniquet
- cardiac arrest

An operator or crew override is always allowed; the reason is logged as an **enumerated code** (see "What the operator-visible incident may carry" below).

**What the operator-visible incident may carry (clinician-approved 2026-12-12; applies to `/ws/t3`, the database, the timeline, the access log and the handoff payload).** Rule: nothing that identifies or describes a patient. The destination rule needs a priority and a routing trigger; it does not need a diagnosis.

*Allowed (operational routing inputs, incident-level, no clinical detail):*
- `alert_level`: P1 / P2 / P3 / UNKNOWN. This is a dispatch priority, as in any ambulance control room. Which human-reported signal justified P1 is **not** recorded; the operator picks the level only.
- `crew_priority`: RED / YELLOW / GREEN, one per incident, entered at `T_depart` (see the re-triage note above). I judge it operational because the destination table needs it (the caps differ by colour) and it carries no age, sex, injury, vital sign or criteria. Without it the operator could not see why the recommended hospital changed. It is still the least safe item on the list, so: one value per incident, never per patient.
- `stabilise_first`: a **boolean the operator ticks** when the crew reports it cannot manage an immediate threat to life on the way. It replaces `immediate_threat`. It names the routing action, not the finding; which threat (airway, bleeding, arrest) is never recorded or broadcast. The three triggers above stay in this file only as the rule's definition.
- Mechanism flags (two-wheeler, pedestrian or cyclist, rollover, fire, ejection, entrapment, heavy vehicle), the **number** of casualties, `transfer_flag`, ETAs, hospital and ambulance ids.
- Override reason as an **enumerated code only**: `CREW_REQUEST_STABILISE_FIRST`, `ROAD_BLOCKED_OR_ETA_WRONG`, `HOSPITAL_CALLED_NOT_ACCEPTING`, `LOCAL_PROTOCOL`, `OTHER`. No free-text field on the override in v1: the red team is right that an operator will type "not breathing", and a field that is excluded from the broadcast but stored is still a health-data store. A warning label does not fix that.
- The call-entered location `label` is free text; the form says "place or landmark only, no patient details" and it is length-limited. Residual risk is recorded as an accepted risk, not solved.

*Never on `/ws/t3`, in the database, the timeline, the access log or the handoff:* age or age band, sex, injuries, vitals, consciousness (AVPU, GCS), breathing, bleeding status, treatment given, "someone is dead", the P1 trigger signals, the criteria behind a colour, which immediate threat applied, and any free text describing a patient.

*`serious` is simulation ground truth only.* It exists in simulator output and the `eval` data for computing M2, M3 and S1. It is never set in live use, never shown to an operator, and never in any broadcast, stored incident, timeline, handoff or screenshot of the dashboard. A test should fail if `serious` appears in a payload built from a live incident.

**PM-RAHAT designation is a separate flag. It is not part of "capable".**
1. Clinical capability comes first. The system never drops to a lower tier to reach a designated hospital.
2. Among hospitals at the required tier that also meet the caps above, prefer a designated one if its ETA is at most C + 10 min (RED/P1) or C + 15 min (YELLOW/P2/UNKNOWN). GREEN/P3 has no designation preference: it goes to the nearest T3+ (Ojas, 2026-12-13, on the clinician's advice: a payment-status detour for a minor injury has no clinical benefit). These margins are ASSUMPTION (clinician-proposed) and still to be agreed with dispatch-OR.
3. Always show designation status on the alert.

In the seed data, every hospital attribute is labelled with its source, or marked ASSUMPTION/synthetic.

### 2.4 Simulation method (SIMULATED; for dispatch-optimisation-or to implement)

**Design.** This is a paired Monte Carlo simulation. Each synthetic crash is run through every arm with the same random draws (common random numbers), so the only differences between arms are the system's mechanisms.

**Arms.** Four arms, so that each feature has to prove its own contribution:
1. **Baseline:** no system.
2. **Detection-only:** camera reporting, but nearest-hospital destination.
3. **Matching-only:** phone reporting, but nearest-capable destination.
4. **Full system.**

**Two baseline regimes.** Every arm is run under both, and both are reported:
- **(i) E3-calibrated:** ambulance crash-to-scene near 25–35 min, phone reporting only. E3 predates the August 2026 NHAI rule.
- **(ii) NHAI-rule:** ambulance response ≤ 10 min inside 10 km of a highway ambulance base [E11] (sweep the share of crashes that meet it), and, if the chosen stretch has ATMS or Project Sanjeevani alerts [E10, E30], camera-speed reporting in the **baseline** too. Under (ii) on a covered stretch, the detection-only arm should add about nothing; that is the honest result and we report it.
- Whether the chosen stretch has ATMS cameras, NHAI highway ambulances or Sanjeevani quick-response teams is recorded on Day 2 (or stated as unknown).

**Scenario inputs:**
- **Road network:** OSRM on the Telangana extract; the demo stretch from section 1. A precomputed ETA matrix (crash points every 1 km × hospitals and bases) is enough to run the simulator.
- **Hospitals:** location, capability tier, PM-RAHAT-designated flag, 24x7 flag (sourced where possible, otherwise ASSUMPTION/synthetic; sourcing plan in 2.6).
- **Ambulances:** base locations. These represent 108 bases plus NHAI toll-plaza ambulances. NHAI deployment is reported as roughly every 50–60 km, but sources disagree; see A8. Ambulance state is free/busy only (Ojas, 2026-12-11).
- **Crashes:** N = 1,000 per run, 20 seeds. Locations are uniform along the stretch, or weighted to known black spots if data exists. Time of day covers **all hours**; night and day are reported as separate slices.
- **Severity:** fraction of crashes with a serious casualty `s` (ASSUMPTION A5, clinician Q11).

**Baseline assumptions.** These are deliberately generous to the baseline, so that any gain we show is conservative.

| Parameter | Baseline arm | System arms | Label |
|---|---|---|---|
| Reporting delay `T_report − T0` | Sampled from a distribution; night median longer than day. Sweep night median over {5, 10, 20, 30} min. | If the crash is in camera coverage and detected: pipeline latency + 0. If missed or out of coverage: same as baseline. | A1 (baseline), MEASURED (pipeline latency) |
| Camera coverage `c` of the stretch | n/a | Sweep {0.25, 0.5, 1.0} | A2 |
| Detection recall `r` (day and night separately) | n/a | From ML evaluation on held-out clips, swept down to 0.5 × measured | Not measured (decision 2026-12-13): detection is replayed JSON only, recall is not claimed ("detection not evaluated") and `r` is a swept ASSUMPTION only |
| Alert level assigned to phone-reported crashes (P1/P2/P3) | Sweep {P1, P2, P3}; default P2 | Same | A19 |
| Operator confirmation `T_confirm − T_report` | 0 (the caller is already a human) | 1–2 min | A3 |
| Call handling to dispatch | 2–5 min | Same as baseline (we do not credit the system with faster call handling) | A4 |
| Ambulance choice | Nearest available by OSRM ETA | Same | Generous to baseline |
| Ambulance busy probability | Sweep {0, 0.15, 0.3}; if busy, take the next nearest | Same | A6 |
| Scene time `T_depart − T_scene` | 12 min (sweep 5–20); +15 min (10–30) if entrapment | Same | A9, clinician Q7 |
| Destination, serious casualty | Nearest hospital by ETA (matches [E3], the NHAI rule [E11] and Telangana's TERI plan [E29]) | Nearest **capable** hospital by ETA, with designated tie-break and clinician bypass rule (Q3) | Q3 |
| Bypass extra-minutes caps (RED / YELLOW) | n/a | 30 / 20 min; sweep {15, 30, 45, 60} | A15, clinician Q3 |
| Designation margin | n/a | C + 10 / C + 15 min; sweep {0, 10, 20} | A16, clinician Q8 |
| Crew re-triage: serious casualty wrongly called GREEN | n/a (baseline goes to nearest anyway) | Sweep {0, 0.1, 0.3} | A14, clinician Q2 |
| Handover time | 10 min (5–20); counts toward ambulance turnaround, not M2 or M3 | Same | A9, clinician Q7 |
| If first hospital is not capable | Stabilise-and-refer delay (median 90 min; sweep {30, 60, 120, 240} min), then transfer at OSRM ETA | Same rule applies if the system ever sends to a non-capable hospital | A11, clinician Q6 |
| Travel speeds | OSRM free-flow | Same | A12 |

The head-injury fraction {0.2, 0.4} (Q11) is not swept in v1 because the T1 preference is out of v1 (section 2.3 note).

**Calibration checks.** These are not inputs; they are sanity checks on the baseline:
- Under regime (i), baseline crash-to-scene on core highways should land near 25–35 min [E3]. Under regime (ii) it should land near 10 min for crashes inside 10 km of a base [E11].
- Baseline nearest-hospital leg should be near 15–25 min over 12–20 km [E3] (self-reported survey; a loose check only).
- If the baseline is far outside these ranges, fix the parameters before reporting any comparison.

**Report.** Every output and table is stamped "SIMULATED, assumed tiers (9 hospitals)":
- median and p90 of M1, M2 and M3 per arm and per baseline regime, all hours, with night and day slices; M3 is printed next to M2 everywhere
- the matching gain as a function of **p** (the share of serious casualties whose nearest ED is not capable) and of **three overlay scenarios**: shipped, all nearest-ED capable, and pessimistic. **Never a single headline gain.**
- the overlay file hash, the break-even **D** and **p** (2.6), and a statement of who chose the tiers (the project team, as assumptions)
- the alert level assigned to phone-reported crashes (A19) swept over {P1, P2, P3}
- M1 shown live in the demo is labelled "demo timing, replayed". It is not simulator output and never goes on a slide next to simulator output.
- S1, S2 per arm
- how much of the full-system M2 saving comes from detection and how much from matching (from the ablation arms), with the decomposition and break-even in 2.6
- sensitivity charts for A1, A2, A6, A11, A14 and A15, showing when the system stops helping: low coverage, low recall, a short baseline reporting delay, or a short stabilise-and-refer delay
- ambulance cycle time per arm, so that the cost of over-triage is visible (clinician Q3)

### 2.5 What we will not claim
- **No "lives saved" figure.** Turning minutes into deaths would need an India-specific dose-response relationship that we do not have.
- **The literature is mixed.** A Spanish study links a 10-minute faster medical response with about one-third lower probability of death [E7]. Being treated at a trauma centre is linked with lower mortality in the US [E8]. But two Indian single-centre studies found no significant association between prehospital time (or golden-hour arrival) and mortality [E4, E6]. One of them found that **transfer** was the risk factor [E4].
- **That is why M2 and S1 (reaching the right hospital) carry more weight than raw speed.** In the pitch we may cite [E7] and [E8] only as context, with their country and design stated.
- **No preliminary minute figures in the idea document.** It gives the mechanism, the decomposition below, the DERIVED stretch fact if ready, and "SIMULATED results by Day 8".

### 2.6 Anchoring the impact to real stretch data (plan; Days 2–4)

The simulated gain would otherwise mostly return its own assumptions (A1 for detection, A11 for matching). Three pieces of work anchor it.

**Day 2 task (Ojas, 2026-12-11):** list every hospital within 20 km of the chosen NH-65 segment (OpenStreetMap + PM-JAY empanelled list), tag the capability tier where known (blank or unknown otherwise, never guessed), compute "on N of M km, the nearest emergency department is not capable", and save the list to `data/hospitals_nh65.csv` and the result here. The 20 km radius replaces the catchment ASSUMPTION below.

**Day 2 result (DERIVED, 2026-12-12; free-flow OSRM car times; OSM snapshot 2026-12-11).** Segment: NH-65 from the Hyderabad ORR junction at Pedda Amberpet (km 0) for 150 km eastbound, ending about 5 km short of Kodad (M = 150 km; eastbound carriageway only). Data: `data/hospitals_nh65.csv` (497 rows within 20 km: 496 OpenStreetMap candidates plus the Nakrekal hospital); method and scripts in `theme3/scripts/` (`README_nh65.md`). The PM-JAY / Aarogyasri empanelled list could not be downloaded within the 20-minute time-box, so OpenStreetMap was used (decision of 2026-12-12). "Nearest ED" = nearest hospital with a sourced 24x7 emergency department; "capable" = tier T2 or higher (2.3); no tier is guessed.

| Version | Rule | Km where the nearest ED is not capable |
|---|---|---|
| A | Nakrekal unverified (counts as not capable); every other unverified tier also counts as not capable | **150 of 150 km (100%)**: trivially true, because no hospital has a confirmed T2 tier |
| B | Nakrekal treated as capable; everything else unchanged | **90 of 150 km (60%)**; on those km the extra drive from the nearest ED to Nakrekal has median 20.1 min, max 48.1 min |
| Sensitivity | Every hospital with a confirmed 24x7 ED counts as capable | 0 of 150 km (0%): not a "no gap" claim, only 3 EDs are confirmed |

**What this does and does not show.** The figure is limited by how little is published, not by geography: of 497 hospitals, 0 have a confirmed tier and only 3 have a confirmed 24x7 ED (Kamineni Hospitals LB Nagar, Gleneagles LB Nagar, GGH Suryapet; the last two partly from secondary extracts). Sourced fields are 5 of 5,467 (0.09%) across all rows, and 5 of 88 (5.7%) across the 8 hospitals actually researched. Staffing fields (surgeon, orthopaedic surgeon, anaesthetist) are sourced for no hospital. Hospitals that probably have EDs (KIMS Narketpally, Kodad, Choutuppal, Nalgonda) are excluded for lack of a 24x7 source, which inflates A and B. Nakrekal's opening is not independently confirmed: a 6 Sep 2026 Hans India piece quotes a former MLA calling it "inaugurated" and says staff and equipment were still needed. Rows include clinics and likely duplicates, kept as "unverified". Version A therefore says only "unverified", and the range 0–100% is the honest finding. Do not put a single percentage in the idea document. The idea document may say: "hospital capability on NH-65 is not published; the gap cannot be measured without an audit", which is the case for the Phase 0 audit (8.3).

**Next sourcing step:** phone audit of KIMS Narketpally, Kodad, Nakrekal, GGH Suryapet and Kamineni LB Nagar; check the Telangana TERI list [E29]. Locations come from OSM; the Nakrekal coordinates are the town centre, not the site.

#### Tier overlay and banner (Ojas-approved 2026-12-12, decisions.md "Hospital tier overlay for the demo"; wording drafted by the domain lead; clinician-approved 2026-12-12, with the changes below)

Why: the real file has no confirmed tier, so the matcher could never find a capable hospital. The demo therefore loads a small overlay of **ASSUMED** tiers. The overlay exists only so matching can be shown; it is not evidence about any hospital.

**Banner wording.** Both versions must say "ASSUMED" and "not verified".
- **Short, on every screen (one line, about 120 characters; clinician-approved 2026-12-12):** `DEMO ONLY: hospital tiers are ASSUMED, not verified, and are not a rating of any hospital. Not for real dispatch.`
- **Long, README top and video voice-over (clinician-approved 2026-12-12):** "The hospital tiers (T1, T2, T3) in this demo are ASSUMED for 9 hospitals, only so that capable-hospital matching can be demonstrated. They are this project's own capability bands, loosely modelled on the MoHFW trauma facility levels; they are not an official grading, not verified, and not a statement about the capabilities or quality of any named hospital. Do not use them to choose a real destination. The headline gap figure for NH-65 is computed only from the real hospital file (`data/hospitals_nh65.csv`), in which no tier is confirmed, and never from these tiers; any result that uses them is labelled SIMULATED or ASSUMPTION."
- **Tier labels in the UI (clinician-approved).** Never show a bare "T2". A named hospital's tier is always shown as `assumed T2` (card, map popup, alert, log, export). Call them "tiers", never "levels", "grade" or "trauma centre". The word "capable" next to a named hospital is written "assumed-capable". The tier key (T1/T2/T3 meanings) appears once in the README with the sentence "project capability bands, not an official grading". No ranking, scorecard or per-hospital statistics for named hospitals.
- **T1 in v1 (clinician-approved).** The overlay uses no T1. If T1 ever appears, the UI shows `assumed T1 (counted as T2+ in v1)` so no one reads a neurosurgery preference into routing. Say it once in the README and in the tier key; no extra banner text.
- The banner is part of the UI, not a footnote: it is on every dashboard screen, in exported incident logs and in screenshots used in the deck.

**Rules for `data/hospital_tier_overlay.csv` (file created 2026-12-12).**
1. Columns: `hospital_id` (a real `H###` from `hospitals_nh65.csv`), `name` (copied for readability), `assumed_tier` (T1/T2/T3), `assumed_ed_24x7` (yes/no/unknown; the matcher does not use an `unknown` hospital as a nearest ED), `assumed_designated` (yes/no/unknown; the real file's PM-RAHAT field is unknown; use `unknown` for every private hospital, and the matcher treats `unknown` as not designated), `basis` (one fixed-form sentence, see below), and `status` (always the literal `ASSUMED`).

   **Basis wording (clinician-approved).** Do not use "likely". It reads as a belief about the real facility. Use only these two forms: `Assumed for demo: <facility type as in its name>. Not confirmed.` for T2, and `Assumed for demo: tier unknown. Not confirmed.` for T3. The basis never mentions staff, equipment, quality or opening status of the real hospital. "Unknown" is the honest word where we do not know.
2. The overlay is a separate file. Its values are **never copied into `hospitals_nh65.csv`**, and Nakrekal stays "unverified" there. The loader joins the two at run time and marks every overlay-derived field in the alert and the log as `assumed`.
3. Include 9 hospitals, all picked from the real CSV and all along or near the 150 km segment, ordered west to east. **Clinician-approved set** (all assumed, for matching demonstration only; none is a view on the real facility): H210 Gleneagles LB Nagar (T2), H263 Kamineni LB Nagar (**T2**, changed from T1: no neurosurgery claim, and v1 treats T1 as T2+ anyway), H290 Area Hospital Vanasthalipuram (T3), H362 Government Hospital near Narketpally (T3), H363 KIMS Narketpally (T2), H407 District Hospital Nalgonda (T2), H424 Nakrekal new 100-bed hospital (T3, `assumed_ed_24x7` **unknown**, see below), H428 GGH Suryapet (T2), H481 Government Hospital Kodad (T3). **H477 Mother Teresa Orthopaedic and Accident Care Hospital Kodad is dropped from the overlay**: it is a named specialty hospital, so any ED value or tier is a guess that could read as a judgment, and Kodad already has a T3 (H481). That gives five T2 and four T3. The demo's nearest ED that is not assumed-capable comes from another T3 hospital (H290, H362 or H481), not from Nakrekal. Nothing in the overlay is T1 or T0.
   - **Nakrekal (H424).** T3 with `assumed_ed_24x7` `unknown` (Ojas, 2026-12-12; the overlay file is already changed). The demo's nearest ED that is not assumed-capable comes from another T3 hospital. The row says nothing about opening or staffing; the real file keeps it "unverified". Do not describe it as open, operational or well equipped anywhere.
   - **Private named hospitals** (Gleneagles, Kamineni, KIMS): T2 is the ceiling; the overlay never states a surgeon, ICU, CT, blood or neurosurgery field for them.
   - **Public hospitals** (Nalgonda, Suryapet): T2 is an assumption by facility type only; `assumed_designated` may be yes for public hospitals, shown as assumed.
   - Swapping any T2 or T3 for another is allowed; a change that moves a named hospital to a lower tier than the real file supports (for example the three with a sourced 24x7 ED) needs a new clinician review.
4. Never assign T0 or a low tier to a named hospital on thin grounds; where unsure, use T3 with the "tier unknown" basis.
5. **Firewall.** The overlay must never feed the headline "N of M km" figure or any impact claim in the idea document, README, deck or video unless that claim is labelled SIMULATED or ASSUMPTION and carries the banner. The headline figure is recomputed from the real file only, and a test or script check should fail if the gap script reads the overlay. The headline "N of M km" figure appears **only in this section 2.6** and must be unchanged by the overlay. `theme3/scripts/check_firewall.py` enforces it (fails if an "N of M km" figure appears elsewhere, if the gap script mentions the overlay, or if two runs differ); `theme3/scripts/check_clips.py` enforces the clip register (section 3, item 1).
6. Simulation arms that use the overlay are stamped "SIMULATED, assumed tiers (9 hospitals)", and sweep or flag the tier assumption as a parameter.
7. The simulator report prints the overlay file hash and says who chose the tiers: the project team, as assumptions, not taken from any hospital source.

**1. Hospital-data sourcing plan.** For every hospital with a 24x7 emergency department within reach of the chosen stretch (catchment radius set with the geospatial engineer; ASSUMPTION), fill the section 2.3 fields from cited sources. Candidate sources, to be checked for availability; none has been opened for this purpose yet:
- PM-RAHAT designated status: AB PM-JAY / Aarogyasri network hospital lists. Telangana's Aarogyasri Trust has mapped its network hospitals and collected details of hospitals offering polytrauma services [E31]; ask whether that list is public.
- Public trauma network: Telangana's TERI list of trauma care centres (NIMS, DME teaching hospitals, district and area hospitals) [E29] and the 109 highway trauma care centres announced in April 2026 [E29]; Project Sanjeevani's trauma stabilisation centres on NH-44 [E30].
- Facility existence and coordinates: the ABDM Health Facility Registry where it is public, and OSM.
- Specialties, CT, ICU, blood bank: hospital websites and state lists of licensed blood banks.
- 24x7 staffing (surgeon, orthopaedic surgeon, anaesthetist on duty) is almost never published. Expect these fields to stay ASSUMPTION until a pilot audit (section 8.3).

Every field gets a `source` or the label ASSUMPTION/synthetic. The report states the **sourced share** ("X of Y fields sourced") and lists which hospitals' tier rests on an ASSUMPTION field.

**2. One DERIVED, non-simulated fact.** Using the sourced table and OSRM ETAs at points every 1 km along the stretch, publish:
> "On N of the M km of this stretch, the nearest 24x7 emergency department is not T2+, and the nearest T2+ is K min further (median; range)." Also report on how many of those N km the T2+ hospital is within the bypass caps.

Label it DERIVED (sourced hospital fields + OSRM free-flow ETAs). Give it twice: counting only hospitals whose tier is fully sourced, and counting hospitals whose tier relies on ASSUMPTION fields, so the reader sees a range. This fact is the strongest single piece of evidence available to us and carries more weight than any Monte Carlo output. It is not yet produced.

**3. Gain decomposition and break-even.** For a serious casualty whose nearest 24x7 emergency department N is not capable and whose nearest capable hospital C is within the caps:
- baseline M2 ≈ t_N + D + T_NC, where t_N is crash-to-N, D is the stabilise-and-refer delay (A11) and T_NC is re-dispatch plus the N→C transfer leg (OSRM)
- system M2 ≈ t_N + B, where B = C − N, the bypass extra minutes (OSRM)
- **matching gain in M2 ≈ p × (D + T_NC − B)**, where p is the share of serious casualties for whom nearest ≠ capable and C is within the caps. p comes from the DERIVED fact above; D is an assumption.
- **matching cost in M3 = p × B**: those patients reach their first hospital B minutes later. Over-triaged patients (sent to C when N would have sufficed) pay B with no M2 gain.
- **detection gain in M1 ≈ c × r × (R − L − F)**, where c is camera coverage (A2), r recall, R the baseline reporting delay (A1), L pipeline latency (MEASURED offline) and F operator confirmation time (A3). Break-even: detection helps only when R > L + F. On a stretch where ATMS or Sanjeevani alerts already exist, R is already short and the gain is close to zero.
- **Break-even report:** the value of D below which the mean M2 gain from matching no longer exceeds the mean M3 cost, and the value of R below which detection gains less than the operator confirmation time F it costs (ASSUMPTION). Both are SIMULATED and shown on the sensitivity charts.

---

## 3. Scope (9 days, one builder)

### Solution in five steps (for the idea document; diagram to come from `docs/architecture.md`)
1. **Alert in.** An incident arrives from any source: a 108/112/1033 call entered by the operator, an NHAI ATMS-style alert, or a CrashCare camera event on a stretch without coverage.
2. **Human confirms.** The control-room operator confirms or rejects it and sets the alert-time level (P1/P2/P3/UNKNOWN; a camera can only give P2 or UNKNOWN).
3. **Match.** The nearest free ambulance by ETA, and the destination: for P1/P2/UNKNOWN, the nearest capable (T2+) hospital within the bypass caps (section 2.3), shown next to the nearest emergency department with the ETA difference, the reason and the PM-RAHAT designation flag. The operator or crew can override; the reason is logged.
4. **Route and pre-alert.** OSRM routes the ambulance to the scene and to the hospital; the receiving hospital gets a Stage-1 pre-alert only (ETA, level, mechanism flags, possible-transfer flag; no snapshot and no patient-level clinical data in v1). Stage-2 is future work (clinician Q9).
5. **Hand off and record.** A structured alert goes to the existing dispatcher (stub in v1); every step is timestamped on one incident timeline, which produces M1–M3.

### In scope
1. **Detection v0, an offline prototype** (Ojas, 2026-12-11). One camera type (fixed CCTV or dashcam, whichever has usable public clips; ML engineer decides), with **two event rules** at most, defined by the ML engineer. Both map to one alert type, "possible serious crash" (P2 or UNKNOWN). Detection outputs ship as JSON and are replayed into the alert pipeline as a live stream, so the demo needs no torch or GPU. Each event carries a timestamp, camera_id, location, confidence and a blurred snapshot reference. **The demo dashboard plays only own or synthetic clips**, and "confirmed" means the licence allows redistribution; `theme3/scripts/check_clips.py` fails on unregistered or unverified media in the ZIP. **Clip decision (Ojas, 2026-12-13):** detection is replayed JSON only. Detection is an offline prototype and is not evaluated: the plumbing was tested on two synthetic clips, the detector found 0 vehicles on them, and recall and false-alarm rate were not measured. Events built from ground-truth boxes carry `synthetic: true`. S3 and any recall claim are removed. Optional on Day 8 at most: one own real-traffic clip, vehicle detection only.
2. **Event to alert** in a **separate lightweight CrashCare service in `theme3/`** (architecture option 3, Ojas, 2026-12-11) that reuses ClearPath's dashboard and WebSocket code, with disclosure. A **human confirms or rejects** every camera alert; nothing is dispatched automatically.
3. **Manual incident entry** by the control-room operator. This stands for a 108/112/1033 call, and it is the baseline reporting path.
4. **Seed data for one Telangana NH stretch:** hospitals (capability tier, designated flag, 24x7) and ambulance bases. Every field is sourced or labelled ASSUMPTION/synthetic.
5. **Matching:** nearest available ambulance by ETA (free/busy state only); nearest capable hospital by ETA under the section 2.3 rule (T1 preference off in v1), with designated tie-break. The alert shows both the nearest hospital and the recommended one, so the operator sees the trade-off and makes the decision.
6. **Routing:** OSRM routes and ETAs, ambulance to scene and scene to hospital.
7. **Dashboard:** alert → map → assignment → route, plus the incident timeline (the M1–M3 timestamps from section 2.1). The demo shows M3 next to M2, and includes one case where the rule says "go to nearest, flag transfer". M1 shown live is "demo timing, replayed" (2.4).
8. **Handoff stub to 108/112/1033:** structured alert JSON (webhook) plus a short human-readable text. The integration is SIMULATED; there is no real 108/ERSS API. We present this as "feeds the existing dispatcher", never as a replacement for it.
9. **Simulator and report** as in sections 2.4 and 2.6, built on **Day 5** (Ojas, 2026-12-11); it needs only the ETA matrix and seed data, not detection or the dashboard.
10. **Privacy by default:**
    - no face or number-plate **recognition or tracking**; any face or plate detection is used **only to redact**
    - no raw video persisted; the operator confirms from a short clip viewed in the control room and not stored, and only a blurred or downscaled snapshot is stored
    - retention per object (24 h values are for the demo; real values ASSUMPTION A13, to be set with the deployer):
      - snapshots of unconfirmed or rejected alerts: deleted within 24 h
      - snapshots of confirmed incidents: kept only under an explicit legal hold (medico-legal record, PM-RAHAT police confirmation [E12]), with an access log
      - event metadata: a stated retention period and purpose
    - no patient-level clinical data is carried in v1: no Stage-2 pre-alert, no hospital snapshot, nothing from the "Never" list in section 2.3. The Stage-1 pre-alert carries operational routing fields only and goes to the receiving hospital only. Stage-2 (health data) is future work and needs its own DPDP Act review first (Q9)
    - purpose limitation: no enforcement, no e-challans, no identity; footage is not shared for other purposes
    - obligations under the Digital Personal Data Protection Act, 2023 are still to be checked and cited in the README (not verified)

### Stretch (only if Days 1–7 are on schedule)
- The second camera type (dashcam if v1 used CCTV, or the reverse).
- Pre-filling PM-RAHAT / eDAR fields in the alert payload. Display only; nothing is filed.
- One degradation in the demo (the failure demo): a 10-15 s cut-in in the video, with the full script in the README. The fault is injected and the video says so (decisions.md, "Failure modes, SLO gates and the failure demo").

### Future work (out of v1; Ojas, 2026-12-11)
- Bystander report web app with a Good Samaritan reassurance notice (MV Act s.134A [E13]); no login and no personal data.
- SMS gateway for bystander and crew messages.
- Offline crew app.
- Hospital pre-alert with a manual "ready / not ready" toggle: a hospital-side input; there is no Stage-2 channel and no hospital input in v1.
- Stage-2 pre-alert (patient-level clinical data): needs its own DPDP Act review and a hospital-side agreement first (Q9).
- T1 neurosurgery preference in routing (section 2.3 note).
- Ambulance state machine beyond free/busy, and "last free ambulance" coverage checks.

### Out of scope (and we say so in the README)
- Live integration with real 108/112 ERSS, NHAI ATMS/1033, hospital information systems, or the eDAR/TMS portals.
- Inferring **injury severity** from video. The system flags "possible serious crash" only; severity comes from the caller, crew or clinician rules (Q2).
- Pre-crash work: black-spot prediction, enforcement, e-challans, driver behaviour.
- Face or plate recognition, vehicle re-identification, any identity data.
- Paramedic app, telemedicine, in-ambulance care quality.
- Real-time hospital bed or theatre availability feeds.
- Urban roads, signal pre-emption, green corridors.
- Mass-casualty incidents (several patients split across hospitals).
- Cashless claims processing and payments.
- Large-scale model training. We use thresholding or light fine-tuning on public clips only.
- More than one state or stretch.
- Any lives-saved estimate.

### Feature to Haddon cell to mechanism (kill test)

| Feature | Post-crash cell | Mechanism | Shows up in |
|---|---|---|---|
| Camera detection + confirm | Environment (physical) | Shortens `T_report − T0` when nobody calls, only where ATMS-style coverage is absent | M1, ablation arm 2; operator cost not measured |
| Capable-hospital matching | Environment (social: health system) | Removes the referral leg; costs B minutes to first hospital | M2, S1, ablation arm 3; harm in M3 |
| Routing / ETA | Environment (physical) | Accurate ETAs make the matching decision correct | Enabler only, no claimed effect |
| Dashboard + timeline | Environment (social: multi-agency) | One shared picture; produces the timestamps for M1–M3. Measurement instrument, not a novelty claim (NHAI IMS exists) | Enabler only, no claimed effect |
| 108 handoff stub | Environment (social) | Fits the existing dispatch process | Adoption, not minutes |
| Bystander app (future work, not in v1) | Human | Lowers the cost and fear of reporting | M1 (not simulated) |

---

## 4. Evidence

| ID | Claim used above | Source | Notes |
|---|---|---|---|
| E1 | 2023 figures: 4,80,583 crashes and 1,72,890 deaths. National highways: 1,50,177 crashes (31.2%), 63,112 deaths (36.5%). State highways: 1,05,622 crashes, 39,439 deaths. Two-wheeler riders 44.8% and pedestrians 20.4% of deaths. | MoRTH, *Road Accidents in India 2023* (2025), https://morth.gov.in/sites/default/files/Road-Accident-in-India-2023-Publications.pdf, as reported by PTI, "1.72 lakh people died in 4.80 lakh road accidents in 2023", The Week, 28 Aug 2025, https://www.theweek.in/wire-updates/business/2025/08/28/del82-biz-road-accidents-report.html | We could not open the MoRTH PDF; figures are from PTI. DERIVED: deaths per 100 crashes are NH 42.0, SH 37.3, all roads 36.0. |
| E2 | 2022: the 18:00–21:00 band had the most crashes (94,009; 20.4%); 00:00–06:00 had the fewest. | MoRTH, *Road Accidents in India 2022* (31 Oct 2023), as reported by Business Standard/PTI, Nov 2023, https://www.business-standard.com/india-news/in-2022-most-accidents-reported-from-6pm-9pm-20-of-total-mishaps-morth-123110200742_1.html | National 2023 time-band figures not found. |
| E3 | NH crash survey, 225 respondents: 161 crash victims (mostly truck drivers), 32 relatives, 17 bystanders and 15 rescuers, recruited through district transport and truck associations in several states including Telangana; crashes 2017–2022. About 90% reached the ambulance service; ambulance reached the scene in about 75% (abstract; the results give ~78% overall and ~72% on core highways); 20–30 min to scene near cities and 25–35 min on core highways; nearest hospital about 10–20 km, 15–25 min; hospital choice did not consider trauma facilities; 22 respondents reported onward referral (no rate or denominator given); total access time about 55 min on city-adjacent highways and about 60 min or more on core highways. 69% of crashes were on city-adjacent highways. | Giribabu D et al., "Road accidents on Indian National highways, ambulance reachability and transportation of injured to trauma facility: Survey-based introspection of golden hour", *J Family Med Prim Care* 13(2):704–712, 2024, doi:10.4103/jfmpc.jfmpc_1832_23, https://pmc.ncbi.nlm.nih.gov/articles/PMC11006034/ | **Full text read 2026-12-11.** Self-reported, non-random sample with recall bias; figures differ between abstract and results. Gives no rate for "first hospital not capable", so it cannot supply p (section 2.6). Predates the 2026 NHAI 10-minute rule. In the pitch say "a survey of 225 respondents". |
| E4 | Mumbai tertiary centre, 1,181 major-trauma patients, 70% transferred. Median time to tertiary care 5.10 h for transferred patients vs 1.52 h prehospital for direct admissions. Mortality 27% vs 17%; transfer OR 1.869 (95% CI 1.233–2.561). Prehospital time itself was not associated with mortality. | Dharap SB, Kamath S, Kumar V, "Does prehospital time affect survival of major trauma patients where there is no prehospital care?", *J Postgrad Med* 63(3):169–175, 2017, https://pmc.ncbi.nlm.nih.gov/articles/PMC5525481 | Single urban tertiary centre; observational; not highway-specific. Whenever quoted, say "single Mumbai tertiary centre, observational". |
| E5 | AIIMS Level 1 trauma centre, 4,692 patients. After-hours (18:01–07:59) arrivals were 61.9% of patients and had higher in-hospital mortality (16.1% vs 13.0%), with greater physiological derangement on arrival. | Soni KD et al., "Do the care process and survival chances differ in patients arriving to a Level 1 Indian trauma center, during-hours and after-hours?", *J Emerg Trauma Shock* 12(2):128–134, 2019, https://pmc.ncbi.nlm.nih.gov/articles/PMC6557059 | Association only; supports the night focus but does not prove a reporting delay. |
| E6 | Sangli, 315 crash victims: 20.6% reached care within 1 h. Golden-hour arrival was not significantly associated with mortality. Main hurdles: transport availability (33%) and finances (30%). | Gaikwad SA, Shinde VD, Kothavale SP, *Cureus* 17(2):e78772, 2025, doi:10.7759/cureus.78772, https://pmc.ncbi.nlm.nih.gov/articles/PMC11896012/ | Counter-evidence on time alone. |
| E7 | A 10-minute reduction in medical response time is associated with about one-third lower probability of death (Spain, 1,463 crashes). | Sánchez-Mangas R et al., "The probability of death in road traffic accidents. How important is a quick medical response?", *Accid Anal Prev* 42(4), 2010, doi:10.1016/j.aap.2009.12.012, https://swov.nl/en/publicatie/probability-death-road-traffic-accidents-how-important-quick-medical-response | Read at abstract level only; non-Indian context. |
| E8 | Care at a Level I trauma centre vs a non-trauma centre: 1-year mortality RR 0.75 (10.4% vs 13.8%); in-hospital RR 0.80. | MacKenzie EJ et al., "A national evaluation of the effect of trauma-center care on mortality", *NEJM* 354:366–378, 2006, https://pubmed.ncbi.nlm.nih.gov/16436768/ | US, observational. |
| E9 | 74% of respondents unwilling to help crash victims (SaveLIFE/TNS 2013). Fear of police and legal hassle cited as a main reason (reported as 80–88% of the unwilling). A 2019 follow-up reported 62% still hesitant. | GRSP, "Survey in India reveals that 3 out of 4 bystanders would not help an injured road crash victim", https://www.grsproadsafety.org/survey-in-india-reveals-that-3-out-of-4-bystanders-would-not-help-an-injured-road-crash-victim/ ; Deccan Herald (2019), https://www.deccanherald.com/india/karnataka/bengaluru/despite-law-good-samaritans-711050.html | Secondary reports; the original SaveLIFE report was not opened. |
| E10 | NHAI ATMS standards: VIDES cameras about every 10 km, TMCS cameras every 1 km with automated detection of accidents and stalled vehicles, command centres about every 100 km; VIDES alerts route patrol vehicles and ambulances. | Outlook Business (NHAI press release), 18 Oct 2023, https://www.outlookbusiness.com/news/nhai-upgrades-advanced-traffic-management-system-for-enhanced-road-safety-digital-enforcement | Share of NH already covered by ATMS is unknown (A2). |
| E11 | NHAI highway ambulances must reach crashes within 10 min inside 10 km (Rs 10,000 penalty) and take victims to the **nearest** hospital within one hour of ticket acceptance on NHAI Care; 1033 is the 24x7 helpline. | Deccan Chronicle, 13 Aug 2026, https://www.deccanchronicle.com/amp/nation/current-affairs/nhai-sets-10-minute-deadline-for-highway-ambulances-rs-10000-penalty-for-delay-1978877 ; 1033 AI upgrade: News On AIR, 15 Sep 2026, https://newsonair.gov.in/nhai-to-upgrade-1033-national-highway-helpline-with-advanced-technology/ | News reports of an NHAI order. The "one hour" runs from ticket acceptance on NHAI Care, not from the crash. The same article mentions an NHAI Incident Management System dashboard (per the red-team review). |
| E12 | Cashless scheme in force from 5 May 2025: up to Rs 1.5 lakh per victim for up to 7 days at designated hospitals; stabilisation only elsewhere. **Renamed PM-RAHAT in Feb 2026.** Callers can "dial 112 to obtain details of the nearest designated hospital" and request an ambulance. Hospitals empanelled under AB PM-JAY are deemed designated; others can be designated under NHA guidelines. Stabilisation reported as up to 48 h for life-threatening and 24 h for other cases. Linked to eDAR and NHA TMS 2.0. | **Primary:** PIB (MoRTH), "Government Launches PM RAHAT", 14 Feb 2026, https://pib.gov.in/PressReleasePage.aspx?PRID=2228172 . Secondary: PTI via Deccan Chronicle, 6 May 2025, https://www.deccanchronicle.com/nation/govt-rolls-out-nationwide-cashless-treatment-scheme-for-road-accident-victims-1877259 ; Autocar India, 16 Feb 2026, https://www.autocarindia.com/industry/government-launches-pm-rahat-scheme-for-road-accident-victims-439046 (paraphrases it as "nearest suitable hospital") ; Drishti IAS, 17 Feb 2026, https://www.drishtiias.com/daily-updates/daily-news-analysis/pm-rahat-scheme ; News On AIR, 15 Feb 2026 ; amendment gazette https://egazette.gov.in/WriteReadData/2026/270414.pdf | The PIB quote was supplied by the main session (Ojas's reading); the PIB page returned HTTP 403 to this agent, and a search confirmed the release title and date. AB PM-JAY "deemed designated" is from secondary sources. We could not open the gazette PDF. Check the 24/48 h and 24-hour eligibility rules against the official guidelines before stating them in the pitch. |
| E13 | "Golden hour" is defined in MV Act s.2(12A) as the one hour after a traumatic injury with the highest likelihood of preventing death through prompt care. Good Samaritan protection is in s.134A. | Motor Vehicles (Amendment) Act, 2019, https://morth.gov.in/sites/default/files/notifications_document/Motor%20Vehicles%20(Amendment)%20Act%202019.pdf ; PRS India bill summary, https://prsindia.org/billtrack/the-motor-vehicles-amendment-bill-2019 | Legal definition, not clinical evidence. |
| E14 | eCall is estimated to cut emergency response time by 50% in rural areas and 40% in urban areas. | European Commission, "Interoperable EU-wide eCall", https://transport.ec.europa.eu/transport-themes/smart-mobility/road/its-directive-and-action-plan/interoperable-eu-wide-ecall_en | **Modelled** pre-deployment estimate, not a measured result. Context only. |
| E15 | Mumbai–Pune Expressway deaths down 58.3% since 2016 under the Zero Fatality Corridor model. | MSRDC/Highway Police/SaveLIFE report, via Outlook India, https://www.outlookindia.com/national/zero-fatality-corridor-crash-deaths-down-by-583-on-mumbai-pune-e-way-since-2016-says-report | Taken from TEAM.md; not re-opened. A multi-intervention programme (engineering, enforcement, education, emergency care), not post-crash care alone. **Do not use in the idea document or pitch unless it is re-opened**, and even then only as "stretch-level programmes can work". |
| E16 | 2024: 4,87,707 crashes, 1,77,175 deaths; severity 36.3 deaths per 100 crashes (up from 21.6 in 2005). | MoRTH, *Road Accidents in India 2024*, as reported by The Policy Edge, https://www.policyedge.in/p/morth-road-accidents-report-2024-highways-over-speeding-and-young-adults-remain-key-risks ; report PDF (OpenCity mirror), https://data.opencity.in/dataset/33d29ab0-f9e8-4fc7-b404-c93c1ed8e1b8/resource/30af828c-3513-4c74-a919-8daa708f077d/download/road-accidents-in-india-2024.pdf | Also in the hackathon brief. DERIVED check: 1,77,175 / 4,87,707 = 36.3 per 100. Severity chart (Chart 1.8) in the PDF not read directly. Don't mix with provisional 2024 totals or NCRB figures (different series). |
| - | "About 50% of crash deaths could be averted with hospital admission within the first hour." | Government PM-RAHAT launch communication (News On AIR, 15 Feb 2026); also attributed to Law Commission 201st Report (2006) by secondary sources | **Do not use as an effect estimate.** The underlying study is not named and we could not verify it in the report text. |
| E17 | Field triage. **Red** criteria (e.g. penetrating injury to head, neck or torso; skull deformity; suspected pelvic fracture; amputation above wrist or ankle; active bleeding needing a tourniquet or wound packing; unable to follow commands; RR < 10 or > 29; SpO2 < 90%; SBP < 90 or HR > SBP for ages 10–64): go to the highest-level trauma centre available. **Yellow** criteria (ejection, significant intrusion, death in the same compartment; rider separated from a motorcycle with significant impact; pedestrian or cyclist thrown, run over or hit with significant impact; EMS judgment, e.g. anticoagulants, pregnancy over 20 weeks): go preferentially to a trauma centre, which need not be the highest level. | Newgard CD, Fischer PE, Gestring M et al., "National Guideline for the Field Triage of Injured Patients: Recommendations of the National Expert Panel on Field Triage, 2021", *J Trauma Acute Care Surg* 93(2):e49–e60, 2022, doi:10.1097/TA.0000000000003627, https://pmc.ncbi.nlm.nih.gov/articles/PMC9323557/ ; handout mirror: https://prod-dphhs.mt.gov/assets/publichealth/EMSTS/Trauma/FieldTriageGuidelines2021.pdf | US guideline (ACS/CDC lineage). The criteria were read from the handout. Adapted, not validated, for Indian BLS crews. |
| E18 | Major trauma destination: usually a major trauma centre. Take the patient to an MTC if the journey is 60 minutes or less; divert to a trauma unit first only if the airway cannot be kept open or the MTC journey is over 60 minutes (rec. 1.2.3, in the context of RSI). Pre-alert content (rec. 1.8.3): age and sex, time of incident, mechanism, suspected injuries, signs including vitals and GCS, treatment so far, ETA, special requirements, call sign. Haemorrhage "is the main cause of death in patients with major trauma" (research recommendation). | NICE, "Major trauma: assessment and initial management", guideline NG39, 17 Feb 2016, https://www.nice.org.uk/guidance/ng39 | UK system with paramedic crews. The 60-minute figure is an operational journey-time rule, not evidence of a survival threshold. Read from the guideline PDF. |
| E19 | Golden hour evidence: in 3,656 injured patients with abnormal field physiology (146 EMS agencies, 51 trauma centres), no EMS time interval was significantly associated with mortality. | Newgard CD et al., "Emergency medical services intervals and survival in trauma: assessment of the 'golden hour' in a North American prospective cohort", *Ann Emerg Med* 55(3):235–246, 2010, doi:10.1016/j.annemergmed.2009.07.024, https://pmc.ncbi.nlm.nih.gov/articles/PMC3008652/ | US/Canada; observational. Abstract level. |
| E20 | A literature and historical search found no scientific evidence supporting a strict "golden hour". | Lerner EB, Moscati RM, "The golden hour: scientific fact or medical 'urban legend'?", *Acad Emerg Med* 8(7):758–760, 2001, doi:10.1111/j.1553-2712.2001.tb00201.x, PMID 11435197 | Commentary/review. Abstract level. |
| E21 | Peer review of 2,057 in-hospital trauma deaths (within 30 days) at five urban Indian university hospitals: 58% were judged preventable. The main areas for improvement were airway management and haemorrhage control during resuscitation. | Roy N, Kizhakke Veetil D, Khajanchi MU et al., "Learning from 2523 trauma deaths in India – opportunities to prevent in-hospital deaths", *BMC Health Serv Res* 17:142, 2017, doi:10.1186/s12913-017-2085-7, https://pmc.ncbi.nlm.nih.gov/articles/PMC5314603/ | All trauma, not only road crashes; in-hospital deaths at urban tertiary centres; judged by peer review. **Not** a highway or post-crash preventable share. Context only. |
| E22 | Modelled: 1.73–1.97 million injury deaths a year (34–38%) in LMICs could be avoided if their case-fatality rates matched high-income countries. | Mock C, Joshipura M, Arreola-Risa C, Quansah R, "An estimate of the number of lives that could be saved through improvements in trauma care globally", *World J Surg* 36(5):959–963, 2012, doi:10.1007/s00268-012-1459-6, PMID 22419411 | Global modelling of all injuries; not India-highway-specific. Context only. |
| E23 | Maharashtra 108, November 2022, emergency calls (16,197 records). Average times: time at scene 12.12 min; patient handover at hospital 10.85 min; base to scene 23.15 min; scene to hospital 39.41 min. Hospital-to-hospital transfers: average total response 222.8 min (transport 74.34, handover 13.84). | Jana A, Sarkar A, Parmar V, Saunik S, "Examining district-level disparity and determinants of timeliness of emergency medical services in Maharashtra, India", *Sci Rep* 13:21239, 2023, doi:10.1038/s41598-023-48713-1, https://pmc.ncbi.nlm.nih.gov/articles/PMC10692338/ | All emergency types, not trauma-specific; averages, not medians; one state, one month. |
| E24 | 2023, all roads: fatal accidents 1,60,509 (33.4%), grievous-injury accidents 1,58,576 (33.0%), minor-injury 27.9%, non-injury 5.8%. A grievous-injury accident means at least one victim needing hospitalisation (with or without ICU). National highways: 1,50,177 accidents, of which 57,467 fatal; 63,112 killed; 64,772 grievously and 78,259 minorly injured. NH deaths by road user: two-wheelers 26,801 (42.5%), pedestrians 11,180 (17.7%), cars/taxis/vans 10,564 (16.7%). Telangana, all roads: 22,903 accidents, 7,186 fatal, 2,476 grievous. Rural areas had 68.5% of deaths. | MoRTH, *Road Accidents in India 2023* (published Jul 2025), Tables 1.4, 2.11, 7.1, Annexures 7, 12, 13 and Appendix II, https://morth.gov.in/backend/documents/uploaded/Road-Accident-in-India-2023-Publications.pdf | Read directly; it matches the E1 headline figures. DERIVED: fatal share of NH accidents is 38.3%; fatal + grievous share is 66.4% on all roads and 42.2% in Telangana. Police data under-record minor and non-injury crashes. No NH grievous-accident count is published. |
| E25 | MoHFW trauma care facility levels: Level III does initial evaluation and stabilisation (district or sub-district hospital); Level II gives definitive care for severe trauma with emergency physicians, surgeons, orthopaedic surgeons and anaesthetists in-house; Level I is sited at medical college hospitals. Facilities are planned along NH/SH at intervals. | MoHFW, "Programme brief – Trauma component", https://main.mohfw.gov.in/sites/default/files/Prog%20brief%20Trauma%20component%20.pdf ; DGHS, National Programme for Prevention & Management of Trauma and Burn Injuries, https://dghs.mohfw.gov.in/national-burn.php | **Snippet-level only**: the programme brief PDF could not be opened. Check it before quoting exact staffing or bed numbers. Used only to name our tiers. Our tiers **map loosely** to these levels; never write "T2 = MoHFW Level II". |
| E26 | Trimodal distribution of trauma deaths: immediate (at the scene, non-survivable), early (hours; bleeding, airway, head injury) and late (days to weeks; sepsis, organ failure). | Trunkey DD, "Trauma", *Scientific American* 249(2):28–35, Aug 1983 (print citation; no stable article URL found). Later challenge: Gunst M et al., "Changing epidemiology of trauma deaths leads to a bimodal distribution", *Proc (Bayl Univ Med Cent)* 23(4):349–354, 2010, PMID 20944754, https://pubmed.ncbi.nlm.nih.gov/20944754/ | Concept only; neither paper re-opened. Later studies in mature trauma systems report a different pattern. Cite no percentages from it. Nothing in the argument depends on it; drop it if a judge questions it. |
| E27 | Tamil Nadu Accident and Emergency Care Initiative (TAEI): a state programme (launch reported as 2016) covering pre-hospital care, in-hospital care and rehabilitation; about 80 TAEI centres assigned to levels (Level 1/2/3) after a gap analysis; 946 ambulances with 2,320 EMTs run by GVK EMRI under PPP; treatment protocols "framed and uniformly implemented across the TAEI centers"; a daily trauma-data app built with IIT Madras. The programme reports a decrease in mortality without published figures. Telangana's TERI was designed on a Tamil Nadu model. | IIT Madras RBG Labs, "Tamil Nadu Accident and Emergency Care Initiative (TAEI)", https://ed.iitm.ac.in/~vb/rbg/Research/PublicPolicy/TAEI.html ; TAEI trauma-registry evaluation (IIT Madras CTAP, Apr 2025), https://hss.iitm.ac.in/ctap/wp-content/uploads/2025/04/TREval-Report-220425.pdf ; TERI link: Telangana Today, 31 Aug 2024 (see E29) | The IIT Madras page was read; the evaluation PDF could not be parsed, and its level details come from a search summary. We found **no published TAEI rule** for which level a seriously injured patient should be taken to. Evidence that tiered state trauma networks are accepted practice in India; not an outcome estimate. |
| E28 | **DROPPED 2026-12-13 (Ojas): not used, no claim, no further effort.** Tamil Nadu "Innuyir Kaappom – Nammai Kaakkum 48" (G.O.(Ms) No. 46, Health and Family Welfare, 3 Feb 2022): free care for the first 48 h for road-crash victims; covers prehospital triage and transport by ambulance with in-transit care, and resuscitation and stabilisation in hospital; includes "Critical Criteria for Pre-Hospital Triage by EMTs (Equivalent to Red Triage)"; inter-facility transfer within the empanelled network (609 hospitals reported). G.O.(Ms) No. 419 later raised the 48-h ceiling to Rs 2 lakh. | G.O.(Ms) No. 46 (2022), https://kygcms.tn.gov.in/cms_migrated/document/GO/hfw_e_46_2022.pdf ; G.O.(Ms) No. 419, https://cmchistn.com/circular/G.O%20(MS)%20No.419%20Nammai%20Kakkum%2048-%20To%20increase%20ceiling%20limit%20for%20cashless%20Treatment.pdf | **Search-snippet level only**: the G.O. server refused the connection and the OCR text is garbled. A search summary also claimed a related 2022 order sends Red-category patients to the nearest empanelled Level 1 hospital within 20–30 km; that order (a scanned PDF) **could not be read, so the claim is unverified and must not be quoted**. If it is confirmed, it is the closest published Indian destination rule we know of, and our novelty wording must cite it. |
| E29 | Telangana Emergency Response Initiative (TERI), launched Apr 2023: 55 trauma care centres linked to the major national highways (NIMS, 17 DME teaching hospitals, 21 district hospitals, 16 TVVP area hospitals); trauma patients are "brought to the nearest trauma care centre by a 108 ambulance"; colour-coded triage areas. In Aug 2024 roll-out was reported delayed and "under review". In Apr 2026 the Health Minister announced 109 trauma care centres along national and state highways, with help to reach the scene "within ten minutes". | Telangana Today, 21 Apr 2023, https://telanganatoday.com/telangana-set-to-launch-specialised-trauma-care ; Telangana Today, 31 Aug 2024, https://telanganatoday.com/telangana-emergency-response-initiative-hit-by-inordinate-delays ; Full Hyderabad, 9 Apr 2026, https://news.fullhyderabad.com/hyderabad-news/109-trauma-centres-along-highways-in-telangana-rajanarasimha-33606.html | News reports. Current operational status of the centres is unknown. No levels or capability criteria are published in these reports. Supports the "nearest" baseline in Telangana and is a candidate source for the hospital list (2.6). |
| E30 | Project Sanjeevani (launched 15 Apr 2026): described as "India's first fully integrated trauma care and highway rescue protocol", piloted on the **251-km NH-44 stretch Hyderabad–Adilabad**; implemented by SaveLIFE Foundation with the Telangana government and NHAI, supported by Vertis Foundation. Quick-response teams at toll plazas expected to reach crashes within 10 minutes; on-site assessment and advance alerts to hospitals; real-time crash alerts; trauma life-support training in seven corridor districts. In Dec 2026 the CHCs at Ramayampet and Toopran on NH-44 were upgraded as "Trauma Stabilisation Centres" with equipment worth Rs 11–12 lakh each (defibrillators, monitors, ECG, crash carts, Boyle's apparatus, airway tools); patients are referred onward after stabilisation. They see about 110–120 and 140–150 trauma cases a month respectively. | Siasat, 16 Apr 2026, https://www.siasat.com/indias-first-integrated-highway-trauma-care-system-launched-in-telangana-3453907/amp/ ; Drishti IAS, 20 Apr 2026, https://www.drishtiias.com/state-pcs-current-affairs/project-sanjeevani-launched-in-telangana/print_manually ; Telangana Today, 7 Dec 2026, https://telanganatoday.com/telangana-upgrades-two-nh-44-health-centres-for-emergency-trauma-care ; Indian Pharma Post, https://www.indianpharmapost.com/news/telangana-launches-project-sanjeevani-indias-first-integrated-highway-trauma-rescue-protocol-on-nh-44-19762 | **News source, verify against an official source if possible.** No routing rule or outcome data found. It already does alerting and hospital pre-alerts on NH-44, with a stabilise-then-refer design. NH-44 was therefore rejected as the demo stretch; Sanjeevani is our reference model, not a partner (no contact made). |
| E31 | Telangana's implementation of the central cashless scheme is led by the Aarogyasri Trust (with the Transport Department and Police), based on the Rajiv Aarogyasri network of over 500 hospitals. The Trust has mapped network hospitals, identified black spots from 108 data, and collected details of hospitals offering polytrauma services. Telangana later formally joined PM-RAHAT. | ETV Bharat, 27 Jan 2026, https://www.etvbharat.com/en/state/telangana-to-implement-cashless-treatment-scheme-for-road-accident-victims-enn26012705453 ; Deccan Chronicle, https://www.deccanchronicle.com/southern-states/telangana/telangana-joins-pm-rahat-scheme-cs-reviews-implementation-1998562 | News reports; the Deccan Chronicle piece was seen in search results only. Whether the polytrauma list is public is unknown. Candidate data source and likely deployer partner. |
| E32 | NH-65 between Hyderabad and Kodad: "over 160 accidents" reported in 2025, about 40 deaths, 17 black spots. | Deccan Chronicle, 25 Aug 2026, https://www.deccanchronicle.com/southern-states/telangana/trauma-care-center-stuck-in-tangle-between-nhai-tg-government-1982252 | **News source, verify against an official source if possible.** One article. Other reports use other periods and segments and must not be merged with it: Telangana Today (8 Jul 2024) gives NH-65 overall 17 black spots, over 500 accidents and over 120 deaths in 2023-24. |
| E33 | A trauma care centre near the Korlapahad toll plaza on NH-65: planned, foundation stone July 2024, stalled in 2026 by a dispute between NHAI (which objected to construction on its land) and the state health department. | Deccan Chronicle, 25 Aug 2026 (as E32) ; Telangana Today, 8 Jul 2024, https://telanganatoday.com/telangana-adp-india-to-construct-trauma-care-center-at-korlapahad-toll-plaza-in-nalgonda | **News source, verify against an official source if possible.** Used only as "planned, stalled in 2026 dispute". We do not claim it left an unfilled gap: whether the need is still unserved is unknown. A Nakrekal 100-bed hospital with a trauma centre was scheduled for inauguration on 5 Sep 2026 (Deccan Chronicle, https://www.deccanchronicle.com/southern-states/telangana/telangana-cm-to-inaugurate-100-bed-hospital-at-nakrekal-on-september-5-1984091); only pre-inauguration news has been seen, so its tier is "unverified" and the headline figure is reported with and without it (2.6). |
| E34 | NHAI asked car drivers not to travel on NH-65 from 2:00 to 5:30 am, after fatal crashes; speed limit at black spots cut from 100 to 80 kmph. | Deccan Chronicle, 5 Aug 2025, https://www.deccanchronicle.com/southern-states/telangana/speed-limit-at-black-spots-on-hyderabad-vijayawada-highway-reduced-to-80-kmph-1895687 | **News source, verify against an official source if possible.** Covers about 270 km (Malkapur to Nandigama, 40 black spots), not only our segment; whether it is still in force is unknown. Supports reporting night as a slice; it says nothing about reporting delay (A1). |

---

## 5. Assumptions register

| ID | Assumption | How we handle it |
|---|---|---|
| A1 | On non-urban NH stretches the first report can come many minutes after the crash, and later at night than by day (fewer passers-by, incapacitated victims, bystander hesitancy). | Not measured in India. Sweep the median; show the break-even point (2.6). Night is a reporting slice, not the problem boundary (Ojas, 2026-12-11). |
| A2 | Camera coverage fraction of the stretch; real ATMS coverage is unknown. | Sweep {0.25, 0.5, 1.0}. |
| A3 | Operator confirmation of a camera alert takes 1–2 min, **and a trained operator is watching 24x7**. | Measure confirmation time in the demo if possible. 24x7 staffing is a real cost: it must come from existing 108/ATMS control-room staff or an added seat (section 8.4), and operator minutes on alerts are not measured in v1. |
| A4 | Call-handling-to-dispatch is 2–5 min in both arms. | Conservative: the system gets no credit here. |
| A5 | Fraction of crashes with a serious casualty `s`. | Clinician Q11: sweep {0.4, 0.66}; 0.66 is an upper anchor from MoRTH [E24]. |
| A6 | Ambulance busy probability. | Sweep. |
| A7 | 108 "dispatch" equals "vehicle assigned": in CrashCare, the moment the operator accepts the assignment (`T_dispatch`, 2.1). The handoff stub is a "handoff", never "crew notified". | Both simulator arms use the same call-handling-to-dispatch value (A4), so the definition cannot bias M1 between arms. |
| A8 | Ambulance base spacing. NHAI deployment is reported variously as 20 km or 50–60 km. | Use real 108/NHAI base data if found, else label as synthetic. |
| A9 | Scene time 12 min (5–20), +15 min (10–30) if entrapment. | Clinician Q7; 108 average [E23], not trauma-specific. |
| A10 | The demo segment (NH-65, Hyderabad ORR towards Kodad) is representative of non-urban NH stretches without a Sanjeevani-style programme. | State as a limitation. |
| A11 | Stabilise-and-refer delay at a non-capable hospital: median 90 min, range 30–240 min. | Clinician Q6; sweep {30, 60, 120, 240}. [E4] is an upper calibration point. |
| A12 | OSRM free-flow speeds are close enough for night-time NH travel. | Limitation. |
| A13 | Retention: 24 h for unconfirmed or rejected snapshots; confirmed-incident snapshots only under legal hold; metadata for a stated period. | Demo values. Real values to be set with the deployer and checked against the DPDP Act, 2023 (not yet verified). |
| A14 | Crew re-triage wrongly calls a serious casualty GREEN at rate 0–0.3. | Clinician Q2; no Indian under-triage data. Sweep {0, 0.1, 0.3}. |
| A15 | Bypass extra-minutes caps 30 min (RED/P1) and 20 min (YELLOW/P2/UNKNOWN); 60-min absolute cap. | Clinician Q3; sweep {15, 30, 45, 60}. The 60-min cap follows [E18]. |
| A16 | Designation margins C + 10 min (RED/P1) and C + 15 min (others). | Clinician Q8; to be agreed with dispatch-OR. Sweep {0, 10, 20}. |
| A17 | Baseline response under the NHAI rule: ≤ 10 min within 10 km of a highway ambulance base [E11]. | Regime (ii) in 2.4; sweep the share of crashes meeting it. Compliance is not reported anywhere we found. |
| A19 | Alert level assigned to phone-reported crashes (P1/P2/P3); the level decides whether matching applies (P3 goes to the nearest T3+). Default P2. | Sweep {P1, P2, P3} in 2.4. |
| A18 | Pilot go/no-go thresholds, audit effort and cost-sizing values in section 8. | All ASSUMPTION; to be replaced by the sponsor's figures before a pilot starts. |

---

## 6. What this does not solve (limitations, for the README)

- **Deaths at the scene from non-survivable injuries.** Nothing post-crash helps these victims. Some early scene deaths (blocked airway, external bleeding) can only be prevented by first aid within minutes, which CrashCare does not provide.
- **Crashes outside camera coverage, and missed detections.** Night and low light are the hardest case for the model. These fall back to today's phone-call path.
- **Ambulance shortage, care quality inside the ambulance, and hospital capacity.** If the capable hospital is full, routing there does not help. Real-time capacity is out of scope.
- **Evidence gap.** Indian evidence on whether faster prehospital time alone lowers mortality is mixed [E4, E6]. Our gains are SIMULATED minutes, not observed outcomes.
- **Integration.** Integration with 108/112/1033 is a stub. Real adoption would need agreement from the state 108 operator, NHAI and the hospitals (section 8).
- **Bypass has a cost.** Going past the nearest emergency department delays the start of any hospital care (M3). The caps and the life-threat override limit this but do not remove it, and with basic-life-support crews the cost is real (clinician Q3).
- **Hospital data.** Most 24x7 staffing fields are not published and will be ASSUMPTION until a field audit; a "capable" label is only as good as its last verification. Real-time bed and theatre availability is out of scope.
- **The matching gain depends on an assumption.** Its size scales with the stabilise-and-refer delay (A11), which has no Indian measurement; only the share of the stretch where nearest ≠ capable can be anchored in real data (2.6).
- **Detection may add nothing where coverage exists.** On stretches with ATMS or Project Sanjeevani alerts, the detection gain is close to zero by design (2.4, regime ii).
- **Overrides.** Families, police or private hospitals may override the destination in practice. Overrides are allowed and logged; a pilot would measure the rate.
- **Local protocols.** Where a state runs stabilise-then-refer centres (for example [E30]), a blanket bypass rule could conflict with the local protocol. CrashCare must encode the local rule, not replace it.
- **Evidence on detection.** Recall is measured on public clips, which are not representative of NH CCTV at night.

---

## 7. Questions for trauma-ems-clinician: ALL ANSWERED (2026-12-11)

Status: Q1–Q11 answered by trauma-ems-clinician on 2026-12-11; tiers confirmed by Ojas on 2026-12-11, with the T1 preference and the head-injury sweep out of v1 (section 2.3 note). The implementable rules are in section 2.3; the reasoning is below.

1. **Q1. Capable hospital:** what is the minimum resource set per severity level (ED, surgeon, anaesthetist, OT, CT, blood, ICU, neurosurgery)? Should there be tiers?
   - **Answer:** Yes, use tiers: T1 comprehensive, T2 definitive trauma, T3 stabilisation, T0 not a destination (section 2.3). "Capable" for a serious casualty means **T2 or higher**: 24x7 emergency department, general surgeon, orthopaedic surgeon, anaesthetist, operating theatre, CT, on-site blood and an ICU with a ventilator. T1 adds 24x7 neurosurgery and is preferred when head-injury signs are present.
   - **Options considered:**
     - A single capable/not-capable flag: simpler, but it cannot express the extra need of a severe head injury.
     - Three tiers (chosen): fits the MoHFW Level I/II/III structure [E25] and seed data we can realistically source.
     - Full ACS trauma levels: needs verification data that Indian hospitals do not publish.
   - **Why these items:** the early deaths we target come from bleeding, airway failure and bleeding inside the skull [E18, E21]. Treating them needs an operation (surgeon, anaesthetist, OT), blood, imaging to find the bleed (CT) and post-operative ventilation (ICU). A hospital missing any one of these will usually refer, which is the delay shown in [E4].
   - **ASSUMPTION (clinician-proposed):** on-call specialists count if they are on site within 30 min, and a blood storage unit is accepted for T2 but flagged. These would change if the MoHFW Level II norms [E25] or state empanelment criteria say otherwise.

2. **Q2. Severity at alert time:** when only video plus maybe a caller is available, what severity levels can dispatch realistically use? What is the default for "unknown": capable hospital or nearest?
   - **Answer:** Four levels: P1 likely life-threatening (human report only), P2 high-risk mechanism, P3 likely minor (human report only), and UNKNOWN (section 2.3). **UNKNOWN is handled as P2**, so the provisional destination is a capable hospital, within the bypass caps of Q3.
   - **Camera limits:** a camera can only see mechanism, so it can set P2 or UNKNOWN but never P1 or P3.
   - **Final destination:** set by the crew's re-triage at the scene using the CDC/ACS red/yellow criteria [E17].
   - **Why:**
     - Defaulting to "nearest" for unknowns reproduces the referral delay we are trying to remove [E3, E4].
     - Defaulting everything to P1 causes alarm and ambulance fatigue.
     - The P2 signals mirror the CDC/ACS yellow "mechanism" criteria [E17]. Two-wheeler riders and pedestrians are high-risk by default; together they account for about 60% of NH deaths (DERIVED from [E24]).
     - Because the crew re-triages at the scene, over-triage at alert time costs little: it mainly changes the pre-alert.
   - **Simulation:** draw true severity from `s` (Q11). Crew re-triage misclassifies serious casualties as GREEN at a rate swept over {0, 0.1, 0.3}. This is an ASSUMPTION; we found no Indian under-triage data.

3. **Q3. Bypass rule:** how many extra minutes past the nearest hospital are acceptable to reach a capable one, for each severity level? When should "stabilise at nearest first" win?
   - **Answer:**
     - RED/P1: go to C (T2+) if C ≤ 60 min and C − N ≤ 30 min.
     - YELLOW/P2/UNKNOWN: go to C if C ≤ 60 min and C − N ≤ 20 min.
     - Otherwise: go to the nearest T3+ hospital, set `transfer_flag` and pre-alert C.
     - GREEN/P3: nearest T3+ hospital.
     - "Stabilise at the nearest hospital first" wins only when the crew reports an immediate threat it cannot manage on the way: an airway it cannot keep open, external bleeding it cannot control, or cardiac arrest.
   - **Why:**
     - If the patient goes to N and is referred, definitive care starts no earlier than N + the stabilise delay (Q6) + the transfer leg. The transfer leg is at least C − N, so going direct always reaches definitive care sooner, by at least the stabilise delay.
     - The real cost of bypassing is a later start of *any* hospital care. That matters most with basic-life-support crews, so the extra-minutes caps are tighter than NICE's.
     - The 60-minute absolute cap follows NICE NG39's journey-time rule [E18], an operational rule, not a survival threshold.
     - RED gets a larger allowance than YELLOW because CDC/ACS sends red-criteria patients to the highest level available [E17].
   - **ASSUMPTION (clinician-proposed):** the 30- and 20-minute extra caps. Sweep {15, 30, 45, 60}.
   - **Report:** log ambulance cycle time so the cost of over-triage is visible.
   - **What would change it:** Indian data on outcomes of BLS bypass versus referral.

4. **Q4. Golden hour:** is it acceptable to use 60 min (the MV Act legal definition) as a reporting threshold, given that the clinical evidence for a strict 60-minute window is debated? What wording should the pitch use?
   - **Answer:** Yes, but only as a **reporting threshold** (S2), cited as the legal definition [E13].
   - **Pitch wording:** "CrashCare aims to cut the time to definitive care. Faster definitive care matters most for the most severely injured. The evidence for a fixed 60-minute window is debated [E19, E20], and in Indian studies transfer between hospitals, rather than time alone, was linked with death [E4, E6]."
   - **Vetoed:** "save lives within the golden hour", "every minute saves X lives", and any claim that patients arriving after 60 minutes die or that those arriving within it survive.

5. **Q5. Mechanisms of death:** what wording should we use for the post-crash deaths that faster definitive care could prevent (for example haemorrhage, airway compromise, severe head injury)?
   - **Answer:** "Among people still alive when help arrives, the deaths that faster definitive care can most plausibly prevent are from bleeding (chest, abdomen, pelvis, limbs), a blocked airway or breathing failure, and bleeding inside the skull. These need surgery, blood, airway control or neurosurgery, not first aid alone. Some victims die at once from injuries no one can survive; nothing after the crash helps them."
   - **Why:**
     - NICE names haemorrhage as the main cause of death in major trauma [E18].
     - An Indian review of trauma deaths found airway management and haemorrhage control to be the main gaps [E21].
     - The early-death peak is a concept from the trimodal model [E26].
   - **Do not attach percentages** to any of these mechanisms.
   - **Do not say** that NH crash victims are "mostly alive after the crash". MoRTH counts deaths by road user, not by time of death (section 1 was corrected for this).

6. **Q6. Stabilise-and-refer delay:** what is a realistic range at a non-capable hospital on an Indian highway?
   - **Answer:** median 90 min, range 30–240 min, sweep {30, 60, 120, 240}. Add re-dispatch plus the OSRM transfer ETA on top. This is an **ASSUMPTION (clinician-proposed)**: we found no Indian measurement of door-in-door-out time.
   - **Calibration points:**
     - Transferred patients in [E4] reached the tertiary centre a median of 5.1 h after injury, against 1.52 h for direct admissions. The crude gap of about 3.6 h (DERIVED, different patients, includes travel) supports a 240-min upper value.
     - Maharashtra 108 hospital-to-hospital trips averaged 222.8 min of total response time [E23].
   - **What would change it:** 108 transfer timestamps or TITCO registry data.

7. **Q7. Scene time and handover time:** what ranges should the simulation use?
   - **Answer:**
     - Scene time: 12 min, sweep 5–20, plus 15 min (range 10–30) when someone is trapped.
     - Handover: 10 min, range 5–20.
   - **Source:** Maharashtra 108 averages for emergency calls were 12.12 min at the scene and 10.85 min for handover [E23]. These are not trauma-specific. The entrapment add-on is an ASSUMPTION (clinician-proposed).
   - **How handover is used:** it is **not** part of M2, which ends on arrival. It does count toward ambulance turnaround and availability (A6).

8. **Q8. Designated vs capable:** if the nearest capable hospital is not PM-RAHAT-designated and a designated one is further away, what is the rule and the margin? (Agree with dispatch-OR.)
   - **Answer:** Capability first: never drop a tier to reach a designated hospital. Among hospitals at the required tier that also meet the Q3 caps, prefer a designated one if its ETA ≤ C + 10 min (RED/P1) or C + 15 min (YELLOW/P2/UNKNOWN). No designation preference for GREEN/P3 (decision 2026-12-13). Always show designation status.
   - **Why:** a non-designated hospital may stabilise and then move the patient on, risking a second transfer [E12]. Cost was a main barrier to care in [E6]. Neither reason justifies losing clinical capability.
   - **ASSUMPTION (clinician-proposed):** the margins, pending agreement with dispatch-OR. Sweep {0, 10, 20} to show the effect on M2.

9. **Q9. Hospital pre-alert:** what minimum information should the receiving hospital get on a pre-alert?
   - **Answer (revised, clinician-approved 2026-12-12; Ojas approved the same day: Stage-1 only in v1, no Stage-2 channel).** The first answer adapted NICE NG39 rec. 1.8.3 [E18] into two stages. v1 sends **Stage 1 only**. Clinical detail between crew and hospital stays on the voice call that already exists, outside CrashCare; the system does not carry, store or relay it.
   - **Stage 1 (v1), at dispatch, updated at `T_depart`:**
     - `incident_id`, location (place or landmark), `T0` (estimated) and `T_report`
     - mechanism flags only: vehicle types, two-wheeler/pedestrian/cyclist involved, rollover, fire, ejection, entrapment, heavy vehicle; no free-text mechanism description
     - number of casualties visible or reported (a count, nothing else)
     - alert-time level (P1/P2/P3/UNKNOWN); at `T_depart` the crew priority (RED/YELLOW/GREEN, one per incident) may replace it as "level", under the rule in section 2.3
     - ambulance call sign and ETA to the scene; after `T_depart`, ETA to this hospital
     - `transfer_flag`: set when the patient goes to the nearest hospital for stabilisation and this hospital is the capable one pre-alerted for a possible transfer
     - the pre-alert goes to the receiving hospital only, and pre-alert sends appear as timeline events with no clinical content
     - no snapshot in v1: a hospital does not need the scene image to prepare, and it is the most identifying item. Backend and architecture should drop the hospital snapshot channel for v1.
   - **Never send:** names, number plates, faces, or any item in the "Never" list in section 2.3.
   - **Future work (not in v1): Stage 2, at `T_depart` (crew update), per patient.** This is health data. If it is ever built, it needs its own review of the DPDP Act 2023 obligations, consent and access design, and a hospital-side agreement first:
     - age band and sex
     - suspected injuries
     - signs: AVPU or GCS, breathing, external bleeding, pulse and BP if measured
     - treatment given
     - resources needed: CT, OT, blood, neurosurgery
     - PM-RAHAT eligibility flag
     - crew callback number
     - (triage colour is no longer in this list: in v1 it is the incident-level `crew_priority` of section 2.3)

10. **Q10. Preventable share:** is there an Indian source you would endorse for the share of highway crash deaths that are potentially preventable by post-crash care? If not, we state none.
    - **Answer:** None. We state that no Indian estimate exists for highway crash deaths preventable by post-crash care.
    - **Context only (state the population each time):**
      - [E21]: 58% of in-hospital trauma deaths at five urban Indian university hospitals were judged preventable by peer review. This covers all trauma, not highways.
      - [E22]: a global model of all injuries in LMICs, 34–38%.
    - **Do not use** the "50% averted" claim (section 4).

11. **Q11. Severity mix:** what fraction of NH crashes should the simulation assume have at least one serious casualty?
    - **Answer:** sweep `s` ∈ {0.4, 0.66}, and report both.
    - **Where 0.66 comes from:** fatal plus grievous-injury accidents are 66.4% of all police-recorded accidents in 2023 (DERIVED from [E24]). A grievous-injury accident means at least one victim needed hospitalisation.
    - **Why 0.66 is an upper anchor:**
      - Police data under-record minor and non-injury crashes.
      - Some fatal accidents have only on-scene deaths and no surviving serious casualty.
    - **Why sweep down to 0.4:** Telangana's all-road figure is 42.2% (DERIVED), with an unusually low grievous count.
    - **NH figures:** MoRTH does not publish NH grievous-accident counts; 38.3% of NH accidents are fatal (DERIVED).
    - **Head-injury sub-flag:** if the simulation models the T1 preference, the fraction of serious casualties with suspected severe head injury is swept over {0.2, 0.4}. This is an ASSUMPTION with no source. Alternatively, omit the T1 preference in v0.
    - **v1 decision (Ojas, 2026-12-11):** the T1 preference is omitted in v1, so this sweep is not run.

---

## 8. Feasibility, pilot and cost (idea-document point 8)

Owner: road-safety-domain-lead; trauma-ems-clinician reviews the hospital side. Nothing here has been discussed with any agency. Every threshold and sizing value is ASSUMPTION A18 unless a source is given.

### 8.1 Who deploys it

| Option | Owns | Strength | Weakness |
|---|---|---|---|
| (a) State health department with the state 108 operator; in Telangana the Aarogyasri Trust holds the hospital network and PM-RAHAT data [E31] | Ambulance dispatch, hospital lists, PM-RAHAT implementation | Hospital capability is a health-system fact; the destination decision is made by 108 dispatchers and crews | One agreement per state; the 108 operator's dispatch software is a separate vendor |
| (b) NHAI, through ATMS command centres, NHAI Care and 1033 [E10, E11] | NH cameras, highway ambulances, incident tickets | National network, cameras already in place | Runs no hospitals; its own order says "nearest hospital" |
| (c) State 112 ERSS | The PM-RAHAT call entry point [E12] | Already gives callers the nearest designated hospital | Police-led; does not dispatch on clinical criteria |
| (d) An existing corridor programme such as Project Sanjeevani (Telangana + NHAI + SaveLIFE) [E30] | Multi-agency protocol on one NH-44 corridor, quick-response teams, trauma stabilisation centres | Agencies already working together on exactly this problem; fastest route to a pilot | One corridor; an NGO-implemented pilot, not a permanent owner |

**Decided (Ojas, 2026-12-11):** sponsor (a), the state health department, with the 108 operator as the user of the decision panel; NHAI (b) and 112 (c) are data partners (ATMS alerts, highway-ambulance positions, call records). Project Sanjeevani, run with SaveLIFE Foundation [E30], is the **reference model, not a partner**: no contact has been made. Reason: the decision CrashCare improves (which hospital) belongs to the health system, while detection and response time, which NHAI owns, are not our claim.

**Relation to Project Sanjeevani:** CrashCare is designed so it could plug into a Sanjeevani-style corridor [E30]. We have not seen how Sanjeevani selects hospitals, and nobody there has endorsed this; no contact has been made. NH-65 is the demo stretch because Sanjeevani already runs on NH-44, not because NH-65 has an unserved gap.

### 8.2 How it fits existing systems
- **Decision support, not a new dispatcher.** CrashCare is a panel and webhook next to the existing 108 dispatcher screen and NHAI IMS. It never dispatches by itself; a human confirms every alert, and every operator or crew override is logged with a reason.
- **Inputs it reuses:** 108/112/1033 calls entered by the operator; ATMS-style alerts where they exist; CrashCare camera events only where coverage is missing.
- **Outputs:** nearest vs recommended hospital with the ETA difference and reason; a Stage-1 pre-alert to the receiving hospital only (no Stage-2 in v1); PM-RAHAT designation flag on every alert; one timestamped timeline that 108, NHAI and the hospital can read.
- **Local protocols are configuration.** Bypass caps, the stabilise-first override and any state rule (for example a stabilise-then-refer trauma stabilisation centre [E30]) are parameters the sponsor sets with its clinicians, not hard-coded choices.
- **Policy hooks:** designated hospitals and the PM-RAHAT flag [E12]; eDAR fields pre-filled for display only (stretch); any bystander-facing text carries the Good Samaritan notice, MV Act s.134A [E13] (future work).

### 8.3 Pilot: shadow mode first
- **Phase 0, hospital capability audit (about 4–6 weeks, ASSUMPTION).** Verify every section 2.3 field for each hospital in the stretch catchment, by phone or visit with the sponsor. Publish the sourced share and set a refresh cycle (quarterly, ASSUMPTION).
- **Phase 1, shadow mode (3 months on one 100–150 km stretch).** The system recommends; people act as they do today. Every recommendation is logged against what actually happened. Pilot metrics:
  - S1 observed from real 108 records (share of serious casualties whose first hospital was T2+)
  - observed inter-facility transfer rate for serious casualties
  - M1, M2 and M3 from real timestamps, where the records allow
  - agreement between the recommended and actual destination, and the override rate with reasons
  - (removed 2026-12-13: false camera alerts per camera-hour and recall are not measured)
  - operator minutes per shift spent on alerts
  - registry freshness: share of fields verified within the refresh cycle
- **Phase 2, live advisory (only after a "go").** Dispatchers see the panel. Compare with the shadow period and with a comparison stretch without the panel.
- **Go/no-go criteria, stated before the pilot starts (all thresholds ASSUMPTION A18, to be agreed with the sponsor):**
  - **Gap exists:** in shadow mode, at least 10% of serious casualties went first to a hospital below T2 while a T2+ hospital was within the caps. If the gap is smaller, matching adds little on this stretch: no-go for matching there.
  - **Data holds:** at least 90% of tier-determining fields verified, and kept current through the cycle. If not, no-go until the registry is fixed.
  - **Safety:** clinician review of every shadow case where following the recommendation would have meant bypass, and every case with a life-threat override; no case where the rule would have bypassed a patient who met the override criteria.
  - **Workload:** camera false alarms within what the 108 operator agrees one seat can absorb per shift. If not, drop the camera component and keep matching.
  - **Acceptance:** dispatcher override rate and reasons reviewed; a high rate with consistent reasons means the rule is wrong, not the dispatchers.
- **What the pilot does not measure:** mortality. A mortality evaluation would need a larger, longer design (for example a stepped roll-out across stretches) and an ethics review. We do not claim one.

### 8.4 Cost lines

| Line | Value | Label |
|---|---|---|
| Software licences | None: FastAPI, Postgres, OSRM and OSM data are open source / open data (OSM needs ODbL attribution) | Sourced (licence terms) |
| Hosting: one VM or state data-centre slot per state for the app, database and OSRM extract | To be quoted | Sizing ASSUMPTION |
| Hospital capability audit (Phase 0) and refresh | Staff-days per hospital × hospitals in catchment; about 0.5–1 staff-day per hospital per round is a placeholder | ASSUMPTION; sponsor to replace |
| Integration with the 108 operator's dispatch software | To be quoted, per state and vendor | To be quoted |
| Operator time | Reuse existing 108/ATMS control-room staff; an added 24x7 seat if the pilot workload needs it | To be quoted; workload to be MEASURED in a pilot |
| Cameras | Existing ATMS, state CCTV and toll-plaza cameras: no new hardware. New cameras outside coverage: hardware, power, connectivity and maintenance | Reuse: no hardware cost. New: to be quoted |
| Training of dispatchers and crews on P1/P2/P3/UNKNOWN and the re-triage step | Staff-hours, ideally inside existing training (Sanjeevani runs trauma life-support training in seven corridor districts [E30]) | ASSUMPTION |
| Context, not a CrashCare cost | Upgrading one CHC to a trauma stabilisation centre: equipment worth Rs 11–12 lakh [E30]. Treatment at designated hospitals: up to Rs 1.5 lakh per victim under PM-RAHAT [E12] | Sourced |

### 8.5 What scales and what does not
- **Scales at low marginal cost:** the software, OSRM per state, the tier rule (fields are national concepts, loosely aligned with MoHFW levels [E25]), and the PM-RAHAT designated flag (AB PM-JAY empanelment is national [E12]).
- **Does not scale by itself:**
  - the hospital capability registry: manual verification, and 24x7 staffing changes; no national registry of on-duty specialists that we found
  - integration with each state's 108 operator and vendor
  - camera coverage outside ATMS
  - 24x7 operator attention, if camera alerts are used
  - local protocols, which differ by state (TAEI levels [E27], TERI [E29], Sanjeevani stabilisation centres [E30])
- **Mitigation:** build the registry on data states already hold (Aarogyasri/PM-JAY network lists, state trauma-network lists [E29, E31]) and make verification part of the sponsor's routine, not a one-off.

---

## 9. Idea document map (8 required points)

Status after Ojas's Day 1 decisions. The idea document is due end of Day 3 (13 Dec).

| # | Required point | Where in this file | Status | Still needed |
|---|---|---|---|---|
| 1 | Theme | Top "Theme" line; section 1 Haddon cell | **Covered** | None |
| 2 | Problem | Top "Problem in 50 words"; section 1 | **Covered** | None |
| 3 | Road users and place affected | Section 1 (NH deaths by road user [E24]; NH-65 counts [E32]) | **Partial** | Exact 120–150 km segment (Day 2). Crash counts are from one news article; look for an official source. |
| 4 | Solution | Section 3, "Solution in five steps", in-scope list, kill-test table | **Partial** | **GAP:** a one-page diagram; needs `docs/architecture.md` (tech lead, Day 2). |
| 5 | Novelty | Section 1 "What is new" (Ojas-approved wording); E27–E30 | **Partial** | The DERIVED stretch fact (2.6) to show the gap is real; the demo moment (nearest T3 vs recommended T2+, two timelines). Verify the Tamil Nadu destination rule (E28) before Day 3; if confirmed, cite it in the novelty text. |
| 6 | Expected impact | Sections 2.2, 2.4, 2.5, 2.6 | **Partial** | Mechanism, M1–M3, decomposition and break-even are written. **GAP:** the DERIVED stretch fact (Days 2–4) and SIMULATED results (Day 5 onward). No preliminary minute figures in the idea document. |
| 7 | Evidence | Section 4 (E1–E34), section 5 | **Covered** | Open the PIB release (E12) and MoHFW brief (E25) directly if possible; keep E15 out unless re-opened. |
| 8 | Feasibility (who deploys it, cost) | Section 8 | **Partial** | Deployer, fit, pilot, go/no-go and cost lines are written. **GAP:** no quoted prices (lines say "to be quoted"); no agency contacted; thresholds are ASSUMPTION. Clinician review of 8.3 safety criteria. |

---

## 10. Decisions for Ojas

### Decided 2026-12-11 (see `docs/decisions.md`)
1. **Novelty wording:** stays "nearest designated", citing the PIB release as primary; "designated" is a payment status, not capability. Applied in section 1 and E12. Decided 2026-12-11, see decisions.md.
2. **Night:** a reporting slice, not the problem boundary. Applied in sections 1, 2.2, 2.4 and A1. Decided 2026-12-11, see decisions.md.
3. **Clinician tiers confirmed;** T1 preference out of v1, `neurosurgery_24x7` kept as a field, head-injury sweep dropped. Applied in 2.3 (note), 2.4 and Q11. Decided 2026-12-11, see decisions.md.
4. **Integration:** option 3, a separate lightweight service in `theme3/`; detection offline, outputs as JSON. Applied in section 3. Decided 2026-12-11, see decisions.md.
5. **Cut list:** bystander app, SMS gateway and offline crew app to future work; two detection rules; free/busy ambulances; simulator on Day 5. Applied in section 3. Decided 2026-12-11, see decisions.md.
6. **Stretch is picked on Day 2.** Applied in section 1. Decided 2026-12-11, see decisions.md.
7. **README** replaced by a CrashCare README, with ClearPath content moved to `docs/prior-work.md`. Decided 2026-12-11, see decisions.md.
8. **Counter-metric M3** (crash to first hospital) next to M2 everywhere. Applied in 2.2 and 2.4. Decided 2026-12-11, see decisions.md.
9. **Stretch:** NH-65 in Telangana, Hyderabad ORR towards Kodad; NH-44 rejected. Applied in section 1, E32–E34 and A10.
10. **Positioning:** complements Project Sanjeevani; reference model, not a partner. Applied in section 8.1.
11. **Pilot sponsor:** state health department, with NHAI and 112 as data partners. Applied in section 8.1.

### Decided 2026-12-15 (Ojas)
12. **Unstop rules:** the Unstop page has no explicit prior-work or AI-use rule. It requires original work with every dataset, model, library and source credited, honest results including where the system fails (night, rain, rural), and everything shown in the video running from the repository. We disclose ClearPath reuse (README), credit all third-party data and software, and state that the code was written with AI coding agents (Claude Code) directed and run by Ojas.

### Still open
None.
