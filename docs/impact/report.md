# CrashCare simulator report

**SIMULATED, assumed tiers (9 hospitals).** Nothing here is an observed outcome.

- Overlay file: `data/hospital_tier_overlay.csv`, SHA-256 (line endings normalised) starting `16e969232297`.
- Tiers were chosen by the project team (assumed, for the demo), 9 hospitals, not a finding. They are not a rating of any hospital.
- Travel times: precomputed OSRM free-flow car minutes (`theme3/data/eta_matrix.json`); the run stops if any pair falls back to a straight-line estimate.
- Detection is not evaluated: coverage and recall are swept ASSUMPTIONS, not measurements.
- 20 seeds x 1000 crashes per seed (sweeps: 5 seeds); common random numbers: each crash reuses one set of random draws in every arm, regime, scenario and sweep point. Metrics are over serious casualties only (a simulation ground truth that is never a field of the live incident).

**No single headline gain is given.** The matching gain depends on p (the share of serious casualties whose nearest emergency department is not capable), which is unpublished for NH-65, and on the stabilise-and-refer delay D, which has no Indian measurement.

## 1. Parameters

| name | value | meaning | label |
|---|---|---|---|
| crashes | 1000 | N crashes per seed | problem.md 2.4 |
| seeds | 20 | seeds | problem.md 2.4 |
| serious_share | 0.4 | share of crashes with a serious casualty s; changes no reported metric, because metrics are over serious casualties only | ASSUMPTION A5; sweep {0.4, 0.66} planned, not run |
| report_median_day | 5.0 | median phone reporting delay, day (min) | ASSUMPTION A1; not measured in India |
| report_median_night | 10.0 | median phone reporting delay, night 18:00-06:00 (min) | ASSUMPTION A1; swept {5, 10, 20, 30} in 6.2 |
| report_sigma | 0.6 | log-normal spread of the reporting delay | ASSUMPTION |
| handling_min | (2.0, 5.0) | call handling to dispatch, uniform (min) | ASSUMPTION A4; same in every arm |
| confirm_min | (1.0, 2.0) | operator confirmation of a camera alert, uniform (min) | ASSUMPTION A3 |
| pipeline_latency_min | 0.5 | camera pipeline latency (min) | ASSUMPTION; detection is not evaluated and latency was not measured |
| coverage | 0.5 | camera coverage of the stretch c | ASSUMPTION A2; swept {0.25, 0.5, 1.0} in 6.2 |
| recall | 0.7 | detection recall r | ASSUMPTION; detection is not evaluated, recall not measured |
| baseline_atms_alerts | False | baseline already has ATMS-style camera alerts (NHAI-rule regime only) | ASSUMPTION; unknown for NH-65 |
| atms_delay_min | 2.0 | reporting delay when ATMS-style alerts exist (min) | ASSUMPTION |
| mobilisation_min | (5.0, 12.0) | ambulance mobilisation delay in the E3-calibrated regime, uniform (min) | ASSUMPTION, tuned so that crash-to-scene lands near 25-35 min [E3] |
| nhai_share | 0.5 | share of crashes where the NHAI 10-minute response rule is met | ASSUMPTION A17; compliance is not reported anywhere we found |
| busy | 0.15 | probability an ambulance is busy | ASSUMPTION A6; sweep {0, 0.15, 0.3} planned, not run |
| no_ambulance_eta_min | 45.0 | ETA used if every ambulance is busy (min) | ASSUMPTION |
| scene_min | 12.0 | scene time (min) | ASSUMPTION A9 (clinician Q7); sweep 5-20 planned, not run |
| entrapment_share | 0.1 | share of crashes with entrapment | ASSUMPTION (no A-number yet) |
| entrapment_extra_min | 15.0 | extra scene time with entrapment (min) | ASSUMPTION A9 |
| refer_delay_min | 90.0 | stabilise-and-refer delay D at a non-capable hospital (min); includes stabilisation time, which has clinical value in itself. M2 is arrival at a capable hospital, not the start of definitive care | ASSUMPTION A11; no Indian measurement; swept {30, 60, 120, 240} in 6.1 |
| redispatch_min | 0.0 | re-dispatch time before an inter-hospital transfer (min) | ASSUMPTION; 0 is generous to the baseline |
| stabilise_share | 0.05 | share where the operator ticks stabilise-first (applies to serious casualties; reduces the matching gain) | ASSUMPTION; unanchored and not swept |
| undertriage | 0.1 | share of serious casualties the crew calls GREEN; every other serious casualty is called RED (never YELLOW, so the RED cap applies to all) and crew recognition is otherwise perfect, which is optimistic; drawn per incident | ASSUMPTION A14; swept {0, 0.1, 0.3} in 6.4 |
| use_crew_priority | True | destination uses the crew priority (else the alert level only) | design choice; false is used only in the A19 table |
| phone_level | P2 | alert level given to phone-reported crashes | ASSUMPTION A19; swept {P1, P2, P3} in 6.3 |
| caps | {'red': {'abs': 60, 'extra': 30}, 'yellow': {'abs': 60, 'extra': 20}} | bypass caps (abs min, extra min) RED / YELLOW | ASSUMPTION A15 (clinician Q3); sweep planned, not run |
| margin | {'red': 10, 'yellow': 15} | designation margin (min) RED / YELLOW | ASSUMPTION A16 (clinician Q8); sweep {0, 10, 20} planned, not run |

## 2. Calibration check

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Baseline arm, median minutes from crash to the ambulance reaching the scene. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | median crash-to-scene (min) |
|---|---|
| E3-calibrated | 27.9 |
| NHAI-rule | 18.7 |

The E3-calibrated regime's mobilisation delay is tuned so that crash-to-scene lands near 25-35 min [E3]; this check therefore passes by construction (in range) and is not a validation. Regime NHAI-rule is not expected to reach 10 min overall, because the 10-minute rule covers only ambulance response after dispatch and only the compliant share (A17); no compliance data exists.

## 3. M1, M2 and M3 per arm and regime

**How to read these tables.** The M2 gain of the matching arms is roughly (share of patients moved for capability) x D, and D has no Indian measurement; the share moved is set by the 9 assumed tiers. Section 6.1 shows the gain growing with D and section 4 shows it as a function of p. Do not quote a row of this section on its own.

Overlay scenarios:
- **shipped**: the 9 assumed tiers in data/hospital_tier_overlay.csv
- **all nearest-ED capable**: every hospital counted as T2 (nearest ED is always capable)
- **sparse capable hospitals**: only the two hospitals at the ends of the stretch (H210, H428) are T2; the rest T3 (pessimistic about the hospital landscape, not about the system)

The system looks best where the real hospital landscape is worst; we do not know which applies.

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| E3-calibrated | all hours | baseline | 7932 | 10.6 / 21.0 | 90.2 / 177.6 | 54.8 / 74.3 |
| E3-calibrated | all hours | detection_only | 7932 | 7.6 / 18.1 | 87.3 / 174.8 | 52.2 / 71.4 |
| E3-calibrated | all hours | matching_only | 7932 | 10.6 / 21.0 | 59.5 / 89.0 | 58.0 / 78.6 |
| E3-calibrated | all hours | full | 7932 | 7.6 / 18.1 | 57.0 / 85.9 | 55.5 / 75.6 |
| E3-calibrated | day | baseline | 3998 | 8.6 / 14.4 | 83.1 / 174.0 | 52.1 / 69.6 |
| E3-calibrated | day | detection_only | 3998 | 6.9 / 12.9 | 80.3 / 172.4 | 50.4 / 67.6 |
| E3-calibrated | day | matching_only | 3998 | 8.6 / 14.4 | 56.5 / 84.4 | 55.0 / 74.2 |
| E3-calibrated | day | full | 3998 | 6.9 / 12.9 | 54.8 / 83.5 | 53.4 / 72.5 |
| E3-calibrated | night | baseline | 3934 | 13.7 / 25.4 | 101.1 / 180.9 | 57.7 / 77.9 |
| E3-calibrated | night | detection_only | 3934 | 9.8 / 21.8 | 95.2 / 177.0 | 54.3 / 73.9 |
| E3-calibrated | night | matching_only | 3934 | 13.7 / 25.4 | 62.3 / 92.5 | 60.7 / 81.5 |
| E3-calibrated | night | full | 3934 | 9.8 / 21.8 | 58.5 / 88.9 | 57.4 / 78.6 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| NHAI-rule | all hours | baseline | 7932 | 10.6 / 21.0 | 81.1 / 167.5 | 45.5 / 63.5 |
| NHAI-rule | all hours | detection_only | 7932 | 7.6 / 18.1 | 77.7 / 164.8 | 42.8 / 60.6 |
| NHAI-rule | all hours | matching_only | 7932 | 10.6 / 21.0 | 50.3 / 77.9 | 48.9 / 67.6 |
| NHAI-rule | all hours | full | 7932 | 7.6 / 18.1 | 47.8 / 74.7 | 46.4 / 65.1 |
| NHAI-rule | day | baseline | 3998 | 8.6 / 14.4 | 72.4 / 164.2 | 42.8 / 58.6 |
| NHAI-rule | day | detection_only | 3998 | 6.9 / 12.9 | 70.9 / 162.8 | 41.4 / 57.2 |
| NHAI-rule | day | matching_only | 3998 | 8.6 / 14.4 | 47.2 / 73.5 | 45.9 / 63.1 |
| NHAI-rule | day | full | 3998 | 6.9 / 12.9 | 45.9 / 71.7 | 44.2 / 61.7 |
| NHAI-rule | night | baseline | 3934 | 13.7 / 25.4 | 93.4 / 170.5 | 48.3 / 67.0 |
| NHAI-rule | night | detection_only | 3934 | 9.8 / 21.8 | 89.7 / 166.9 | 44.7 / 63.4 |
| NHAI-rule | night | matching_only | 3934 | 13.7 / 25.4 | 53.2 / 82.0 | 51.8 / 70.9 |
| NHAI-rule | night | full | 3934 | 9.8 / 21.8 | 49.3 / 77.3 | 48.1 / 67.9 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: all nearest-ED capable. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| E3-calibrated | all hours | baseline | 7932 | 10.6 / 21.0 | 54.8 / 74.3 | 54.8 / 74.3 |
| E3-calibrated | all hours | detection_only | 7932 | 7.6 / 18.1 | 52.2 / 71.4 | 52.2 / 71.4 |
| E3-calibrated | all hours | matching_only | 7932 | 10.6 / 21.0 | 55.3 / 75.2 | 55.3 / 75.2 |
| E3-calibrated | all hours | full | 7932 | 7.6 / 18.1 | 52.6 / 72.4 | 52.6 / 72.4 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: all nearest-ED capable. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| NHAI-rule | all hours | baseline | 7932 | 10.6 / 21.0 | 45.5 / 63.5 | 45.5 / 63.5 |
| NHAI-rule | all hours | detection_only | 7932 | 7.6 / 18.1 | 42.8 / 60.6 | 42.8 / 60.6 |
| NHAI-rule | all hours | matching_only | 7932 | 10.6 / 21.0 | 45.9 / 64.7 | 45.9 / 64.7 |
| NHAI-rule | all hours | full | 7932 | 7.6 / 18.1 | 43.2 / 61.4 | 43.2 / 61.4 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: sparse capable hospitals. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| E3-calibrated | all hours | baseline | 7932 | 10.6 / 21.0 | 174.5 / 202.2 | 54.8 / 74.3 |
| E3-calibrated | all hours | detection_only | 7932 | 7.6 / 18.1 | 172.0 / 199.8 | 52.2 / 71.4 |
| E3-calibrated | all hours | matching_only | 7932 | 10.6 / 21.0 | 72.2 / 186.1 | 60.2 / 83.5 |
| E3-calibrated | all hours | full | 7932 | 7.6 / 18.1 | 69.1 / 183.5 | 57.9 / 81.0 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: sparse capable hospitals. Minutes from crash, serious casualties only, median / p90. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| regime | slice | arm | n | M1 dispatch | M2 capable hospital | M3 first hospital |
|---|---|---|---|---|---|---|
| NHAI-rule | all hours | baseline | 7932 | 10.6 / 21.0 | 165.2 / 192.6 | 45.5 / 63.5 |
| NHAI-rule | all hours | detection_only | 7932 | 7.6 / 18.1 | 162.7 / 190.0 | 42.8 / 60.6 |
| NHAI-rule | all hours | matching_only | 7932 | 10.6 / 21.0 | 62.3 / 176.7 | 51.1 / 73.1 |
| NHAI-rule | all hours | full | 7932 | 7.6 / 18.1 | 59.4 / 174.1 | 48.6 / 70.7 |

The NHAI-rule regime drops the E3 mobilisation delay and clamps ambulance response to 10 min for the compliant share; with bases about 25 km apart the clamp changes little, so this regime is mostly "no mobilisation delay".

Under the NHAI-rule regime on a stretch that already has ATMS-style alerts (`baseline_atms_alerts`), the detection-only arm adds about nothing; here that flag is off because it is unknown for NH-65.

## 3A. Four-arm split: what each feature adds to the baseline

Paired per crash (each crash is run through every arm with the same random draws), mean over serious casualties, minutes saved relative to the baseline arm; negative means later than the baseline. M1 is saved by detection; M2 is saved by matching; M3 is the cost of matching. The interaction is full minus the two single-feature savings; the two features act on different quantities, so it should be near zero.

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Regime: E3-calibrated. Mean minutes saved versus baseline. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| arm | M1 saved | M2 saved | M3 saved (negative = cost) |
|---|---|---|---|
| detection_only | 2.52 | 2.52 | 2.52 |
| matching_only | 0.00 | 42.34 | -3.02 |
| full | 2.52 | 44.86 | -0.49 |
| interaction (full - detection - matching) | 0.00 | 0.00 | 0.00 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Regime: NHAI-rule. Mean minutes saved versus baseline. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| arm | M1 saved | M2 saved | M3 saved (negative = cost) |
|---|---|---|---|
| detection_only | 2.52 | 2.52 | 2.52 |
| matching_only | 0.00 | 42.34 | -3.02 |
| full | 2.52 | 44.86 | -0.49 |
| interaction (full - detection - matching) | 0.00 | 0.00 | 0.00 |

Detection (an assumed coverage and recall) acts on M1 only; matching acts on M2 and M3 only. In this model M2 saved includes the M1 saving, so detection's M2 line equals its M1 line.

## 4. Matching gain as a function of p

For patients the rule actually moves (a capable hospital within the caps that is not the nearest emergency department), the simulation gives the mean M2 gain and mean M3 cost per patient. Expected effect at a chosen p = p x that per-patient mean (DERIVED). The row `simulated p` is what this scenario's assumed tiers produce; it is not a finding about NH-65.

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Per-patient means among patients moved to a different hospital than the nearest ED. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| row | value | mean M2 gain, min | mean M3 cost, min |
|---|---|---|---|
| simulated p (nearest ED not capable) | 0.50 |  |  |
| share of moved patients whose nearest ED is not capable | 0.93 |  |  |
| simulated share moved by the rule | 0.46 | 91.9 | 6.6 |
| p = 0.05 |  | 4.6 | 0.3 |
| p = 0.10 |  | 9.2 | 0.7 |
| p = 0.20 |  | 18.4 | 1.3 |
| p = 0.30 |  | 27.6 | 2.0 |
| p = 0.50 |  | 46.0 | 3.3 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: all nearest-ED capable. Per-patient means among patients moved to a different hospital than the nearest ED. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| row | value | mean M2 gain, min | mean M3 cost, min |
|---|---|---|---|
| simulated p (nearest ED not capable) | 0.00 |  |  |
| share of moved patients whose nearest ED is not capable | 0.00 |  |  |
| simulated share moved by the rule | 0.10 | -4.4 | 4.4 |
| p = 0.05 |  | -0.2 | 0.2 |
| p = 0.10 |  | -0.4 | 0.4 |
| p = 0.20 |  | -0.9 | 0.9 |
| p = 0.30 |  | -1.3 | 1.3 |
| p = 0.50 |  | -2.2 | 2.2 |

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: sparse capable hospitals. Per-patient means among patients moved to a different hospital than the nearest ED. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| row | value | mean M2 gain, min | mean M3 cost, min |
|---|---|---|---|
| simulated p (nearest ED not capable) | 0.70 |  |  |
| share of moved patients whose nearest ED is not capable | 1.00 |  |  |
| simulated share moved by the rule | 0.42 | 111.2 | 11.9 |
| p = 0.05 |  | 5.6 | 0.6 |
| p = 0.10 |  | 11.1 | 1.2 |
| p = 0.20 |  | 22.2 | 2.4 |
| p = 0.30 |  | 33.4 | 3.6 |
| p = 0.50 |  | 55.6 | 6.0 |

Columns: the `share moved` row is per moved patient; the `p = x` rows are per serious casualty at that p. In the `all nearest-ED capable` scenario no patient is rerouted for capability; the moves that remain come from the designated-hospital tie-break, which costs time and gains nothing. p on NH-65 is unpublished. If p is x and D is 90 min, the approximate simulated mean M2 gain is the p = x row (approximate: the tie-break moves stay fixed as p changes).

## 5. Break-even D

D is the stabilise-and-refer delay. For a patient the rule moves, the M2 gain is D + transfer leg - extra drive; the M3 cost is the extra drive. Break-even D is where the mean M2 gain per moved patient equals the mean M3 cost per moved patient; the D term applies only to moved patients whose nearest ED is not capable (the others are moved by the designated-hospital tie-break), so it is divided by that share. p cancels, because both scale with it. A negative value means the gain exceeds the cost even at D = 0 (the baseline drives to the nearest hospital and then back across the road to the capable one). Equal weighting of M2 gain and M3 cost is a convention for this table; the two minutes are not clinically equivalent.

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: each row.*

| overlay scenario | break-even D (min) | share of moved patients with M2 worse than baseline, D = 0 | same, D = 30 |
|---|---|---|---|
| shipped | none: gain exceeds cost for every D >= 0 (value -1.7) | 0.08 | 0.08 |
| all nearest-ED capable | n/a (no patient is moved for capability) | 1.00 | 1.00 |
| sparse capable hospitals | none: gain exceeds cost for every D >= 0 (value -9.3) | 0.00 | 0.00 |

## 6. Sweeps

### 6.1 Matching: D x overlay scenario (E3-calibrated regime)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: each row. Mean over all serious casualties.*

| overlay scenario | D (min) | mean M2 gain | mean M3 cost | share moved |
|---|---|---|---|---|
| shipped | 30 | 16.3 | 3.0 | 0.46 |
| shipped | 60 | 28.9 | 3.0 | 0.46 |
| shipped | 120 | 54.1 | 3.0 | 0.46 |
| shipped | 240 | 104.5 | 3.0 | 0.46 |
| all nearest-ED capable | 30 | -0.5 | 0.5 | 0.10 |
| all nearest-ED capable | 60 | -0.5 | 0.5 | 0.10 |
| all nearest-ED capable | 120 | -0.5 | 0.5 | 0.10 |
| all nearest-ED capable | 240 | -0.5 | 0.5 | 0.10 |
| sparse capable hospitals | 30 | 21.2 | 4.9 | 0.41 |
| sparse capable hospitals | 60 | 33.6 | 4.9 | 0.41 |
| sparse capable hospitals | 120 | 58.4 | 4.9 | 0.41 |
| sparse capable hospitals | 240 | 108.1 | 4.9 | 0.41 |

### 6.2 Detection: night reporting median x coverage (shipped; detection recall is an ASSUMPTION)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Median M1 saving in minutes (baseline minus detection-only), all hours. Not measured; recall is assumed. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| night median report delay (min) | coverage 0.25 | coverage 0.5 | coverage 1.0 |
|---|---|---|---|
| 5 | 0.8 | 1.7 | 2.7 |
| 10 | 1.2 | 3.0 | 4.6 |
| 20 | 2.8 | 5.5 | 7.5 |
| 30 | 4.1 | 7.1 | 9.2 |

### 6.3 Alert level for phone-reported crashes (A19), destination from the alert level only

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. No crew re-triage step; P3 sends the patient to the nearest ED. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| phone alert level | mean M2 gain | mean M3 cost | share moved |
|---|---|---|---|
| P1 | 45.7 | 3.3 | 0.51 |
| P2 | 44.5 | 3.3 | 0.51 |
| P3 | 15.0 | 1.1 | 0.17 |

### 6.4 Crew under-triage (A14)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| share wrongly called GREEN | mean M2 gain | mean M3 cost | share moved |
|---|---|---|---|
| 0.0 | 46.3 | 3.3 | 0.51 |
| 0.1 | 41.5 | 3.0 | 0.46 |
| 0.3 | 32.1 | 2.4 | 0.35 |

### 6.5 Bypass caps (A15): extra minutes allowed beyond the nearest emergency department

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. The same extra-minutes cap is applied to RED and YELLOW; the 60-minute absolute cap is unchanged. Range is an ASSUMPTION. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| extra-minutes cap | mean M2 gain | mean M3 cost | share moved |
|---|---|---|---|
| 15 | 38.2 | 2.4 | 0.42 |
| 30 | 41.5 | 3.0 | 0.46 |
| 45 | 41.5 | 3.0 | 0.46 |
| 60 | 41.5 | 3.0 | 0.46 |

### 6.6 Designation margin (A16)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped and all nearest-ED capable. Same margin for RED and YELLOW; GREEN has none. Range is an ASSUMPTION. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| margin (min) | shipped: mean M2 gain | shipped: mean M3 cost | all-capable: mean M2 gain | all-capable: mean M3 cost | all-capable: share moved |
|---|---|---|---|---|---|
| 0 | 41.7 | 2.8 | 0.0 | 0.0 | 0.00 |
| 10 | 41.5 | 3.0 | -0.5 | 0.5 | 0.10 |
| 20 | 41.1 | 3.5 | -2.5 | 2.5 | 0.23 |

In the all-capable scenario every move is the designated-hospital tie-break: it costs time and gains nothing, and it vanishes at margin 0.

### 6.7 Stabilise-and-refer delay D x transfer re-dispatch time (the transfer leg T_NC)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Mean M2 gain over all serious casualties. Both ranges are ASSUMPTIONS (redispatch 0 is generous to the baseline).*

| D (min) | re-dispatch 0 min | re-dispatch 15 min | re-dispatch 30 min |
|---|---|---|---|
| 30 | 16.3 | 22.6 | 28.9 |
| 90 | 41.5 | 47.8 | 54.1 |
| 240 | 104.5 | 110.8 | 117.1 |

### 6.8 Ambulance busy probability (A6) and scene time (A9)

*SIMULATED, assumed tiers (9 hospitals). Overlay scenario: shipped. Median minutes. Ranges are ASSUMPTIONS. At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement).*

| parameter | value | baseline M2 median | full M2 median | full M3 median |
|---|---|---|---|---|
| busy | 0.0 | 85.0 | 55.4 | 54.0 |
| busy | 0.15 | 87.2 | 57.0 | 55.5 |
| busy | 0.3 | 96.8 | 59.3 | 57.8 |
| scene time | 5.0 | 80.2 | 50.0 | 48.5 |
| scene time | 12.0 | 87.2 | 57.0 | 55.5 |
| scene time | 20.0 | 95.2 | 65.0 | 63.5 |

### 6.9 Detection break-even (formula only; no simulation)

The M1 saving from detection is approximately c x r x (R - L - F), where c is camera coverage, r recall, R the baseline reporting delay, L the pipeline latency and F the operator confirmation time. Detection helps only when R > L + F. With the assumed L = 0.5 min and F = 1.5 min (the middle of the assumed 1-2 min), R must exceed about 2.0 min before any camera alert is earlier than the phone call. c, r, L, F and R are all ASSUMPTIONS because detection is not evaluated; on a stretch that already has ATMS-style alerts R is already short and the saving is close to zero. This is an algebraic statement, not a simulated result.

## 7. Limitations: what this does not show

- Outcomes. Minutes are not deaths. We do not claim any mortality or survival effect.
- Any claim about a named hospital.
- Detection performance: detection is not evaluated, so every detection result rests on assumed coverage and recall.
- Over-triage: only serious casualties are simulated, so the cost of bypassing for a patient who did not need it is not simulated.
- The benefit of a pre-alert (D is the same with and without it), crew capability (basic or advanced life support), en-route deterioration, and live hospital status such as diversion or a busy theatre (tiers are static assumptions).
- The PM-RAHAT cashless benefit of a designated hospital; only the time cost of the tie-break appears.
- Seed-to-seed spread: no confidence interval is reported.
- Traffic, night speeds, westbound crashes, or an ambulance slower than free-flow.
- Not added (Ojas, 2026-12-13): S1 and S2 per arm, and ambulance cycle time per arm.
