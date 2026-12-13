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


def node(nodes, i):
    return {"id": i, "lat": nodes[i][0], "lon": nodes[i][1]}


def compare(doc, proposed):
    scene = scene_point(doc)
    hospitals = seed.hospitals()
    nodes = coordinates(hospitals)
    if scene not in nodes:
        return None
    items = [node(nodes, i) for i in [scene] + [h["id"] for h in hospitals]]
    matrix = eta.eta_matrix(items, items)
    amb = proposed.get("ambulance")
    params = {"ambulance_eta_min": amb["eta_to_scene_min"]} if amb else None
    scened = dict(doc, location=dict(doc["location"], point_id=scene))
    out = rules.compare_destinations(scened, scene, hospitals, matrix, params)
    if out:
        merged = rules.merged(params)
        out["assumptions"] = {"scene_min": merged["scene_min"], "refer_delay_min": merged["refer_delay_min"]}
    return out


def drive_minutes(doc, hospital_id):
    scene = scene_point(doc)
    nodes = coordinates(seed.hospitals())
    if scene not in nodes or hospital_id not in nodes:
        return None
    matrix = eta.eta_matrix([node(nodes, scene)], [node(nodes, hospital_id)])
    return round(matrix["minutes"][scene][hospital_id], 1)
