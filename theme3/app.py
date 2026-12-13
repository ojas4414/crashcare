import json
import os
import re
import sqlite3
import uuid

from fastapi import FastAPI
from starlette.responses import JSONResponse
from starlette.staticfiles import StaticFiles

from theme3 import contracts, db, eta, incidents, proposal, replay, seed
from theme3.hub import Hubs, hospital_token

PORT = int(os.environ.get("PORT", "8100"))
HERE = os.path.dirname(os.path.abspath(__file__))
BANNER = "DEMO ONLY: hospital tiers are ASSUMED, not verified, and are not a rating of any hospital. Not for real dispatch."


def create_app():
    db.init_db()
    demo = os.environ.get("CRASHCARE_DEMO") == "1"
    hubs = Hubs()
    app = FastAPI(title="CrashCare theme3")
    app.state.hubs = hubs
    prealerts = {}

    def snapshot():
        with db.conn() as c:
            open_incidents = [contracts.operator_view(d) for d in db.list_incidents(c, open_only=True)]
            return {"incidents": open_incidents, "ambulances": db.list_ambulances(c)}

    def publish(messages):
        for type, payload in messages:
            hubs.operator.publish(type, payload)

    def send_prealert(hospital_id, doc, transfer_flag, at):
        payload = {"incident_id": doc["incident_id"], "level": doc["level"], "crew_priority": doc["crew_priority"],
                   "mechanism": doc["mechanism"], "transfer_flag": transfer_flag,
                   "eta_from_scene_min": proposal.drive_minutes(doc, hospital_id), "sent_at": at, "simulated": True}
        prealerts.setdefault(hospital_id, {})[doc["incident_id"]] = payload
        hubs.hospital(hospital_id).publish("prealert.stage1", payload)

    def cancel_prealert(hospital_id, incident_id):
        prealerts.get(hospital_id, {}).pop(incident_id, None)
        hubs.hospital(hospital_id).publish("prealert.cancelled", {"incident_id": incident_id})

    def prealert(doc):
        a = doc.get("assignment") or {}
        target = a.get("prealert_hospital_id")
        if not target:
            return
        at = contracts.now()
        send_prealert(target, doc, a["transfer_flag"], at)
        hubs.operator.publish("prealert.status", {"incident_id": doc["incident_id"], "hospital_id": target, "stage": 1, "sent_at": at})
        with db.conn(write=True) as c:
            db.add_timeline(c, doc["incident_id"], at, "prealert", "system", None, None, doc["version"], {"hospital_id": target, "stage": 1})

    async def body(request):
        raw = await request.body()
        return json.loads(raw) if raw.strip() else {}

    def actor_of(data):
        a = data.get("actor")
        return "operator:" + a if isinstance(a, str) and re.fullmatch(r"op\d{1,2}", a) else "operator"

    async def post_event(request):
        ev = contracts.validate_event(await body(request))
        return ingest(ev, float(request.headers.get("x-replay-speed", "1")))

    def ingest(ev, speed):
        with db.conn(write=True) as c:
            doc, disposition, messages = incidents.ingest_event(c, ev, contracts.now(), speed)
        publish(messages)
        return JSONResponse(
            {"incident": contracts.operator_view(doc), "disposition": disposition, "duplicate": disposition == "duplicate"},
            status_code=200 if disposition != "created" else 201,
        )

    async def post_incident(request):
        data = await body(request)
        call = contracts.validate_call(data)
        with db.conn(write=True) as c:
            doc, disposition, messages = incidents.ingest_call(c, call, actor_of(data), contracts.now())
        publish(messages)
        return JSONResponse(
            {"incident": contracts.operator_view(doc), "disposition": disposition, "duplicate": disposition == "duplicate"},
            status_code=200 if disposition == "duplicate" else 201,
        )

    async def post_action(request):
        incident_id = request.path_params["incident_id"]
        action = request.url.path.rsplit("/", 1)[-1]
        data = await body(request)
        if action == "advance":
            action = data.get("action")
            if action not in incidents.ACTIONS or action in ("confirm", "reject", "accept"):
                raise ValueError("advance needs action: scene, depart, hospital, transfer, capable or close")
        with db.conn(write=True) as c:
            doc, applied, messages = incidents.act(c, incident_id, action, data, actor_of(data), contracts.now())
        publish(messages)
        if applied and action == "accept":
            prealert(doc)
        return JSONResponse({"incident": contracts.operator_view(doc), "applied": applied, "already_applied": not applied})

    async def post_override(request):
        incident_id = request.path_params["incident_id"]
        data = await body(request)
        ids = {h["id"] for h in seed.hospitals()}
        with db.conn(write=True) as c:
            doc, applied, messages, old = incidents.override(c, incident_id, data, actor_of(data), contracts.now(), ids)
        publish(messages)
        if applied:
            at = contracts.now()
            if old and old != data["to_hospital_id"]:
                cancel_prealert(old, incident_id)
            send_prealert(data["to_hospital_id"], doc, None, at)
            hubs.operator.publish("prealert.status", {"incident_id": incident_id, "hospital_id": data["to_hospital_id"], "stage": 1, "sent_at": at})
        return JSONResponse({"incident": contracts.operator_view(doc), "applied": applied, "already_applied": not applied})

    async def get_incidents(request):
        with db.conn() as c:
            docs = db.list_incidents(c, open_only=request.query_params.get("open") == "1")
        return JSONResponse({"incidents": [contracts.operator_view(d) for d in docs]})

    async def get_incident(request):
        incident_id = request.path_params["incident_id"]
        with db.conn() as c:
            doc = db.get_incident(c, incident_id)
            if doc is None:
                raise incidents.NotFound(incident_id)
            timeline = db.timeline(c, incident_id)
        return JSONResponse({"incident": contracts.operator_view(doc), "timeline": timeline,
                             "m1": incidents.m1(doc), "m2": incidents.m2(doc), "m3": incidents.m3(doc)})

    def tier_label(tier):
        return "assumed %s (counted as T2+ in v1)" % tier if tier == "T1" else "assumed " + tier

    async def get_ui_config(request):
        designated = {r["hospital_id"]: r["assumed_designated"] for r in seed.rows(seed.OVERLAY)}
        hospitals = [{"id": h["id"], "name": h["name"], "lat": h["lat"], "lon": h["lon"], "tier_label": tier_label(h["tier"]),
                      "assumed_capable": h["capable"], "designated": designated[h["id"]]} for h in seed.hospitals()]
        points = [[k, v[0], v[1]] for k, v in sorted(seed.crash_points().items())]
        return JSONResponse({"banner": BANNER, "demo": demo, "eta_source": eta_status(), "hospitals": hospitals,
                             "crash_points": points, "tier_labels": {t: tier_label(t) for t in ("T1", "T2", "T3")},
                             "eta_label": "free-flow estimate", "override_codes": list(incidents.OVERRIDE_CODES),
                             "reject_codes": list(contracts.REJECT_REASONS), "crew_priorities": list(contracts.CREW_PRIORITIES)})

    async def get_proposal(request):
        incident_id = request.path_params["incident_id"]
        with db.conn() as c:
            doc = db.get_incident(c, incident_id)
            proposed = proposal.propose(c, doc) if doc else None
        if proposed is None:
            raise incidents.NotFound(incident_id)
        proposed["scene_point_id"] = proposal.scene_point(doc)
        proposed["compare"] = proposal.compare(doc, proposed)
        return JSONResponse(proposed)

    async def get_route(request):
        nodes = proposal.coordinates(seed.hospitals())
        ids = [request.query_params.get("from"), request.query_params.get("to")]
        if any(i not in nodes for i in ids):
            raise incidents.NotFound("route")
        return JSONResponse(eta.route(proposal.node(nodes, ids[0]), proposal.node(nodes, ids[1])))

    async def get_tokens(request):
        return JSONResponse({h["id"]: hospital_token(h["id"]) for h in seed.hospitals()})

    async def post_case(request):
        n = request.path_params["n"]
        if n not in ("1", "2"):
            raise incidents.NotFound("case")
        with open(os.path.join(HERE, "data", "cases", "case%s.json" % n), encoding="utf-8") as f:
            ev = replay.rebase([json.load(f)], contracts.now())[0]
        ev["event_id"] = "%s-%s" % (ev["event_id"], uuid.uuid4().hex[:6])
        return ingest(contracts.validate_event(ev), 1.0)

    async def get_snapshot(request):
        snap = snapshot()
        snap["seq"] = hubs.operator.seq
        snap["epoch"] = hubs.operator.epoch
        return JSONResponse(snap)

    async def get_health(request):
        try:
            with db.conn() as c:
                last = db.last_event_at(c)
            ok = True
        except sqlite3.Error:
            last, ok = None, False
        return JSONResponse({"status": "ok" if ok else "degraded", "db_ok": ok, "eta_source": eta_status(),
                             "tiers_assumed": True, "last_event_at": last})

    def eta_status():
        return "straightline" if eta.FAULTS["matrix_off"] or not eta.load() else "precomputed"

    async def post_fault(request):
        data = await body(request)
        for name, on in data.items():
            eta.set_fault(name, on)
        status = {"eta_source": eta_status()}
        hubs.operator.publish("system.status", status)
        return JSONResponse(dict(status, faults=eta.FAULTS))

    async def post_reset(request):
        data = await body(request)
        ambulances = [contracts.validate_ambulance(a) for a in data.get("ambulances", seed.ambulances())]
        db.reset_all(ambulances)
        prealerts.clear()
        hubs.operator.publish("snapshot", dict(snapshot(), epoch=hubs.operator.epoch))
        return JSONResponse({"reset": True, "ambulances": len(ambulances)})

    async def ws_operator(ws):
        await hubs.operator.serve(ws, snapshot, {"eta_source": eta_status(), "tiers_assumed": True})

    async def ws_hospital(ws):
        hospital_id = ws.path_params["hospital_id"]
        if ws.query_params.get("token") != hospital_token(hospital_id):
            await ws.close(code=1008)
            return
        await hubs.hospital(hospital_id).serve(ws, lambda: {"prealerts": list(prealerts.get(hospital_id, {}).values())}, {"hospital_id": hospital_id})

    async def on_conflict(request, exc):
        return JSONResponse(dict(error=exc.code, **(exc.detail or {})), status_code=409)

    async def on_not_found(request, exc):
        return JSONResponse({"error": "not_found"}, status_code=404)

    async def on_invalid(request, exc):
        return JSONResponse({"error": str(exc)}, status_code=422)

    async def on_db(request, exc):
        return JSONResponse({"error": "database_unavailable"}, status_code=503, headers={"Retry-After": "5"})

    app.add_exception_handler(incidents.Conflict, on_conflict)
    app.add_exception_handler(incidents.NotFound, on_not_found)
    app.add_exception_handler(ValueError, on_invalid)
    app.add_exception_handler(sqlite3.OperationalError, on_db)

    app.router.add_route("/t3/events", post_event, methods=["POST"])
    app.router.add_route("/t3/incidents", post_incident, methods=["POST"])
    app.router.add_route("/t3/incidents", get_incidents, methods=["GET"])
    app.router.add_route("/t3/incidents/{incident_id}", get_incident, methods=["GET"])
    for name in ("confirm", "reject"):
        app.router.add_route("/t3/incidents/{incident_id}/" + name, post_action, methods=["POST"])
    app.router.add_route("/t3/incidents/{incident_id}/assignment/accept", post_action, methods=["POST"])
    app.router.add_route("/t3/incidents/{incident_id}/assignment/override", post_override, methods=["POST"])
    app.router.add_route("/t3/incidents/{incident_id}/advance", post_action, methods=["POST"])
    app.router.add_route("/t3/snapshot", get_snapshot, methods=["GET"])
    app.router.add_route("/t3/health", get_health, methods=["GET"])
    app.router.add_websocket_route("/ws/t3", ws_operator)
    app.router.add_websocket_route("/ws/t3/hospital/{hospital_id}", ws_hospital)
    app.router.add_route("/t3/ui-config", get_ui_config, methods=["GET"])
    app.router.add_route("/t3/incidents/{incident_id}/proposal", get_proposal, methods=["GET"])
    app.router.add_route("/t3/route", get_route, methods=["GET"])
    app.mount("/t3/ui", StaticFiles(directory=os.path.join(HERE, "static"), html=True), name="ui")
    if demo:
        app.router.add_route("/t3/demo/tokens", get_tokens, methods=["GET"])
        app.router.add_route("/t3/demo/case/{n}", post_case, methods=["POST"])
        app.router.add_route("/t3/demo/reset", post_reset, methods=["POST"])
        app.router.add_route("/t3/demo/fault", post_fault, methods=["POST"])
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=PORT)
