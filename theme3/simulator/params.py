import csv
import hashlib
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OVERLAY = os.path.join(ROOT, "data", "hospital_tier_overlay.csv")
STAMP = "SIMULATED, assumed tiers (9 hospitals)"
EXTREMES = ("H210", "H428")

DEFAULTS = {
    "crashes": 1000,
    "seeds": 20,
    "serious_share": 0.4,
    "report_median_day": 5.0,
    "report_median_night": 10.0,
    "report_sigma": 0.6,
    "handling_min": (2.0, 5.0),
    "confirm_min": (1.0, 2.0),
    "pipeline_latency_min": 0.5,
    "coverage": 0.5,
    "recall": 0.7,
    "baseline_atms_alerts": False,
    "atms_delay_min": 2.0,
    "mobilisation_min": (5.0, 12.0),
    "nhai_share": 0.5,
    "busy": 0.15,
    "no_ambulance_eta_min": 45.0,
    "scene_min": 12.0,
    "entrapment_share": 0.1,
    "entrapment_extra_min": 15.0,
    "refer_delay_min": 90.0,
    "redispatch_min": 0.0,
    "stabilise_share": 0.05,
    "undertriage": 0.1,
    "use_crew_priority": True,
    "phone_level": "P2",
    "caps": {"red": {"abs": 60, "extra": 30}, "yellow": {"abs": 60, "extra": 20}},
    "margin": {"red": 10, "yellow": 15},
}

LABELS = {
    "crashes": ("N crashes per seed", "problem.md 2.4"),
    "seeds": ("seeds", "problem.md 2.4"),
    "serious_share": ("share of crashes with a serious casualty s; changes no reported metric, because metrics are over serious casualties only", "ASSUMPTION A5; sweep {0.4, 0.66} planned, not run"),
    "report_median_day": ("median phone reporting delay, day (min)", "ASSUMPTION A1; not measured in India"),
    "report_median_night": ("median phone reporting delay, night 18:00-06:00 (min)", "ASSUMPTION A1; swept {5, 10, 20, 30} in 6.2"),
    "report_sigma": ("log-normal spread of the reporting delay", "ASSUMPTION"),
    "handling_min": ("call handling to dispatch, uniform (min)", "ASSUMPTION A4; same in every arm"),
    "confirm_min": ("operator confirmation of a camera alert, uniform (min)", "ASSUMPTION A3"),
    "pipeline_latency_min": ("camera pipeline latency (min)", "ASSUMPTION; detection is not evaluated and latency was not measured"),
    "coverage": ("camera coverage of the stretch c", "ASSUMPTION A2; swept {0.25, 0.5, 1.0} in 6.2"),
    "recall": ("detection recall r", "ASSUMPTION; detection is not evaluated, recall not measured"),
    "baseline_atms_alerts": ("baseline already has ATMS-style camera alerts (NHAI-rule regime only)", "ASSUMPTION; unknown for NH-65"),
    "atms_delay_min": ("reporting delay when ATMS-style alerts exist (min)", "ASSUMPTION"),
    "mobilisation_min": ("ambulance mobilisation delay in the E3-calibrated regime, uniform (min)", "ASSUMPTION, tuned so that crash-to-scene lands near 25-35 min [E3]"),
    "nhai_share": ("share of crashes where the NHAI 10-minute response rule is met", "ASSUMPTION A17; compliance is not reported anywhere we found"),
    "busy": ("probability an ambulance is busy", "ASSUMPTION A6; sweep {0, 0.15, 0.3} planned, not run"),
    "no_ambulance_eta_min": ("ETA used if every ambulance is busy (min)", "ASSUMPTION"),
    "scene_min": ("scene time (min)", "ASSUMPTION A9 (clinician Q7); sweep 5-20 planned, not run"),
    "entrapment_share": ("share of crashes with entrapment", "ASSUMPTION (no A-number yet)"),
    "entrapment_extra_min": ("extra scene time with entrapment (min)", "ASSUMPTION A9"),
    "refer_delay_min": ("stabilise-and-refer delay D at a non-capable hospital (min); includes stabilisation time, which has clinical value in itself. M2 is arrival at a capable hospital, not the start of definitive care", "ASSUMPTION A11; no Indian measurement; swept {30, 60, 120, 240} in 6.1"),
    "redispatch_min": ("re-dispatch time before an inter-hospital transfer (min)", "ASSUMPTION; 0 is generous to the baseline"),
    "stabilise_share": ("share where the operator ticks stabilise-first (applies to serious casualties; reduces the matching gain)", "ASSUMPTION; unanchored and not swept"),
    "undertriage": ("share of serious casualties the crew calls GREEN; every other serious casualty is called RED (never YELLOW, so the RED cap applies to all) and crew recognition is otherwise perfect, which is optimistic; drawn per incident", "ASSUMPTION A14; swept {0, 0.1, 0.3} in 6.4"),
    "use_crew_priority": ("destination uses the crew priority (else the alert level only)", "design choice; false is used only in the A19 table"),
    "phone_level": ("alert level given to phone-reported crashes", "ASSUMPTION A19; swept {P1, P2, P3} in 6.3"),
    "caps": ("bypass caps (abs min, extra min) RED / YELLOW", "ASSUMPTION A15 (clinician Q3); sweep planned, not run"),
    "margin": ("designation margin (min) RED / YELLOW", "ASSUMPTION A16 (clinician Q8); sweep {0, 10, 20} planned, not run"),
}


def get(**override):
    p = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    p.update(override)
    return p


def overlay_hash():
    text = open(OVERLAY, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def scenario(name, hospitals):
    out = [dict(h) for h in hospitals]
    for h in out:
        if name == "all nearest-ED capable":
            h["tier"] = "T2"
        elif name == "sparse capable hospitals":
            h["tier"] = "T2" if h["id"] in EXTREMES else "T3"
        h["capable"] = h["tier"] in ("T1", "T2")
    return out


SCENARIOS = {
    "shipped": "the 9 assumed tiers in data/hospital_tier_overlay.csv",
    "all nearest-ED capable": "every hospital counted as T2 (nearest ED is always capable)",
    "sparse capable hospitals": "only the two hospitals at the ends of the stretch (H210, H428) are T2; the rest T3 (pessimistic about the hospital landscape, not about the system)",
}
