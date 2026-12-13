import numpy as np
from scipy.optimize import linear_sum_assignment


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


class Track:
    def __init__(self, tid, box, cls, conf, frame):
        self.id = tid
        self.cls = cls
        self.boxes = {frame: box}
        self.confs = [conf]
        self.last = frame
        self.speeds = {}

    def update(self, box, conf, frame):
        self.boxes[frame] = box
        self.confs.append(conf)
        self.last = frame

    def center(self, frame):
        b = self.boxes[frame]
        return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2

    def speed(self, frame, k=5):
        if frame in self.speeds:
            return self.speeds[frame]
        if frame not in self.boxes or frame - k not in self.boxes:
            return None
        (x1, y1), (x2, y2) = self.center(frame - k), self.center(frame)
        b = self.boxes[frame]
        v = (((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 / k) / max(1, b[2] - b[0])
        self.speeds[frame] = v
        return v


class Tracker:
    def __init__(self, min_iou=0.2, max_age=10):
        self.min_iou = min_iou
        self.max_age = max_age
        self.tracks = []
        self.next_id = 1

    def step(self, frame, dets):
        live = [t for t in self.tracks if frame - t.last <= self.max_age]
        matched = set()
        if live and dets:
            cost = np.array([[1 - iou(t.boxes[t.last], d[0]) for d in dets] for t in live])
            for r, c in zip(*linear_sum_assignment(cost)):
                if 1 - cost[r, c] >= self.min_iou:
                    live[r].update(dets[c][0], dets[c][2], frame)
                    matched.add(c)
        for c, d in enumerate(dets):
            if c not in matched:
                self.tracks.append(Track(self.next_id, d[0], d[1], d[2], frame))
                self.next_id += 1
        return [t for t in self.tracks if t.last == frame]
