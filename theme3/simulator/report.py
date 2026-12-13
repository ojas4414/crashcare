import argparse
import os

from theme3.simulator import params as P
from theme3.simulator import sim

ROOT = P.ROOT
OUT = os.path.join(ROOT, "docs", "impact", "report.md")
PS = (0.05, 0.1, 0.2, 0.3, 0.5)


def f(v, digits=1):
    return "n/a" if v is None else ("%." + str(digits) + "f") % v


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


D_NOTE = "At stabilise-and-refer delay D = 90 min unless stated (ASSUMPTION A11, no Indian measurement)."


def stamp(scenario, extra="", d=True):
    return "*%s. Overlay scenario: %s.%s%s*\n" % (P.STAMP, scenario, (" " + extra) if extra else "", (" " + D_NOTE) if d else "")


def results_table(rows, regime, scenario, slices):
    out = []
    for name, night in slices:
        for arm in sim.ARMS:
            r = rows[arm]
            m1, m2, m3 = (sim.summary(r, k, night) for k in ("m1", "m2", "m3"))
            out.append([regime, name, arm, m1["n"], "%s / %s" % (f(m1["median"]), f(m1["p90"])),
                        "%s / %s" % (f(m2["median"]), f(m2["p90"])), "%s / %s" % (f(m3["median"]), f(m3["p90"]))])
    return stamp(scenario, "Minutes from crash, serious casualties only, median / p90.") + "\n" + table(["regime", "slice", "arm", "n", "M1 dispatch", "M2 capable hospital", "M3 first hospital"], out)


def paired(rows, arm, key):
    base = rows["baseline"]
    diffs = [b[key] - a[key] for b, a in zip(base, rows[arm]) if b[key] is not None and a[key] is not None]
    return sum(diffs) / len(diffs) if diffs else None


def build(seeds, crashes, sweep_seeds):
    w = sim.world()
    base = P.get(seeds=seeds, crashes=crashes)
    quick = P.get(seeds=sweep_seeds, crashes=crashes)
    scen = {name: P.scenario(name, w["hospitals"]) for name in P.SCENARIOS}
    doc = []
    doc.append("# CrashCare simulator report\n")
    doc.append("**%s.** Nothing here is an observed outcome.\n" % P.STAMP)
    doc.append("- Overlay file: `data/hospital_tier_overlay.csv`, SHA-256 (line endings normalised) starting `%s`." % P.overlay_hash())
    doc.append("- Tiers were chosen by the project team (assumed, for the demo), 9 hospitals, not a finding. They are not a rating of any hospital.")
    doc.append("- Travel times: precomputed OSRM free-flow car minutes (`theme3/data/eta_matrix.json`); the run stops if any pair falls back to a straight-line estimate.")
    doc.append("- Detection is not evaluated: coverage and recall are swept ASSUMPTIONS, not measurements.")
    doc.append("- %d seeds x %d crashes per seed (sweeps: %d seeds); common random numbers: each crash reuses one set of random draws in every arm, regime, scenario and sweep point. Metrics are over serious casualties only (a simulation ground truth that is never a field of the live incident).\n" % (seeds, crashes, sweep_seeds))
    doc.append("**No single headline gain is given.** The matching gain depends on p (the share of serious casualties whose nearest emergency department is not capable), which is unpublished for NH-65, and on the stabilise-and-refer delay D, which has no Indian measurement.\n")

    doc.append("## 1. Parameters\n")
    rows = []
    for k, v in base.items():
        label, source = P.LABELS.get(k, (k, ""))
        rows.append([k, v, label, source])
    doc.append(table(["name", "value", "meaning", "label"], rows))

    doc.append("## 2. Calibration check\n")
    shipped = {r: sim.run(w, base, r, scen["shipped"]) for r in sim.REGIMES}
    cal = [[r, sim.summary(shipped[r]["baseline"], "scene")["median"]] for r in sim.REGIMES]
    doc.append(stamp("shipped", "Baseline arm, median minutes from crash to the ambulance reaching the scene."))
    doc.append(table(["regime", "median crash-to-scene (min)"], [[a, f(b)] for a, b in cal]))
    doc.append("The E3-calibrated regime's mobilisation delay is tuned so that crash-to-scene lands near 25-35 min [E3]; this check therefore passes by construction (%s) and is not a validation. Regime NHAI-rule is not expected to reach 10 min overall, because the 10-minute rule covers only ambulance response after dispatch and only the compliant share (A17); no compliance data exists.\n" % ("in range" if 25 <= cal[0][1] <= 35 else "OUTSIDE the range; re-tune before using any comparison"))

    doc.append("## 3. M1, M2 and M3 per arm and regime\n")
    doc.append("**How to read these tables.** The M2 gain of the matching arms is roughly (share of patients moved for capability) x D, and D has no Indian measurement; the share moved is set by the 9 assumed tiers. Section 6.1 shows the gain growing with D and section 4 shows it as a function of p. Do not quote a row of this section on its own.\n")
    doc.append("Overlay scenarios:\n" + "\n".join("- **%s**: %s" % (k, v) for k, v in P.SCENARIOS.items()) + "\n")
    doc.append("The system looks best where the real hospital landscape is worst; we do not know which applies.\n")
    slices = (("all hours", None), ("day", False), ("night", True))
    for r in sim.REGIMES:
        doc.append(results_table(shipped[r], r, "shipped", slices))
    for name in ("all nearest-ED capable", "sparse capable hospitals"):
        for r in sim.REGIMES:
            doc.append(results_table(sim.run(w, base, r, scen[name]), r, name, (("all hours", None),)))
    doc.append("The NHAI-rule regime drops the E3 mobilisation delay and clamps ambulance response to 10 min for the compliant share; with bases about 25 km apart the clamp changes little, so this regime is mostly \"no mobilisation delay\".\n")
    doc.append("Under the NHAI-rule regime on a stretch that already has ATMS-style alerts (`baseline_atms_alerts`), the detection-only arm adds about nothing; here that flag is off because it is unknown for NH-65.\n")

    doc.append("## 3A. Four-arm split: what each feature adds to the baseline\n")
    doc.append("Paired per crash (each crash is run through every arm with the same random draws), mean over serious casualties, minutes saved relative to the baseline arm; negative means later than the baseline. M1 is saved by detection; M2 is saved by matching; M3 is the cost of matching. The interaction is full minus the two single-feature savings; the two features act on different quantities, so it should be near zero.\n")
    for r in sim.REGIMES:
        rows = []
        for arm in ("detection_only", "matching_only", "full"):
            rows.append([arm] + [f(paired(shipped[r], arm, k), 2) for k in ("m1", "m2", "m3")])
        inter = [f((paired(shipped[r], "full", k) or 0) - (paired(shipped[r], "detection_only", k) or 0) - (paired(shipped[r], "matching_only", k) or 0), 2) for k in ("m1", "m2", "m3")]
        rows.append(["interaction (full - detection - matching)"] + inter)
        doc.append(stamp("shipped", "Regime: %s. Mean minutes saved versus baseline." % r))
        doc.append(table(["arm", "M1 saved", "M2 saved", "M3 saved (negative = cost)"], rows))
    doc.append("Detection (an assumed coverage and recall) acts on M1 only; matching acts on M2 and M3 only. In this model M2 saved includes the M1 saving, so detection's M2 line equals its M1 line.\n")

    doc.append("## 4. Matching gain as a function of p\n")
    doc.append("For patients the rule actually moves (a capable hospital within the caps that is not the nearest emergency department), the simulation gives the mean M2 gain and mean M3 cost per patient. Expected effect at a chosen p = p x that per-patient mean (DERIVED). The row `simulated p` is what this scenario's assumed tiers produce; it is not a finding about NH-65.\n")
    for name in P.SCENARIOS:
        m = sim.matching(shipped["E3-calibrated"] if name == "shipped" else sim.run(w, base, "E3-calibrated", scen[name]))
        doc.append(stamp(name, "Per-patient means among patients moved to a different hospital than the nearest ED."))
        rows = [["simulated p (nearest ED not capable)", f(m["p_not_capable"], 2), "", ""],
                ["share of moved patients whose nearest ED is not capable", f(m["capability_share"], 2), "", ""],
                ["simulated share moved by the rule", f(m["p_moved"], 2), f(m["gain_given_moved"]), f(m["cost_given_moved"])]]
        for p in PS:
            rows.append(["p = %.2f" % p, "", f(p * m["gain_given_moved"]) if m["gain_given_moved"] is not None else "n/a",
                         f(p * m["cost_given_moved"]) if m["cost_given_moved"] is not None else "n/a"])
        doc.append(table(["row", "value", "mean M2 gain, min", "mean M3 cost, min"], rows))
    doc.append("Columns: the `share moved` row is per moved patient; the `p = x` rows are per serious casualty at that p. In the `all nearest-ED capable` scenario no patient is rerouted for capability; the moves that remain come from the designated-hospital tie-break, which costs time and gains nothing. p on NH-65 is unpublished. If p is x and D is 90 min, the approximate simulated mean M2 gain is the p = x row (approximate: the tie-break moves stay fixed as p changes).\n")

    doc.append("## 5. Break-even D\n")
    doc.append("D is the stabilise-and-refer delay. For a patient the rule moves, the M2 gain is D + transfer leg - extra drive; the M3 cost is the extra drive. Break-even D is where the mean M2 gain per moved patient equals the mean M3 cost per moved patient; the D term applies only to moved patients whose nearest ED is not capable (the others are moved by the designated-hospital tie-break), so it is divided by that share. p cancels, because both scale with it. A negative value means the gain exceeds the cost even at D = 0 (the baseline drives to the nearest hospital and then back across the road to the capable one). Equal weighting of M2 gain and M3 cost is a convention for this table; the two minutes are not clinically equivalent.\n")
    rows = []
    for name in P.SCENARIOS:
        be = sim.break_even_d(w, base, scen[name])
        worse = []
        for D in (0, 30):
            m = sim.matching(sim.run(w, dict(quick, refer_delay_min=float(D)), "E3-calibrated", scen[name]))
            worse.append("n/a" if m["share_worse"] is None else f(m["share_worse"], 2))
        shown = "n/a (no patient is moved for capability)" if be is None else ("none: gain exceeds cost for every D >= 0 (value %s)" % f(be) if be < 0 else f(be))
        rows.append([name, shown, worse[0], worse[1]])
    doc.append(stamp("each row", d=False))
    doc.append(table(["overlay scenario", "break-even D (min)", "share of moved patients with M2 worse than baseline, D = 0", "same, D = 30"], rows))

    doc.append("## 6. Sweeps\n")
    doc.append("### 6.1 Matching: D x overlay scenario (E3-calibrated regime)\n")
    rows = []
    for name in P.SCENARIOS:
        for D in (30, 60, 120, 240):
            m = sim.matching(sim.run(w, dict(quick, refer_delay_min=float(D)), "E3-calibrated", scen[name]))
            rows.append([name, D, f(m["mean_gain"]), f(m["mean_cost"]), f(m["p_moved"], 2)])
    doc.append(stamp("each row", "Mean over all serious casualties.", d=False))
    doc.append(table(["overlay scenario", "D (min)", "mean M2 gain", "mean M3 cost", "share moved"], rows))
    doc.append("### 6.2 Detection: night reporting median x coverage (shipped; detection recall is an ASSUMPTION)\n")
    rows = []
    for night in (5, 10, 20, 30):
        row = [night]
        for c in (0.25, 0.5, 1.0):
            res = sim.run(w, dict(quick, report_median_night=float(night), coverage=c), "E3-calibrated", scen["shipped"])
            row.append(f(sim.summary(res["baseline"], "m1")["median"] - sim.summary(res["detection_only"], "m1")["median"]))
        rows.append(row)
    doc.append(stamp("shipped", "Median M1 saving in minutes (baseline minus detection-only), all hours. Not measured; recall is assumed."))
    doc.append(table(["night median report delay (min)", "coverage 0.25", "coverage 0.5", "coverage 1.0"], rows))
    doc.append("### 6.3 Alert level for phone-reported crashes (A19), destination from the alert level only\n")
    rows = []
    for level in ("P1", "P2", "P3"):
        res = sim.run(w, dict(quick, phone_level=level, use_crew_priority=False), "E3-calibrated", scen["shipped"])
        m = sim.matching(res)
        rows.append([level, f(m["mean_gain"]), f(m["mean_cost"]), f(m["p_moved"], 2)])
    doc.append(stamp("shipped", "No crew re-triage step; P3 sends the patient to the nearest ED."))
    doc.append(table(["phone alert level", "mean M2 gain", "mean M3 cost", "share moved"], rows))
    doc.append("### 6.4 Crew under-triage (A14)\n")
    rows = []
    for g in (0.0, 0.1, 0.3):
        m = sim.matching(sim.run(w, dict(quick, undertriage=g), "E3-calibrated", scen["shipped"]))
        rows.append([g, f(m["mean_gain"]), f(m["mean_cost"]), f(m["p_moved"], 2)])
    doc.append(stamp("shipped"))
    doc.append(table(["share wrongly called GREEN", "mean M2 gain", "mean M3 cost", "share moved"], rows))
    doc.append("### 6.5 Bypass caps (A15): extra minutes allowed beyond the nearest emergency department\n")
    rows = []
    for extra in (15, 30, 45, 60):
        caps = {"red": {"abs": 60, "extra": extra}, "yellow": {"abs": 60, "extra": extra}}
        m = sim.matching(sim.run(w, dict(quick, caps=caps), "E3-calibrated", scen["shipped"]))
        rows.append([extra, f(m["mean_gain"]), f(m["mean_cost"]), f(m["p_moved"], 2)])
    doc.append(stamp("shipped", "The same extra-minutes cap is applied to RED and YELLOW; the 60-minute absolute cap is unchanged. Range is an ASSUMPTION."))
    doc.append(table(["extra-minutes cap", "mean M2 gain", "mean M3 cost", "share moved"], rows))
    doc.append("### 6.6 Designation margin (A16)\n")
    rows = []
    for margin in (0, 10, 20):
        m = sim.matching(sim.run(w, dict(quick, margin={"red": margin, "yellow": margin}), "E3-calibrated", scen["shipped"]))
        allcap = sim.matching(sim.run(w, dict(quick, margin={"red": margin, "yellow": margin}), "E3-calibrated", scen["all nearest-ED capable"]))
        rows.append([margin, f(m["mean_gain"]), f(m["mean_cost"]), f(allcap["mean_gain"]), f(allcap["mean_cost"]), f(allcap["p_moved"], 2)])
    doc.append(stamp("shipped and all nearest-ED capable", "Same margin for RED and YELLOW; GREEN has none. Range is an ASSUMPTION."))
    doc.append(table(["margin (min)", "shipped: mean M2 gain", "shipped: mean M3 cost", "all-capable: mean M2 gain", "all-capable: mean M3 cost", "all-capable: share moved"], rows))
    doc.append("In the all-capable scenario every move is the designated-hospital tie-break: it costs time and gains nothing, and it vanishes at margin 0.\n")
    doc.append("### 6.7 Stabilise-and-refer delay D x transfer re-dispatch time (the transfer leg T_NC)\n")
    rows = []
    for D in (30, 90, 240):
        row = [D]
        for red in (0, 15, 30):
            m = sim.matching(sim.run(w, dict(quick, refer_delay_min=float(D), redispatch_min=float(red)), "E3-calibrated", scen["shipped"]))
            row.append(f(m["mean_gain"]))
        rows.append(row)
    doc.append(stamp("shipped", "Mean M2 gain over all serious casualties. Both ranges are ASSUMPTIONS (redispatch 0 is generous to the baseline).", d=False))
    doc.append(table(["D (min)", "re-dispatch 0 min", "re-dispatch 15 min", "re-dispatch 30 min"], rows))
    doc.append("### 6.8 Ambulance busy probability (A6) and scene time (A9)\n")
    rows = []
    for busy in (0.0, 0.15, 0.3):
        res = sim.run(w, dict(quick, busy=busy), "E3-calibrated", scen["shipped"])
        rows.append(["busy", busy, f(sim.summary(res["baseline"], "m2")["median"]), f(sim.summary(res["full"], "m2")["median"]), f(sim.summary(res["full"], "m3")["median"])])
    for scene in (5.0, 12.0, 20.0):
        res = sim.run(w, dict(quick, scene_min=scene), "E3-calibrated", scen["shipped"])
        rows.append(["scene time", scene, f(sim.summary(res["baseline"], "m2")["median"]), f(sim.summary(res["full"], "m2")["median"]), f(sim.summary(res["full"], "m3")["median"])])
    doc.append(stamp("shipped", "Median minutes. Ranges are ASSUMPTIONS."))
    doc.append(table(["parameter", "value", "baseline M2 median", "full M2 median", "full M3 median"], rows))
    doc.append("### 6.9 Detection break-even (formula only; no simulation)\n")
    L, F_ = base["pipeline_latency_min"], sum(base["confirm_min"]) / 2
    doc.append("The M1 saving from detection is approximately c x r x (R - L - F), where c is camera coverage, r recall, R the baseline reporting delay, L the pipeline latency and F the operator confirmation time. Detection helps only when R > L + F. With the assumed L = %.1f min and F = %.1f min (the middle of the assumed 1-2 min), R must exceed about %.1f min before any camera alert is earlier than the phone call. c, r, L, F and R are all ASSUMPTIONS because detection is not evaluated; on a stretch that already has ATMS-style alerts R is already short and the saving is close to zero. This is an algebraic statement, not a simulated result.\n" % (L, F_, L + F_))
    doc.append("## 7. Limitations: what this does not show\n")
    doc.append("- Outcomes. Minutes are not deaths. We do not claim any mortality or survival effect.\n- Any claim about a named hospital.\n- Detection performance: detection is not evaluated, so every detection result rests on assumed coverage and recall.\n- Over-triage: only serious casualties are simulated, so the cost of bypassing for a patient who did not need it is not simulated.\n- The benefit of a pre-alert (D is the same with and without it), crew capability (basic or advanced life support), en-route deterioration, and live hospital status such as diversion or a busy theatre (tiers are static assumptions).\n- The PM-RAHAT cashless benefit of a designated hospital; only the time cost of the tie-break appears.\n- Seed-to-seed spread: no confidence interval is reported.\n- Traffic, night speeds, westbound crashes, or an ambulance slower than free-flow.\n- Not added (Ojas, 2026-12-13): S1 and S2 per arm, and ambulance cycle time per arm.\n")
    return "\n".join(doc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--crashes", type=int, default=1000)
    ap.add_argument("--sweep-seeds", type=int, default=5)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    text = build(a.seeds, a.crashes, a.sweep_seeds)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
