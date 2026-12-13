import json
import os
import time
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
MATRIX = os.path.join(HERE, "..", "data", "eta_matrix.json")
OUT = os.path.join(HERE, "..", "data", "routes_demo.json")
OSRM = "https://router.project-osrm.org/route/v1/driving/"
SCENES = ("P040", "P148")
BASES = ("P012", "P037", "P062", "P087", "P112", "P137")


def fetch(a, b, nodes):
    url = OSRM + "%f,%f;%f,%f?overview=simplified&geometries=geojson" % (nodes[a][1], nodes[a][0], nodes[b][1], nodes[b][0])
    body = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "crashcare-research/0.1"}), timeout=60))
    r = body["routes"][0]
    return {"distance_km": round(r["distance"] / 1000, 1), "geometry": [[round(lat, 5), round(lon, 5)] for lon, lat in r["geometry"]["coordinates"]]}


def main():
    meta = json.load(open(MATRIX))["meta"]
    nodes = meta["nodes"]
    hospitals = meta["hospitals"]
    pairs = [(s, h) for s in SCENES for h in hospitals] + [(b, s) for s in SCENES for b in BASES] + [(a, b) for a in hospitals for b in hospitals if a != b]
    routes = {}
    for a, b in pairs:
        routes["%s|%s" % (a, b)] = fetch(a, b, nodes)
        time.sleep(1.5)
    json.dump({"meta": {"engine": "OSRM public demo server, route service, car profile, simplified geometry", "built": date.today().isoformat()},
               "routes": routes}, open(OUT, "w"), separators=(",", ":"))
    print("wrote %s: %d routes" % (OUT, len(routes)))


main()
