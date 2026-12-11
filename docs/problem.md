# CrashCare: Problem, Metric, Scope

Owner: road-safety-domain-lead (medical items need trauma-ems-clinician sign-off; see section 7). Last updated 2026-12-11.

Labels used in this file:
- **SIMULATED**: a number produced by our simulator. It is not an observed outcome.
- **ASSUMPTION**: a parameter or claim we chose and have not verified. It must be swept or flagged.
- **DERIVED**: our own arithmetic on cited figures.
- **MEASURED**: measured by us on test clips or on our own pipeline.

---

## 1. Problem statement (the 60-second version)

> On **non-urban stretches of national highways**, a person who survives the initial impact with serious injuries **at night (18:00–06:00)** loses time twice before reaching care that can treat their injuries. Per crash, national highways are where crashes are deadliest in India: about **42 deaths per 100 crashes in 2023, against 36 nationally** (DERIVED from MoRTH figures, [E1]). **First, the crash may go unreported for many minutes.** Passers-by are few, the victim may not be able to call, and fear of police hassle still stops bystanders from helping [E9]. (The night-time reporting delay is our hypothesis. It has not been measured in India; see A1.) **Second, the ambulance takes them to the nearest hospital, which often cannot treat major trauma and refers them onward.** A survey of national-highway crashes found that patients go to the nearest hospital whether or not it has trauma facilities, that onward referral is common, and that total access time is about 60 minutes or more [E3]. A Mumbai study found that transferred major-trauma patients reached the trauma centre after a median **5.1 h** and had higher odds of death (**OR 1.87**) [E4]. On national highways in 2023, two-wheeler riders (42.5%), pedestrians (17.7%) and car/taxi/van occupants (16.7%) made up most of the deaths [E24]. Among victims still alive when help arrives, the deaths that faster definitive care can most plausibly prevent are from bleeding, airway or breathing failure, and bleeding inside the skull; these need surgery, blood, airway control or neurosurgery, not first aid alone (clinician-approved 2026-12-11, Q5). **CrashCare targets two intervals: minutes from crash to ambulance dispatch, and minutes from crash to arrival at a hospital that can actually treat the injury.**

**Haddon cell:** post-crash phase × environment. This covers the physical environment (roadside cameras, road network) and the social environment (108/112/1033 dispatch, hospital system, PM-RAHAT cashless scheme). We do not work on the pre-crash or crash phases.

**What is new compared with what exists.** NHAI's ATMS standards already include cameras that detect accidents and alert patrol vehicles and ambulances [E10]. NHAI now requires highway ambulances to reach a crash within 10 minutes (within 10 km) and to take victims to the **nearest** hospital within one hour [E11]. Our contribution is what happens **after** detection:
- send the patient to the nearest **capable** hospital (preferring PM-RAHAT-designated ones), not just the nearest one
- keep one shared, timestamped incident timeline that 108/112/1033 and the receiving hospital can all see
- accept camera feeds from outside ATMS coverage (state CCTV, toll plazas, fleet dashcams)

**Demo geography:** one non-urban national-highway stretch of roughly 100–150 km in Telangana, for example on NH-44 or NH-65. The geospatial engineer picks the exact stretch on Day 4 based on OSM and hospital-data coverage (ASSUMPTION A10).

---

## 2. Primary metric

The metric is a **proxy for deaths**. Neither the system nor the simulator measures lives saved, and we do not publish a lives-saved number (see 2.5).

### 2.1 Timeline events (one incident timeline; every event gets a UTC timestamp)

| Event | Meaning |
|---|---|
| `T0 crash` | Moment of impact. In simulation this is ground truth. In a real deployment it is estimated from the video frame timestamp. |
| `T_report` | First time any channel creates an incident: camera detection event, or a phone call to 108/112/1033 that is logged. |
| `T_confirm` | A human operator confirms the incident is real. Camera alerts always need this step; no ambulance is dispatched on an unconfirmed detection. |
| `T_dispatch` | A specific ambulance is assigned **and its crew is notified**. This is the 108 "vehicle assigned" step (ASSUMPTION A7 on the 108 workflow; tech lead to confirm). |
| `T_scene` | Ambulance arrives at the scene. |
| `T_depart` | Ambulance leaves the scene with the patient. |
| `T_hosp1` | Arrival at the first hospital. We record `hospital_id` and whether it is `capable`. |
| `T_capable` | Arrival at a capable hospital. Equals `T_hosp1` if the first hospital is capable. Otherwise it is the arrival time after the inter-facility transfer. |

### 2.2 Metric definitions

- **M1: crash-to-dispatch (minutes) = `T_dispatch − T0`.** This shows whether detection and alerting removed the reporting gap.
- **M2: crash-to-capable-hospital (minutes) = `T_capable − T0`.** This is the headline metric. It is computed for **serious** casualties only; non-serious casualties are reported separately.

Secondary indicators, reported alongside M1 and M2 and never instead of them:
- **S1:** share of serious casualties whose **first** hospital is capable. This tells us whether referrals were avoided.
- **S2:** share of serious casualties with M2 ≤ 60 min. The 60-minute threshold comes from the legal definition of "golden hour" in Motor Vehicles Act s.2(12A) [E13]. We use it as a reporting threshold, not as a medical cutoff (clinician Q4).
- **S3:** false camera alerts per camera per day, and operator minutes spent rejecting them. This is the cost side.

### 2.3 Definition of "capable hospital", severity levels and destination rule (clinician-approved 2026-12-11; Q1, Q2, Q3, Q8)

**Hospital tiers.** These map loosely to the MoHFW trauma care facility levels I/II/III [E25]. A hospital is **capable** for a serious casualty if it is **T2 or T1**. M2 and S1 use this definition.

| Tier | Minimum resources (all 24x7) | Role |
|---|---|---|
| T1 Comprehensive | Everything in T2, plus neurosurgery (in-house, or on call and on site within 30 min, ASSUMPTION) | Preferred for suspected severe head injury |
| T2 Definitive trauma | Emergency department; general surgeon, orthopaedic surgeon and anaesthetist (in-house, or on call within 30 min, ASSUMPTION); operating theatre; CT; on-site blood bank (a blood storage unit is accepted but flagged, ASSUMPTION); ICU with ventilator | Minimum "capable" level |
| T3 Stabilisation | Emergency department with a doctor; airway management, chest drain, IV fluids; X-ray; blood storage | Stabilise and refer; **not** capable for M2 |
| T0 | No 24x7 emergency department (PHC, clinic, nursing home) | Never selected as a destination |

Seed-data fields per hospital: `tier`, `ed_24x7`, `surgeon_24x7`, `ortho_24x7`, `anaesthetist_24x7`, `ot_24x7`, `ct_24x7`, `neurosurgery_24x7`, `blood` (bank / storage / none), `icu_ventilator`, `pmrahat_designated`, and a `source` for each field (or ASSUMPTION/synthetic). The tier is computed from the fields, not entered by hand.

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

An operator or crew override is always allowed; the reason is logged.

**PM-RAHAT designation is a separate flag. It is not part of "capable".**
1. Clinical capability comes first. The system never drops to a lower tier to reach a designated hospital.
2. Among hospitals at the required tier that also meet the caps above, prefer a designated one if its ETA is at most C + 10 min (RED/P1) or C + 15 min (YELLOW/P2/UNKNOWN, and GREEN/P3 among T3+). These margins are ASSUMPTION (clinician-proposed) and still to be agreed with dispatch-OR.
3. Always show designation status on the alert.

In the seed data, every hospital attribute is labelled with its source, or marked ASSUMPTION/synthetic.

### 2.4 Simulation method (SIMULATED; for dispatch-optimisation-or to implement)

**Design.** This is a paired Monte Carlo simulation. Each synthetic crash is run through every arm with the same random draws (common random numbers), so the only differences between arms are the system's mechanisms.

**Arms.** Four arms, so that each feature has to prove its own contribution:
1. **Baseline:** no system.
2. **Detection-only:** camera reporting, but nearest-hospital destination.
3. **Matching-only:** phone reporting, but nearest-capable destination.
4. **Full system.**

**Scenario inputs:**
- **Road network:** OSRM on the Telangana extract; the demo stretch from section 1.
- **Hospitals:** location, capability tier, PM-RAHAT-designated flag, 24x7 flag (sourced where possible, otherwise ASSUMPTION/synthetic).
- **Ambulances:** base locations. These represent 108 bases plus NHAI toll-plaza ambulances. NHAI deployment is reported as roughly every 50–60 km, but sources disagree; see A8.
- **Crashes:** N = 1,000 per run, 20 seeds. Locations are uniform along the stretch, or weighted to known black spots if data exists. Time of day follows a distribution, and night and day are reported separately.
- **Severity:** fraction of crashes with a serious casualty `s` (ASSUMPTION A5, clinician Q11).

**Baseline assumptions.** These are deliberately generous to the baseline, so that any gain we show is conservative.

| Parameter | Baseline arm | System arms | Label |
|---|---|---|---|
| Reporting delay `T_report − T0` | Sampled from a distribution; night median longer than day. Sweep night median over {5, 10, 20, 30} min. | If the crash is in camera coverage and detected: pipeline latency + 0. If missed or out of coverage: same as baseline. | A1 (baseline), MEASURED (pipeline latency) |
| Camera coverage `c` of the stretch | n/a | Sweep {0.25, 0.5, 1.0} | A2 |
| Detection recall `r` (day and night separately) | n/a | From ML evaluation on held-out clips | MEASURED |
| Operator confirmation `T_confirm − T_report` | 0 (the caller is already a human) | 1–2 min | A3 |
| Call handling to dispatch | 2–5 min | Same as baseline (we do not credit the system with faster call handling) | A4 |
| Ambulance choice | Nearest available by OSRM ETA | Same | Generous to baseline |
| Ambulance busy probability | Sweep {0, 0.15, 0.3}; if busy, take the next nearest | Same | A6 |
| Scene time `T_depart − T_scene` | 12 min (sweep 5–20); +15 min (10–30) if entrapment | Same | A9, clinician Q7 |
| Destination, serious casualty | Nearest hospital by ETA (matches [E3] and the NHAI rule [E11]) | Nearest **capable** hospital by ETA, with designated tie-break and clinician bypass rule (Q3) | Q3 |
| If first hospital is not capable | Stabilise-and-refer delay (median 90 min; sweep {30, 60, 120, 240} min), then transfer at OSRM ETA | Same rule applies if the system ever sends to a non-capable hospital | A11, clinician Q6 |
| Travel speeds | OSRM free-flow | Same | A12 |

**Calibration checks.** These are not inputs; they are sanity checks on the baseline:
- Baseline crash-to-scene on core highways should land near 25–35 min [E3].
- Baseline nearest-hospital leg should be near 15–25 min over 12–20 km [E3].
- If the baseline is far outside these ranges, fix the parameters before reporting any comparison.

**Report.** Every output is stamped "SIMULATED":
- median and p90 of M1 and M2 per arm, split into night and day
- S1, S2, S3 per arm
- how much of the full-system M2 saving comes from detection and how much from matching (from the ablation arms)
- sensitivity charts for A1, A2, A6 and A11, showing when the system stops helping: low coverage, low recall, or a short baseline reporting delay

### 2.5 What we will not claim
- **No "lives saved" figure.** Turning minutes into deaths would need an India-specific dose-response relationship that we do not have.
- **The literature is mixed.** A Spanish study links a 10-minute faster medical response with about one-third lower probability of death [E7]. Being treated at a trauma centre is linked with lower mortality in the US [E8]. But two Indian single-centre studies found no significant association between prehospital time (or golden-hour arrival) and mortality [E4, E6]. One of them found that **transfer** was the risk factor [E4].
- **That is why M2 and S1 (reaching the right hospital) carry more weight than raw speed.** In the pitch we may cite [E7] and [E8] only as context, with their country and design stated.

---

## 3. Scope (9 days, one builder)

### In scope
1. **Detection v0 on recorded clips.** Clips are replayed as a live stream from one camera type (fixed CCTV or dashcam, whichever has usable public clips; ML engineer decides). There is one event class, "probable collision / vehicle stopped after collision". Each event carries a timestamp, camera_id, location, confidence and a blurred snapshot. Night clips are evaluated separately.
2. **Event to alert** on the existing ClearPath FastAPI/WebSocket pipeline. A **human confirms or rejects** every camera alert; nothing is dispatched automatically.
3. **Manual incident entry** by the control-room operator. This stands for a 108/112/1033 call, and it is the baseline reporting path.
4. **Seed data for one Telangana NH stretch:** hospitals (capability tier, designated flag, 24x7) and ambulance bases. Every field is sourced or labelled ASSUMPTION/synthetic.
5. **Matching:** nearest available ambulance by ETA; nearest capable hospital by ETA, with designated tie-break. The alert shows both the nearest hospital and the recommended one, so the operator sees the trade-off and makes the decision.
6. **Routing:** OSRM routes and ETAs, ambulance to scene and scene to hospital.
7. **Dashboard:** alert → map → assignment → route, plus the incident timeline (the M1/M2 timestamps from section 2.1).
8. **Handoff stub to 108/112/1033:** structured alert JSON (webhook) plus a short human-readable SMS-style text. The integration is SIMULATED; there is no real 108/ERSS API. We present this as "feeds the existing dispatcher", never as a replacement for it.
9. **Simulator and report** as in section 2.4.
10. **Privacy by default:**
    - store event metadata and a whole-frame-blurred or downscaled snapshot only
    - no raw video persisted
    - no face or plate detection, recognition or tracking
    - snapshots auto-deleted after a short retention window (24 h for the demo; ASSUMPTION A13)

### Stretch (only if Days 1–7 are on schedule)
- Bystander report web form or SMS with a Good Samaritan reassurance notice (MV Act s.134A [E13]). No login and no personal data required.
- Hospital pre-alert with a manual "ready / not ready" toggle.
- The second camera type (dashcam if v0 used CCTV, or the reverse).
- Pre-filling PM-RAHAT / eDAR fields in the alert payload. Display only; nothing is filed.
- Failure-mode demo: camera offline, network drop, stale ETA (with the SRE).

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
| Camera detection + confirm | Environment (physical) | Shortens `T_report − T0` when nobody calls | M1, ablation arm 2 |
| Capable-hospital matching | Environment (social: health system) | Removes the referral leg | M2, S1, ablation arm 3 |
| Routing / ETA | Environment (physical) | Accurate ETAs make the matching decision correct | Enabler only, no claimed effect |
| Dashboard + timeline | Environment (social: multi-agency) | One shared picture; produces the timestamps for M1 and M2 | Enabler only, no claimed effect |
| 108 handoff stub | Environment (social) | Fits the existing dispatch process | Adoption, not minutes |
| Bystander form (stretch) | Human | Lowers the cost and fear of reporting | M1 (not simulated in v0) |

---

## 4. Evidence

| ID | Claim used above | Source | Notes |
|---|---|---|---|
| E1 | 2023 figures: 4,80,583 crashes and 1,72,890 deaths. National highways: 1,50,177 crashes (31.2%), 63,112 deaths (36.5%). State highways: 1,05,622 crashes, 39,439 deaths. Two-wheeler riders 44.8% and pedestrians 20.4% of deaths. | MoRTH, *Road Accidents in India 2023* (2025), https://morth.gov.in/sites/default/files/Road-Accident-in-India-2023-Publications.pdf, as reported by PTI, "1.72 lakh people died in 4.80 lakh road accidents in 2023", The Week, 28 Aug 2025, https://www.theweek.in/wire-updates/business/2025/08/28/del82-biz-road-accidents-report.html | We could not open the MoRTH PDF; figures are from PTI. DERIVED: deaths per 100 crashes are NH 42.0, SH 37.3, all roads 36.0. |
| E2 | 2022: the 18:00–21:00 band had the most crashes (94,009; 20.4%); 00:00–06:00 had the fewest. | MoRTH, *Road Accidents in India 2022* (31 Oct 2023), as reported by Business Standard/PTI, Nov 2023, https://www.business-standard.com/india-news/in-2022-most-accidents-reported-from-6pm-9pm-20-of-total-mishaps-morth-123110200742_1.html | National 2023 time-band figures not found. |
| E3 | NH crash survey (225 respondents): about 90% reached the ambulance service, about 75% of ambulances reached the scene; 25–35 min ambulance arrival on core highways; patients taken to the nearest hospital (about 12–20 km, 15–25 min) whether or not it has trauma facilities; onward referral common; total access time about 60 min or more. | Giribabu D et al., "Road accidents on Indian National highways, ambulance reachability and transportation of injured to trauma facility: Survey-based introspection of golden hour", *J Family Med Prim Care* 13(2):704–712, 2024, doi:10.4103/jfmpc.jfmpc_1832_23, https://pmc.ncbi.nlm.nih.gov/articles/PMC11006034/ | Self-reported survey; abstract-level figures. |
| E4 | Mumbai tertiary centre, 1,181 major-trauma patients, 70% transferred. Median time to tertiary care 5.10 h for transferred patients vs 1.52 h prehospital for direct admissions. Mortality 27% vs 17%; transfer OR 1.869 (95% CI 1.233–2.561). Prehospital time itself was not associated with mortality. | Dharap SB, Kamath S, Kumar V, "Does prehospital time affect survival of major trauma patients where there is no prehospital care?", *J Postgrad Med* 63(3):169–175, 2017, https://pmc.ncbi.nlm.nih.gov/articles/PMC5525481 | Single centre; observational. |
| E5 | AIIMS Level 1 trauma centre, 4,692 patients. After-hours (18:01–07:59) arrivals were 61.9% of patients and had higher in-hospital mortality (16.1% vs 13.0%), with greater physiological derangement on arrival. | Soni KD et al., "Do the care process and survival chances differ in patients arriving to a Level 1 Indian trauma center, during-hours and after-hours?", *J Emerg Trauma Shock* 12(2):128–134, 2019, https://pmc.ncbi.nlm.nih.gov/articles/PMC6557059 | Association only; supports the night focus but does not prove a reporting delay. |
| E6 | Sangli, 315 crash victims: 20.6% reached care within 1 h. Golden-hour arrival was not significantly associated with mortality. Main hurdles: transport availability (33%) and finances (30%). | Gaikwad SA, Shinde VD, Kothavale SP, *Cureus* 17(2):e78772, 2025, doi:10.7759/cureus.78772, https://pmc.ncbi.nlm.nih.gov/articles/PMC11896012/ | Counter-evidence on time alone. |
| E7 | A 10-minute reduction in medical response time is associated with about one-third lower probability of death (Spain, 1,463 crashes). | Sánchez-Mangas R et al., "The probability of death in road traffic accidents. How important is a quick medical response?", *Accid Anal Prev* 42(4), 2010, doi:10.1016/j.aap.2009.12.012, https://swov.nl/en/publicatie/probability-death-road-traffic-accidents-how-important-quick-medical-response | Read at abstract level only; non-Indian context. |
| E8 | Care at a Level I trauma centre vs a non-trauma centre: 1-year mortality RR 0.75 (10.4% vs 13.8%); in-hospital RR 0.80. | MacKenzie EJ et al., "A national evaluation of the effect of trauma-center care on mortality", *NEJM* 354:366–378, 2006, https://pubmed.ncbi.nlm.nih.gov/16436768/ | US, observational. |
| E9 | 74% of respondents unwilling to help crash victims (SaveLIFE/TNS 2013). Fear of police and legal hassle cited as a main reason (reported as 80–88% of the unwilling). A 2019 follow-up reported 62% still hesitant. | GRSP, "Survey in India reveals that 3 out of 4 bystanders would not help an injured road crash victim", https://www.grsproadsafety.org/survey-in-india-reveals-that-3-out-of-4-bystanders-would-not-help-an-injured-road-crash-victim/ ; Deccan Herald (2019), https://www.deccanherald.com/india/karnataka/bengaluru/despite-law-good-samaritans-711050.html | Secondary reports; the original SaveLIFE report was not opened. |
| E10 | NHAI ATMS standards: VIDES cameras about every 10 km, TMCS cameras every 1 km with automated detection of accidents and stalled vehicles, command centres about every 100 km; VIDES alerts route patrol vehicles and ambulances. | Outlook Business (NHAI press release), 18 Oct 2023, https://www.outlookbusiness.com/news/nhai-upgrades-advanced-traffic-management-system-for-enhanced-road-safety-digital-enforcement | Share of NH already covered by ATMS is unknown (A2). |
| E11 | NHAI highway ambulances must reach crashes within 10 min inside 10 km (Rs 10,000 penalty) and take victims to the **nearest** hospital within one hour of ticket acceptance on NHAI Care; 1033 is the 24x7 helpline. | Deccan Chronicle, 13 Aug 2026, https://www.deccanchronicle.com/amp/nation/current-affairs/nhai-sets-10-minute-deadline-for-highway-ambulances-rs-10000-penalty-for-delay-1978877 ; 1033 AI upgrade: News On AIR, 15 Sep 2026, https://newsonair.gov.in/nhai-to-upgrade-1033-national-highway-helpline-with-advanced-technology/ | News reports of an NHAI order. |
| E12 | Cashless scheme in force from 5 May 2025: up to Rs 1.5 lakh per victim for up to 7 days at designated hospitals; stabilisation only elsewhere. **Renamed PM-RAHAT in Feb 2026.** Stabilisation reported as up to 48 h for life-threatening and 24 h for other cases. 112 ERSS operators give the nearest suitable hospital and send an ambulance. Linked to eDAR and NHA TMS 2.0. | PTI via Deccan Chronicle, 6 May 2025, https://www.deccanchronicle.com/nation/govt-rolls-out-nationwide-cashless-treatment-scheme-for-road-accident-victims-1877259 ; Autocar India, 16 Feb 2026, https://www.autocarindia.com/industry/government-launches-pm-rahat-scheme-for-road-accident-victims-439046 ; News On AIR, 15 Feb 2026 ; amendment gazette https://egazette.gov.in/WriteReadData/2026/270414.pdf | We could not open the gazette PDF. Check the 24/48 h and 24-hour eligibility rules against the official guidelines before stating them in the pitch. |
| E13 | "Golden hour" is defined in MV Act s.2(12A) as the one hour after a traumatic injury with the highest likelihood of preventing death through prompt care. Good Samaritan protection is in s.134A. | Motor Vehicles (Amendment) Act, 2019, https://morth.gov.in/sites/default/files/notifications_document/Motor%20Vehicles%20(Amendment)%20Act%202019.pdf ; PRS India bill summary, https://prsindia.org/billtrack/the-motor-vehicles-amendment-bill-2019 | Legal definition, not clinical evidence. |
| E14 | eCall is estimated to cut emergency response time by 50% in rural areas and 40% in urban areas. | European Commission, "Interoperable EU-wide eCall", https://transport.ec.europa.eu/transport-themes/smart-mobility/road/its-directive-and-action-plan/interoperable-eu-wide-ecall_en | **Modelled** pre-deployment estimate, not a measured result. Context only. |
| E15 | Mumbai–Pune Expressway deaths down 58.3% since 2016 under the Zero Fatality Corridor model. | MSRDC/Highway Police/SaveLIFE report, via Outlook India, https://www.outlookindia.com/national/zero-fatality-corridor-crash-deaths-down-by-583-on-mumbai-pune-e-way-since-2016-says-report | Taken from TEAM.md; not re-opened in this session. Shows that stretch-specific work can succeed. |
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
| E25 | MoHFW trauma care facility levels: Level III does initial evaluation and stabilisation (district or sub-district hospital); Level II gives definitive care for severe trauma with emergency physicians, surgeons, orthopaedic surgeons and anaesthetists in-house; Level I is sited at medical college hospitals. Facilities are planned along NH/SH at intervals. | MoHFW, "Programme brief – Trauma component", https://main.mohfw.gov.in/sites/default/files/Prog%20brief%20Trauma%20component%20.pdf ; DGHS, National Programme for Prevention & Management of Trauma and Burn Injuries, https://dghs.mohfw.gov.in/national-burn.php | **Snippet-level only**: the programme brief PDF could not be opened. Check it before quoting exact staffing or bed numbers. Used only to name our tiers. |
| E26 | Trimodal distribution of trauma deaths: immediate (at the scene, non-survivable), early (hours; bleeding, airway, head injury) and late (days to weeks; sepsis, organ failure). | Trunkey DD, "Trauma", *Scientific American*, Aug 1983, https://www.scientificamerican.com/author/donald-d-trunkey/ ; later challenge: "Changing epidemiology of trauma deaths leads to a bimodal distribution", https://pubmed.ncbi.nlm.nih.gov/20944754/ | Concept only; not re-opened. Later studies in mature trauma systems report a different pattern. Cite no percentages from it. |

---

## 5. Assumptions register

| ID | Assumption | How we handle it |
|---|---|---|
| A1 | At night on non-urban NH stretches, the first report comes later than by day (fewer passers-by, incapacitated victims, bystander hesitancy). | Not measured in India. Sweep the median; show the break-even point. |
| A2 | Camera coverage fraction of the stretch; real ATMS coverage is unknown. | Sweep {0.25, 0.5, 1.0}. |
| A3 | Operator confirmation of a camera alert takes 1–2 min. | Measure in the demo if possible. |
| A4 | Call-handling-to-dispatch is 2–5 min in both arms. | Conservative: the system gets no credit here. |
| A5 | Fraction of crashes with a serious casualty `s`. | Clinician Q11: sweep {0.4, 0.66}; 0.66 is an upper anchor from MoRTH [E24]. |
| A6 | Ambulance busy probability. | Sweep. |
| A7 | 108 "dispatch" equals "vehicle assigned and crew notified". | Tech lead to confirm. |
| A8 | Ambulance base spacing. NHAI deployment is reported variously as 20 km or 50–60 km. | Use real 108/NHAI base data if found, else label as synthetic. |
| A9 | Scene time 12 min (5–20), +15 min (10–30) if entrapment. | Clinician Q7; 108 average [E23], not trauma-specific. |
| A10 | The demo stretch is representative of non-urban NH stretches. | State as a limitation. |
| A11 | Stabilise-and-refer delay at a non-capable hospital: median 90 min, range 30–240 min. | Clinician Q6; sweep {30, 60, 120, 240}. [E4] is an upper calibration point. |
| A12 | OSRM free-flow speeds are close enough for night-time NH travel. | Limitation. |
| A13 | 24 h snapshot retention is short enough for the demo. | Red team to review. |

---

## 6. What this does not solve (limitations, for the README)

- **Deaths at the scene from non-survivable injuries.** Nothing post-crash helps these victims. Some early scene deaths (blocked airway, external bleeding) can only be prevented by first aid within minutes, which CrashCare does not provide.
- **Crashes outside camera coverage, and missed detections.** Night and low light are the hardest case for the model. These fall back to today's phone-call path.
- **Ambulance shortage, care quality inside the ambulance, and hospital capacity.** If the capable hospital is full, routing there does not help. Real-time capacity is out of scope.
- **Evidence gap.** Indian evidence on whether faster prehospital time alone lowers mortality is mixed [E4, E6]. Our gains are SIMULATED minutes, not observed outcomes.
- **Integration.** Integration with 108/112/1033 is a stub. Real adoption would need agreement from the state 108 operator, NHAI and the hospitals.

---

## 7. Open questions for trauma-ems-clinician (sign-off needed before Day 5 dispatch logic)

Answered by trauma-ems-clinician on 2026-12-11. The implementable rules are in section 2.3; the reasoning is below.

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
   - **Answer:** Capability first: never drop a tier to reach a designated hospital. Among hospitals at the required tier that also meet the Q3 caps, prefer a designated one if its ETA ≤ C + 10 min (RED/P1) or C + 15 min (YELLOW/P2/UNKNOWN; and GREEN/P3 among T3+). Always show designation status.
   - **Why:** a non-designated hospital may stabilise and then move the patient on, risking a second transfer [E12]. Cost was a main barrier to care in [E6]. Neither reason justifies losing clinical capability.
   - **ASSUMPTION (clinician-proposed):** the margins, pending agreement with dispatch-OR. Sweep {0, 10, 20} to show the effect on M2.

9. **Q9. Hospital pre-alert:** what minimum information should the receiving hospital get on a pre-alert?
   - **Answer:** Send in two stages, adapted from NICE NG39 rec. 1.8.3 [E18].
   - **Stage 1, at dispatch (provisional):**
     - `incident_id`, location, `T0` (estimated) and `T_report`
     - mechanism flags: vehicle types, two-wheeler/pedestrian/cyclist involved, rollover, fire, ejection, entrapment, heavy vehicle
     - number of casualties visible or reported
     - alert-time level (P1/P2/P3/UNKNOWN)
     - ambulance call sign and ETA to the scene
     - blurred snapshot reference
   - **Stage 2, at `T_depart` (crew update), per patient:**
     - age band and sex
     - suspected injuries
     - signs: AVPU or GCS, breathing, external bleeding, pulse and BP if measured
     - treatment given
     - triage colour (RED/YELLOW/GREEN)
     - resources needed: CT, OT, blood, neurosurgery
     - ETA to hospital
     - PM-RAHAT eligibility flag
     - crew callback number
   - **Never send:** names, number plates or faces.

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
