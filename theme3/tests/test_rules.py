import copy

import pytest

from theme3 import eta, rules, seed


def hosp(hid, tier, designated=False):
    return {"id": hid, "tier": tier, "designated": designated, "ed_24x7": "yes"}


def matrix(rows):
    return {"minutes": rows, "source": "precomputed", "meta": {}}


def incident(level="P2", point="S", **extra):
    d = {"incident_id": "INC-T", "level": level, "location": {"point_id": point}, "crew_priority": None, "stabilise_first": False}
    d.update(extra)
    return d


HOSPITALS = [hosp("N", "T3"), hosp("C", "T2"), hosp("D", "T2", True)]


def scene(n, c, d=None):
    row = {"N": n, "C": c, "D": d if d is not None else c + 100}
    return matrix({"S": row, "A1": {"S": 5.0}, "A2": {"S": 5.0}, "N": {"C": 25.0, "D": 40.0}, "C": {"D": 10.0}, "D": {"C": 10.0}})


def test_capable_within_caps_goes_direct():
    a = rules.assign(incident(), [], HOSPITALS, scene(10, 25))
    assert a["recommended"]["hospital_id"] == "C" and a["reason_code"] == "capable_within_caps"
    assert a["eta_diff_min"] == 15 and a["transfer_flag"] is False and a["stage"] == "provisional"
    assert "15 min further" in a["reason"] and "no inter-hospital transfer expected" in a["reason"]


def test_cap_exceeded_goes_nearest_flags_transfer_and_prealerts_capable():
    a = rules.assign(incident(), [], HOSPITALS, scene(10, 35))
    assert a["recommended"]["hospital_id"] == "N" and a["reason_code"] == "cap_exceeded"
    assert a["transfer_flag"] is True and a["prealert_hospital_id"] == "C" and a["eta_diff_min"] == 0
    assert rules.assign(incident("P1"), [], HOSPITALS, scene(10, 35))["reason_code"] == "capable_within_caps"


def test_absolute_cap():
    a = rules.assign(incident("P1"), [], [hosp("N", "T3"), hosp("C", "T2")], matrix({"S": {"N": 50, "C": 65}}))
    assert a["reason_code"] == "cap_exceeded"


def test_unknown_level_is_handled_as_p2():
    assert rules.assign(incident("UNKNOWN"), [], HOSPITALS, scene(10, 35))["reason_code"] == "cap_exceeded"


def test_green_goes_to_nearest_even_if_t3():
    a = rules.assign(incident("P3"), [], HOSPITALS, scene(10, 15))
    assert a["recommended"]["hospital_id"] == "N" and a["reason_code"] == "green_nearest"


def test_crew_priority_makes_the_stage_final_and_overrides_alert_level():
    a = rules.assign(incident("P3", crew_priority="YELLOW"), [], HOSPITALS, scene(10, 15))
    assert a["stage"] == "final" and a["reason_code"] == "capable_within_caps"


def test_stabilise_first_goes_nearest_whatever_the_level():
    a = rules.assign(incident("P1", stabilise_first=True), [], HOSPITALS, scene(10, 15))
    assert a["reason_code"] == "stabilise_first" and a["recommended"]["hospital_id"] == "N"
    assert a["prealert_hospital_id"] == "C" and a["transfer_flag"] is True and "transfer flagged" in a["reason"]
    capable_near = rules.assign(incident("P1", stabilise_first=True), [], [hosp("N", "T2"), hosp("C", "T2")], matrix({"S": {"N": 8, "C": 20}}))
    assert capable_near["transfer_flag"] is False and "transfer flagged" not in capable_near["reason"]
    green = rules.assign(incident("P3", stabilise_first=True), [], HOSPITALS, scene(10, 15))
    assert green["reason_code"] == "stabilise_first" and green["prealert_hospital_id"] == "C" and green["transfer_flag"] is True


def test_transfer_flag_only_when_a_transfer_is_expected():
    assert rules.assign(incident("P3"), [], HOSPITALS, scene(10, 15))["transfer_flag"] is False
    assert rules.assign(incident(), [], HOSPITALS, scene(10, 15), {"mode": "nearest"})["transfer_flag"] is False
    assert rules.assign(incident(), [], HOSPITALS, scene(10, 35))["transfer_flag"] is True


def test_missing_ed_field_is_not_an_open_ed():
    a = rules.assign(incident(), [], [{"id": "U", "tier": "T3"}, hosp("N", "T3"), hosp("C", "T2")], matrix({"S": {"U": 1, "N": 10, "C": 15}}))
    assert a["nearest"]["hospital_id"] == "N"


def test_nearest_mode_is_the_baseline():
    a = rules.assign(incident(), [], HOSPITALS, scene(10, 15), {"mode": "nearest"})
    assert a["reason_code"] == "mode_nearest" and a["recommended"]["hospital_id"] == "N"


def test_designation_is_a_tie_break_inside_the_margin_and_never_crosses_a_tier():
    a = rules.assign(incident(), [], HOSPITALS, scene(10, 20, 30))
    assert a["recommended"]["hospital_id"] == "D" and a["reason_code"] == "designated_preferred"
    far = rules.assign(incident(), [], HOSPITALS, scene(10, 20, 36))
    assert far["recommended"]["hospital_id"] == "C"
    t3_designated = [hosp("N", "T3", True), hosp("C", "T2")]
    assert rules.assign(incident(), [], t3_designated, matrix({"S": {"N": 10, "C": 15}}))["recommended"]["hospital_id"] == "C"


def test_nearest_is_itself_capable():
    a = rules.assign(incident(), [], [hosp("N", "T2"), hosp("C", "T2")], matrix({"S": {"N": 8, "C": 20}}))
    assert a["recommended"]["hospital_id"] == "N" and a["eta_diff_min"] == 0 and "itself assumed-capable" in a["reason"]


def test_no_capable_hospital():
    a = rules.assign(incident(), [], [hosp("N", "T3")], matrix({"S": {"N": 8}}))
    assert a["reason_code"] == "no_capable_found" and a["transfer_flag"] is True and a["prealert_hospital_id"] is None


def test_unverified_and_t0_are_never_destinations():
    a = rules.assign(incident(), [], [hosp("X", "T0"), hosp("Y", "unverified"), hosp("N", "T3"), hosp("C", "T2")],
                     matrix({"S": {"X": 1, "Y": 2, "N": 10, "C": 15}}))
    assert a["nearest"]["hospital_id"] == "N"


def test_ambulance_is_nearest_free_with_ties_by_id():
    m = matrix({"S": {"N": 10, "C": 15}, "P1": {"S": 7.0}, "P2": {"S": 4.0}, "P3": {"S": 4.0}})
    ambulances = [{"ambulance_id": "A3", "point_id": "P3"}, {"ambulance_id": "A2", "point_id": "P2"},
                  {"ambulance_id": "A1", "point_id": "P1", "state": "free"}, {"ambulance_id": "A0", "point_id": "P2", "state": "busy"}]
    a = rules.assign(incident(), ambulances, HOSPITALS[:2], m)
    assert a["ambulance"] == {"ambulance_id": "A2", "eta_to_scene_min": 4.0}
    assert rules.assign(incident(), [], HOSPITALS[:2], m)["ambulance"] is None


def test_assign_is_pure_and_deterministic():
    args = (incident(), [{"ambulance_id": "A1", "point_id": "A1"}], HOSPITALS, scene(10, 25))
    before = copy.deepcopy(args)
    first = rules.assign(*args)
    assert rules.assign(*args) == first and args == before


def test_compare_destinations_matches_the_arithmetic():
    m = scene(10, 25)
    r = rules.compare_destinations(incident(), "S", HOSPITALS, m, {"dispatch_min": 8, "ambulance_eta_min": 5})
    depart = 8 + 5 + 12
    assert r["nearest"] == {"hospital_id": "N", "capable": False, "m2_min": depart + 10 + 90 + 25, "m3_min": depart + 10}
    assert r["direct"] == {"hospital_id": "C", "capable": True, "m2_min": depart + 25, "m3_min": depart + 25}
    assert r["gain_m2_min"] == 100 and r["cost_m3_min"] == 15 and r["reason_code"] == "capable_within_caps"


def test_compare_destinations_when_the_rule_says_go_to_nearest():
    r = rules.compare_destinations(incident(), "S", HOSPITALS, scene(10, 35), {"dispatch_min": 0})
    assert r["nearest"] == r["direct"] and r["gain_m2_min"] == 0 and r["cost_m3_min"] == 0


def test_compare_destinations_reads_dispatch_delay_from_the_incident():
    inc = incident(ts={"t0": "2026-12-13T10:00:00.000Z", "t_dispatch": "2026-12-13T10:06:00.000Z"})
    r = rules.compare_destinations(inc, "S", HOSPITALS, scene(10, 25))
    assert r["direct"]["m3_min"] == 6 + 12 + 25


def test_params_override_caps_and_reach_the_sentence():
    a = rules.assign(incident(), [], HOSPITALS, scene(10, 35), {"caps": {"yellow": {"extra": 30}}})
    assert a["reason_code"] == "capable_within_caps" and "30 min limit" in a["reason"]
    assert rules.DEFAULTS["caps"]["yellow"]["extra"] == 20


def test_real_seed_has_both_demo_cases():
    hospitals = seed.hospitals()
    nodes = eta.load()["meta"]["nodes"]
    items = [{"id": i, "lat": v[0], "lon": v[1]} for i, v in nodes.items()]
    m = eta.eta_matrix(items, items)
    inside = rules.assign(incident(point="P040"), [], hospitals, m)
    assert inside["reason_code"] == "capable_within_caps" and inside["recommended"]["hospital_id"] != inside["nearest"]["hospital_id"]
    edge = rules.assign(incident(point="P148"), [], hospitals, m)
    assert edge["reason_code"] == "cap_exceeded" and edge["transfer_flag"] is True and edge["eta_source"] == "precomputed"
    gain = rules.compare_destinations(incident(point="P040"), "P040", hospitals, m, {"dispatch_min": 8, "ambulance_eta_min": 5})
    assert gain["gain_m2_min"] > 0 and gain["cost_m3_min"] > 0


def test_cache_does_not_change_results():
    m = scene(10, 25)
    cache = {}
    plain = rules.assign(incident(), [], HOSPITALS, m)
    assert rules.assign(incident(), [], HOSPITALS, m, cache=cache) == plain
    assert rules.assign(incident(), [], HOSPITALS, m, cache=cache) == plain and len(cache) == 1
    assert rules.assign(incident("P1"), [], HOSPITALS, m, cache=cache)["inputs"]["level_used"] == "RED" and len(cache) == 2


def test_hospital_with_unknown_ed_is_never_a_destination():
    unknown = dict(hosp("U", "T3"), ed_24x7="unknown")
    a = rules.assign(incident(), [], [unknown, hosp("N", "T3"), hosp("C", "T2")], matrix({"S": {"U": 1, "N": 10, "C": 15}}))
    assert a["nearest"]["hospital_id"] == "N"


def test_green_has_no_designation_preference():
    a = rules.assign(incident("P3"), [], [hosp("N", "T3"), hosp("D", "T3", True)], matrix({"S": {"N": 10, "D": 20}}))
    assert a["recommended"]["hospital_id"] == "N" and a["reason_code"] == "green_nearest"
    y = rules.assign(incident("P2"), [], [hosp("N", "T3"), hosp("D", "T2", True)], matrix({"S": {"N": 10, "D": 20}}))
    assert y["recommended"]["hospital_id"] == "D"
