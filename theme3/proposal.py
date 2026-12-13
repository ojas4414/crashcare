from theme3 import db, eta, rules, seed


def scene_point(doc):
    loc = doc["location"]
    if loc["point_id"]:
        return loc["point_id"]
    if loc["lat"] is None or loc["lon"] is None:
        return None
    points = seed.crash_points()
    here = (loc["lat"], loc["lon"])
    return min(points, key=lambda k: eta.haversine_km(here, points[k])) if points else None


def coordinates(hospitals):
    nodes = {k: v for k, v in (eta.load() or {"meta": {"nodes": {}}})["meta"]["nodes"].items()}
    for h in hospitals:
        nodes[h["id"]] = [h["lat"], h["lon"]]
    return nodes


def propose(c, doc, params=None):
    scene = scene_point(doc)
    if scene is None:
        return None
    hospitals = seed.hospitals()
    nodes = coordinates(hospitals)
    ambulances = [a for a in db.list_ambulances(c) if a["point_id"] in nodes]
    ids = [scene] + sorted({a["point_id"] for a in ambulances}) + [h["id"] for h in hospitals]
    if scene not in nodes:
        return None
    items = [{"id": i, "lat": nodes[i][0], "lon": nodes[i][1]} for i in dict.fromkeys(ids)]
    matrix = eta.eta_matrix(items, items)
    scened = dict(doc, location=dict(doc["location"], point_id=scene))
    return rules.assign(scened, ambulances, hospitals, matrix, params)
