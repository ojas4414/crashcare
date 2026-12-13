import json
import os
import sys

import cv2
import numpy as np

W, H, FPS = 640, 360, 25
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "eval", "clips")


def background():
    img = np.full((H, W, 3), (95, 150, 95), np.uint8)
    cv2.rectangle(img, (0, 150), (W, 330), (90, 90, 90), -1)
    cv2.line(img, (0, 150), (W, 150), (230, 230, 230), 3)
    cv2.line(img, (0, 330), (W, 330), (230, 230, 230), 3)
    for x in range(0, W, 60):
        cv2.line(img, (x, 240), (x + 30, 240), (230, 230, 230), 2)
    return img


def draw_car(img, x, y, color):
    x, y = int(x), int(y)
    cv2.rectangle(img, (x, y), (x + 140, y + 40), color, -1)
    cv2.fillPoly(img, [np.array([(x + 30, y), (x + 50, y - 30), (x + 105, y - 30), (x + 125, y)])], color)
    cv2.fillPoly(img, [np.array([(x + 40, y - 3), (x + 55, y - 25), (x + 100, y - 25), (x + 115, y - 3)])], (200, 215, 225))
    for wx in (x + 30, x + 110):
        cv2.circle(img, (wx, y + 40), 15, (20, 20, 20), -1)
        cv2.circle(img, (wx, y + 40), 6, (160, 160, 160), -1)
    return [x, y - 30, x + 140, y + 55]


def positions(crash):
    cars = []
    cars.append(lambda t: (-150 + 5 * t, 285, (60, 160, 60)) if t < 200 else None)
    cars.append(lambda t: (-150 + 4 * (t - 200), 285, (160, 100, 40)) if t >= 200 else None)
    if crash:
        def a(t):
            return 3 * min(t, 90), 205, (200, 60, 40)

        def b(t):
            x = -400 + 6 * min(t, 92)
            return x, 205, (40, 40, 200)

        cars.extend([a, b])
    else:
        cars.append(lambda t: (-100 + 3 * t, 205, (200, 60, 40)) if t < 220 else None)
    return cars


def render(name, crash, frames=350):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    rng = np.random.default_rng(7)
    truth = []
    bg = background()
    for t in range(frames):
        img = bg.copy()
        boxes = []
        for car in positions(crash):
            p = car(t)
            if p is None or p[0] > W or p[0] < -140:
                continue
            boxes.append(draw_car(img, *p))
        noise = rng.normal(0, 3, img.shape)
        writer.write(np.clip(img + noise, 0, 255).astype(np.uint8))
        truth.append(boxes)
    writer.release()
    side = {"fps": FPS, "frames": frames, "impact_frame": 87 if crash else None, "boxes": truth}
    json.dump(side, open(os.path.join(OUT, name + ".truth.json"), "w"))
    print("wrote", path)


if __name__ == "__main__":
    render("synth_collision_01", True)
    render("synth_normal_01", False)
