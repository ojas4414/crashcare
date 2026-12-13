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


def stamp(scenario, extra=""):
    return "*%s. Overlay scenario: %s.%s*\n" % (P.STAMP, scenario, (" " + extra) if extra else "")


def results_table(rows, regime, scenario, slices):
    out = []
    for name, night in slices:
        for arm in sim.ARMS:
            r = rows[arm]
            m1, m2, m3 = (sim.summary(r, k, night) for k in ("m1", "m2", "m3"))
            out.append([regime, name, arm, m1["n"], "%s / %s" % (f(m1["median"]), f(m1["p90"])),
                        "%s / %s" % (f(m2["median"]), f(m2["p90"])), "%s / %s" % (f(m3["median"]), f(m3["p90"]))])
    return stamp(scenario, "Minutes from crash, serious casualties only, median / p90.") + "\n" + table(["regime", "slice", "arm", "n", "M1 dispatch", "M2 capable hospital", "M3 first hospital"], out)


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
    doc.append("Regime E3-calibrated should land near 25-35 min [E3]: %s. Regime NHAI-rule is not expected to reach 10 min overall, because the 10-minute rule covers only ambulance response after dispatch and only the compliant share (A17); no compliance data exists.\n" % ("OK" if 25 <= cal[0][1] <= 35 else "OUTSIDE the range; fix the parameters before using any comparison"))

    doc.append("## 3. M1, M2 and M3 per arm and regime\n")
    slices = (("all hours", None), ("day", False), ("night", True))
    for r in sim.REGIMES:
        doc.append(results_table(shipped[r], r, "shipped", slices))
    for name in ("all nearest-ED capable", "pessimistic"):
        for r in sim.REGIMES:
            doc.append(results_table(sim.run(w, base, r, scen[name]), r, name, (("all hours", None),)))
    doc.append("Under the NHAI-rule regime on a stretch that already has ATMS-style alerts (`baseline_atms_alerts`), the detection-only arm adds about nothing; here that flag is off because it is unknown for NH-65.\n")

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
    doc.append("Columns: the `share moved` row is per moved patient; the `p = x` rows are per serious casualty at that p. In the `all nearest-ED capable` scenario no patient is rerouted for capability; the moves that remain come from the designated-hospital tie-break, which costs time and gains nothing. p on NH-65 is unpublished. If p is x, the simulated gain is the p = x row.\n")

    doc.append("## 5. Break-even D\n")
    doc.append("D is the stabilise-and-refer delay. For a patient the rule moves, the M2 gain is D + transfer leg - extra drive; the M3 cost is the extra drive. Break-even D is where the mean M2 gain per moved patient equals the mean M3 cost per moved patient; the D term applies only to moved patients whose nearest ED is not capable (the others are moved by the designated-hospital tie-break), so it is divided by that share. p cancels, because both scale with it. A negative value means the gain exceeds the cost even at D = 0 (the transfer leg alone repays the extra drive).\n")
    rows = []
    for name in P.SCENARIOS:
        be = sim.break_even_d(w, base, scen[name])
        rows.append([name, "n/a (no patient is moved)" if be is None else f(be)])
    doc.append(stamp("each row"))
    doc.append(table(["overlay scenario", "break-even D (min)"], rows))

    doc.append("## 6. Sweeps\n")
    doc.append("### 6.1 Matching: D x overlay scenario (E3-calibrated regime)\n")
    rows = []
    for name in P.SCENARIOS:
        for D in (30, 60, 120, 240):
            m = sim.matching(sim.run(w, dict(quick, refer_delay_min=float(D)), "E3-calibrated", scen[name]))
            rows.append([name, D, f(m["mean_gain"]), f(m["mean_cost"]), f(m["p_moved"], 2)])
    doc.append(stamp("each row", "Mean over all serious casualties."))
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
    doc.append("## 7. What this does not show\n")
    doc.append("- Outcomes. Minutes are not deaths; Indian evidence that shorter prehospital time alone lowers mortality is mixed.\n- Any claim about a named hospital.\n- Detection performance: detection is not evaluated, so every detection result above rests on assumed coverage and recall.\n- Traffic, night speeds, westbound crashes, hospital crowding, or an ambulance that is not free-flow.\n")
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
