from tracker import iou

V_MOVE = 0.3 / 25
V_STOP = 0.05 / 25
DWELL = 1.5
MIN_HITS = 15
IMPACT_IOU = 0.03


def mean_speed(track, a, b):
    vals = [track.speed(f) for f in range(a, b + 1)]
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if len(vals) >= (b - a) // 2 else None


def stopped(track, frame, n):
    v = mean_speed(track, frame - n + 1, frame)
    return v is not None and v <= V_STOP


class Rules:
    def __init__(self, fps):
        self.fps = fps
        self.fired = set()
        self.overlaps = {}

    def sudden_stop(self, frame, active):
        out = []
        for t in active:
            if t.id in self.fired or len(t.boxes) < MIN_HITS:
                continue
            before = mean_speed(t, frame - 25, frame - 10)
            if before is not None and before >= V_MOVE and stopped(t, frame, 10):
                self.fired.add(t.id)
                out.append({"rule": "sudden_stop", "frame": frame, "impact_frame": frame - 10, "tracks": [t]})
        return out

    def overlap_then_stationary(self, frame, active):
        out = []
        dwell = int(DWELL * self.fps)
        for i, a in enumerate(active):
            for b in active[i + 1:]:
                key = (a.id, b.id)
                if key in self.fired:
                    continue
                if key not in self.overlaps and iou(a.boxes[frame], b.boxes[frame]) >= IMPACT_IOU:
                    moving = max(mean_speed(t, frame - 25, frame - 1) or 0 for t in (a, b))
                    if moving >= V_MOVE:
                        self.overlaps[key] = frame
                start = self.overlaps.get(key)
                if start is not None and frame - start >= dwell and stopped(a, frame, dwell) and stopped(b, frame, dwell):
                    self.fired.add(key)
                    out.append({"rule": "overlap_then_stationary", "frame": frame, "impact_frame": start, "tracks": [a, b]})
        return out

    def step(self, frame, active):
        return self.sudden_stop(frame, active) + self.overlap_then_stationary(frame, active)
