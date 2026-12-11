import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "hospitals_nh65.csv")
FIELDS = ["ed_24x7", "surgeon_24x7", "ortho_24x7", "anaesthetist_24x7", "ot_24x7", "ct_24x7", "blood", "icu_ventilator", "neurosurgery_24x7", "t3_basics_24x7"]
T2_FIELDS = ["ed_24x7", "surgeon_24x7", "ortho_24x7", "anaesthetist_24x7", "ot_24x7", "ct_24x7", "icu_ventilator"]
COLUMNS = ["id", "osm_id", "name", "lat", "lon", "source", "source_url", "pmjay_empanelled"] + FIELDS + ["tier", "tier_basis", "notes"]


def tier(h):
    if h["ed_24x7"] == "no":
        return "T0", "ed_24x7=no"
    missing = [f for f in T2_FIELDS if h[f] != "yes"] + ([] if h["blood"] in ("bank", "storage", "yes") else ["blood"])
    if not missing:
        return "T2", "all T2 fields sourced yes"
    if h["ed_24x7"] == "yes" and h["t3_basics_24x7"] == "yes" and any(h[f] == "no" for f in T2_FIELDS + ["blood"]):
        return "T3", "ed_24x7=yes, T3 basics yes, a T2 field is no"
    return "unverified", "not confirmed: " + ",".join(missing)


def build():
    curated = {r["osm"]: r for r in csv.DictReader(open(os.path.join(HERE, "nh65_curated.csv"), encoding="utf8"))}
    rows = list(csv.DictReader(open(os.path.join(HERE, "cache", "candidates.csv"), encoding="utf8")))
    for k, c in curated.items():
        if not any(r["osm"] == k for r in rows):
            rows.append({"osm": k, "name": c["name"], "lat": c["lat"], "lon": c["lon"], "amenity": "", "emergency": ""})
    rows.sort(key=lambda r: float(r["lon"]))
    out = []
    for i, r in enumerate(rows, 1):
        c = curated.get(r["osm"], {})
        h = {f: c.get(f) or "unverified" for f in FIELDS}
        h["id"] = "H%03d" % i
        h["osm_id"] = r["osm"] if "/" in r["osm"] else ""
        h["name"] = c.get("name") or r["name"] or "(unnamed OSM hospital)"
        h["lat"] = c.get("lat") or r["lat"]
        h["lon"] = c.get("lon") or r["lon"]
        h["source"] = c.get("source") or "OpenStreetMap"
        h["source_url"] = "https://www.openstreetmap.org/" + r["osm"] if "/" in r["osm"] else ""
        h["pmjay_empanelled"] = c.get("pmjay_empanelled") or "unknown"
        h["tier"], h["tier_basis"] = tier(h)
        h["notes"] = c.get("notes", "")
        out.append(h)
    with open(OUT, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    print(len(build()), "rows")
