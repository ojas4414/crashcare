import re

import pytest

from theme3 import eta
from theme3.simulator import params as P
from theme3.simulator import report, sim


@pytest.fixture(scope="module")
def world():
    return sim.world()


def small(**kw):
    return P.get(seeds=2, crashes=200, **kw)


def test_every_parameter_is_labelled_and_assumptions_are_marked():
    assert set(P.DEFAULTS) == set(P.LABELS)
    unlabelled = [k for k, (_, source) in P.LABELS.items() if not re.search(r"ASSUMPTION|problem\.md|design choice", source)]
    assert unlabelled == []


def test_run_is_deterministic(world):
    a = sim.run(world, small(), "E3-calibrated")
    b = sim.run(world, small(), "E3-calibrated")
    assert a == b


def test_common_random_numbers_arms_share_draws(world):
    rows = sim.run(world, small(), "E3-calibrated")
    base, matching, det = rows["baseline"], rows["matching_only"], rows["detection_only"]
    assert [r["m1"] for r in base] == [r["m1"] for r in matching]
    assert [r["night"] for r in base] == [r["night"] for r in det]
    assert all(d["m1"] <= b["m1"] + 1e-9 for b, d in zip(base, det))
    assert any(d["m1"] < b["m1"] for b, d in zip(base, det))
    assert all(b["m3"] <= m["m3"] + 1e-9 or not m["moved"] for b, m in zip(base, matching))


def test_baseline_never_moves_and_gain_is_zero(world):
    rows = sim.run(world, small(), "NHAI-rule")
    assert not any(r["moved"] for r in rows["baseline"] + rows["detection_only"])
    assert all(r["gain"] in (0, None) for r in rows["baseline"])


def test_gain_per_moved_patient_rises_one_for_one_with_D(world):
    lo = sim.matching(sim.run(world, small(refer_delay_min=30.0), "E3-calibrated"))
    hi = sim.matching(sim.run(world, small(refer_delay_min=120.0), "E3-calibrated"))
    assert lo["capability_share"] == pytest.approx(hi["capability_share"])
    assert hi["gain_given_moved"] - lo["gain_given_moved"] == pytest.approx(90.0 * lo["capability_share"], abs=0.2)
    be = sim.break_even_d(world, small(), P.scenario("shipped", world["hospitals"]))
    at = sim.matching(sim.run(world, small(refer_delay_min=max(be, 0.0)), "E3-calibrated"))
    if be >= 0:
        assert at["gain_given_moved"] == pytest.approx(at["cost_given_moved"], abs=0.3)
    assert hi["cost_given_moved"] == pytest.approx(lo["cost_given_moved"], abs=1e-6)


def test_scenarios_change_capability_only(world):
    hospitals = world["hospitals"]
    allcap = P.scenario("all nearest-ED capable", hospitals)
    pess = P.scenario("sparse capable hospitals", hospitals)
    assert all(h["capable"] for h in allcap) and [h["id"] for h in pess if h["capable"]] == list(P.EXTREMES)
    assert [h["id"] for h in allcap] == [h["id"] for h in hospitals]
    assert sim.matching(sim.run(world, small(), "E3-calibrated", allcap))["p_not_capable"] == 0


def test_simulator_refuses_to_run_on_straight_line_etas():
    eta.set_fault("matrix_off", True)
    try:
        with pytest.raises(RuntimeError):
            sim.world()
    finally:
        eta.set_fault("matrix_off", False)


def test_report_stamps_every_table_and_names_the_overlay_hash(tmp_path):
    out = tmp_path / "r.md"
    text = report.build(1, 100, 1)
    lines = text.split("\n")
    tables = [i for i, l in enumerate(lines) if l.startswith("|---")]
    assert len(tables) > 10
    for i in tables:
        if lines[i - 1].startswith("| name"):
            continue
        above = "\n".join(lines[max(0, i - 6): i])
        assert P.STAMP in above, lines[i - 1]
    assert P.overlay_hash() in text and "not a finding" in text and "No single headline gain" in text
    assert "ASSUMPTION" in text and "Detection is not evaluated" in text
    assert re.search(r"headline gain of \d", text) is None
