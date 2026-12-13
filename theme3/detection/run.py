import argparse
import datetime
import json
import os
import time

import cv2

from rules import Rules
from tracker import Tracker

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
VEHICLES = {"car", "motorcycle", "bus", "truck", "bicycle"}
START = datetime.datetime(2026, 12, 13, 10, 0, 0)
RULE_WEIGHT = {"sudden_stop": 0.5, "overlap_then_stationary": 0.8}
CAMERA = {"camera_id": "synthetic-cam-01", "lat": 17.3457, "lon": 78.5522}


def stamp(seconds):
    return (START + datetime.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def yolo_detector(weights):
    from ultralytics import YOLO
    model = YOLO(weights)

    def detect(frame, index):
        out = []
        for box in model(frame, verbose=False, device="cpu")[0].boxes:
            name = model.names[int(box.cls)]
            if name in VEHICLES:
                out.append(([float(v) for v in box.xyxy[0]], name, float(box.conf)))
        return out

    return detect


def truth_detector(path):
    truth = json.load(open(path))

    def detect(frame, index):
        return [(b, "car", 1.0) for b in truth["boxes"][index]]

    return detect


def to_event(hit, clip, fps, spent, detector):
    tracks = hit["tracks"]
    conf = sum(sum(t.confs) / len(t.confs) for t in tracks) / len(tracks)
    ts = hit["frame"] / fps
    return {
        "schema_version": 1,
        "event_id": "%s-%s-%06d" % (CAMERA["camera_id"], os.path.splitext(os.path.basename(clip))[0], hit["frame"]),
        "camera_id": CAMERA["camera_id"],
        "rule": hit["rule"],
        "ts": stamp(ts),
        "detected_at": stamp(ts + spent),
        "lat": CAMERA["lat"],
        "lon": CAMERA["lon"],
        "point_id": None,
        "confidence": round(RULE_WEIGHT[hit["rule"]] * conf, 2),
        "severity_hint": "P2" if len(tracks) > 1 else "UNKNOWN",
        "snapshot_ref": None,
        "clip_ref": clip,
        "source_clip": clip,
        "replayed": True,
        "synthetic": detector == "ground_truth_boxes",
        "detector": detector,
        "impact_ts": stamp(hit["impact_frame"] / fps),
        "vehicle_types": sorted(t.cls for t in tracks),
    }


def merge(hits):
    kept = []
    for h in sorted(hits, key=lambda h: h["frame"]):
        if kept and h["frame"] - kept[-1]["frame"] < 250:
            if h["rule"] == "overlap_then_stationary" and kept[-1]["rule"] != h["rule"]:
                kept[-1] = h
            continue
        kept.append(h)
    return kept


def process(clip, detect, detector):
    cap = cv2.VideoCapture(os.path.join(ROOT, clip))
    fps = cap.get(cv2.CAP_PROP_FPS)
    tracker, rules = Tracker(), Rules(fps)
    hits, spent, index, ndet = [], {}, 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t0 = time.time()
        dets = detect(frame, index)
        ndet += len(dets)
        for h in rules.step(index, tracker.step(index, dets)):
            hits.append(h)
            spent[h["frame"]] = time.time() - t0
        index += 1
    cap.release()
    events = [to_event(h, clip, fps, spent[h["frame"]], detector) for h in merge(hits)]
    print("%s: %d frames, %d vehicle detections, %d raw rule hits, %d events" % (clip, index, ndet, len(hits), len(events)))
    return events


def main():
    p = argparse.ArgumentParser()
    p.add_argument("clips", nargs="+")
    p.add_argument("--weights", default=os.path.join(HERE, "yolo26n.pt"))
    p.add_argument("--truth-boxes", action="store_true")
    p.add_argument("--out", default=os.path.join(ROOT, "theme3", "data", "events"))
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    detector = "ground_truth_boxes" if a.truth_boxes else "yolo26n"
    yolo = None if a.truth_boxes else yolo_detector(a.weights)
    for clip in a.clips:
        detect = truth_detector(os.path.join(ROOT, clip.replace(".mp4", ".truth.json"))) if a.truth_boxes else yolo
        events = process(clip, detect, detector)
        name = os.path.splitext(os.path.basename(clip))[0] + (".truthboxes" if a.truth_boxes else "") + ".json"
        json.dump(events, open(os.path.join(a.out, name), "w"), indent=2)
        for e in events:
            print("  ", e["rule"], e["ts"], "impact", e["impact_ts"], e["severity_hint"], e["confidence"], e["vehicle_types"])


main()
