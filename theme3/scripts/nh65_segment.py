import csv
import heapq
import json
import math
import os
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
OVERPASS = "https://overpass-api.de/api/interpreter"
START = (17.3176, 78.6568)
END_KM = 150
BBOX = "16.80,78.40,17.60,80.15"
RADIUS_KM = 20


def haversine(a, b):
    p = math.pi / 180
    dl = (b[0] - a[0]) * p
    dn = (b[1] - a[1]) * p
    h = math.sin(dl / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin(dn / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def overpass(name, query):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        for wait in (0, 20, 40, 80, 160):
            time.sleep(wait)
            req = urllib.request.Request(OVERPASS, urllib.parse.urlencode({"data": query}).encode(), {"User-Agent": "crashcare-research/0.1"})
            try:
                body = urllib.request.urlopen(req, timeout=150).read()
                json.loads(body)
                open(path, "wb").write(body)
                break
            except Exception:
                continue
    return json.load(open(path, encoding="utf8"))


def centreline():
    q = '[out:json][timeout:90];way["highway"="trunk"]["ref"~"NH ?65"](%s);out tags geom;' % BBOX
    graph = {}
    for e in overpass("nh65_raw.json", q)["elements"]:
        pts = [(p["lat"], p["lon"]) for p in e["geometry"]]
        if e["tags"].get("oneway") != "yes" or pts[-1][1] < pts[0][1]:
            continue
        for a, b in zip(pts, pts[1:]):
            graph.setdefault(a, []).append((b, haversine(a, b)))
    nodes = list(graph)
    nearest = lambda q: min(nodes, key=lambda n: haversine(n, q))
    src = nearest(START)
    dst = nearest((16.985, 79.970))
    dist = {src: 0}
    prev = {}
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == dst:
            break
        if d > dist[u]:
            continue
        for v, w in graph.get(u, []):
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (d + w, v))
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return path[::-1]


def resample(path, step_km):
    out = [path[0]]
    carry = 0.0
    for a, b in zip(path, path[1:]):
        seg = haversine(a, b)
        pos = step_km - carry
        while pos <= seg:
            f = pos / seg
            out.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
            pos += step_km
        carry = seg - (pos - step_km)
    return out


def samples():
    return resample(centreline(), 1.0)[: END_KM + 1]


def candidates(pts):
    q = (
        '[out:json][timeout:90];(nwr["amenity"="hospital"](%s);nwr["healthcare"="hospital"](%s);'
        'nwr["emergency"="yes"]["amenity"~"clinic|doctors|nursing_home"](%s););out tags center;' % (BBOX, BBOX, BBOX)
    )
    fine = resample(pts, 0.5)
    rows = {}
    for e in overpass("osm_hospitals.json", q)["elements"]:
        c = (e["lat"], e["lon"]) if e["type"] == "node" else (e["center"]["lat"], e["center"]["lon"])
        d = min(haversine(c, p) for p in fine)
        if d <= RADIUS_KM:
            rows[(e["type"], e["id"])] = (e["tags"].get("name", ""), c, round(d, 1), e["tags"])
    return rows


if __name__ == "__main__":
    pts = samples()
    print(len(pts) - 1, "km;", pts[0], pts[-1])
    with open(os.path.join(CACHE, "samples.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["km", "lat", "lon"])
        for i, p in enumerate(pts):
            w.writerow([i, round(p[0], 6), round(p[1], 6)])
    rows = candidates(centreline())
    with open(os.path.join(CACHE, "candidates.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["osm", "name", "lat", "lon", "km_from_segment", "amenity", "emergency", "operator", "website"])
        for k, (n, c, d, t) in sorted(rows.items(), key=lambda kv: kv[1][1][1]):
            w.writerow(["%s/%s" % k, n, round(c[0], 6), round(c[1], 6), d, t.get("amenity", ""), t.get("emergency", ""), t.get("operator", ""), t.get("website", t.get("contact:website", ""))])
    print(len(rows), "candidates")
