"""Shot lists for the thumbnails: 2027 wide open and at its brightest, colourful bursts a little past their best behind it.

Run: python cine/thumbs.py, then film cine/thumb_vertical.json and cine/thumb_wide.json, or their _small (smaller numbers) and _shapes
(smaller numbers, shaped fireworks on both sides of the tower) versions (cine/render_all.sh, ONLY=thumb) and pick a
frame at about 5.2 s. Places are given in the picture: across from -1 (left) to 1, and down from 0 (top) to 1.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TALL = 107.5  # blocks a digit is tall at scale 1, wide open
R, M, P, V, B, C, G, L, W = "#F2505A", "#E060D0", "#F07FB8", "#9A7BFF", "#4F8CFF", "#6AD6F2", "#5FE3A1", "#A8E85A", "#F4F2FF"


class Camera:
    def __init__(self, p, look, fov, aspect):
        self.p, self.look, self.fov, self.aspect = p, look, fov, aspect
        f = np.subtract(look, p); self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0]); self.r = r / np.linalg.norm(r)
        self.u, self.t = np.cross(self.r, self.f), math.tan(math.radians(fov / 2))

    def at(self, x, y, depth):
        """The spot that shows at (x, y), so many blocks into the picture."""
        q = self.p + depth * (self.f + self.r * x * self.t * self.aspect + self.u * (1 - 2 * y) * self.t)
        return [round(float(c), 1) for c in q]


# the bodies of these are several stars deep, which adds up to white: how much of their light to keep, and how
# much stronger the colour gets (the fox turns red above 1)
DIM = {"phoenix": (0.62, 1.15), "kitsune": (0.7, 0.94), "koi": (0.45, 1.25), "dragon": (0.65, 1.25)}


def deeper(colour, keep, power):
    """Darker and a little stronger, so that it comes out as the colour of the model once the stars pile up."""
    if keep == 1: return colour
    c = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    top = max(c)
    return "#" + "".join(f"{round(255 * keep * top * (v / top) ** power):02X}" for v in c)


OPENS = 0.82  # a shape opens to this much of its scale
SEEN = "D:/tokyo-mc-data/cinegame/thumb_shapes"  # shapes with only the stars that face the camera


def facing(cam, name, model, x, y, s, turned):
    """The stars seen from the camera only: a shape is a hollow shell, and its far side (the other eye) shows through the
    near one. Writes them to SEEN; returns the file, and how far the middle of the shape moved (across, up, into the picture)."""
    pts = np.array(model["points"], float)
    way, k, depth = -1 if turned else 1, OPENS * s, 800
    mid = pts[:, :3].mean(0)
    q = (pts[:, :3] - mid) * (way, 1, way) * k  # across, up and away from the camera, in blocks
    if name == "koi":  # seen a little from the front, its other eye looks round the head: the colour beside it instead
        ink = np.isin(pts[:, 3], [i for i, c in enumerate(model["colors"]) if c == "#100C10"])
        eye = (q[:, 2] > 0) & (pts[:, 0] < 184) & (pts[:, 0] > 160) & (pts[:, 1] > 36)
        for i in np.flatnonzero(eye & ink):
            d = ((pts[:, :3] - pts[i, :3]) ** 2).sum(1) + 1e9 * ink
            pts[i, 3] = pts[np.argmin(d), 3]
    far = depth + q[:, 2]
    u, v = (x * cam.t * cam.aspect * depth + q[:, 0]) / far * depth / k, ((1 - 2 * y) * cam.t * depth + q[:, 1]) / far * depth / k
    a, b = np.rint(u - u.min()).astype(int) + 2, np.rint(v - v.min()).astype(int) + 2
    front = np.full((a.max() + 3, b.max() + 3), np.inf)  # how near the nearest star is, a star covering its neighbours too
    for i in (-1, 0, 1):
        for j in (-1, 0, 1): np.minimum.at(front, (a + i, b + j), q[:, 2])
    keep = q[:, 2] <= front[a, b] + 5 * k
    os.makedirs(SEEN, exist_ok=True)
    file = f"{SEEN}/{name}_{'up' if cam.aspect < 1 else 'side'}.json"
    with open(file, "w", encoding="utf-8") as fh: json.dump({**model, "points": pts[keep].astype(int).tolist()}, fh)
    print(f"  {name}: {keep.sum()} of {len(pts)} stars face the camera")
    return file, q[keep].mean(0)


def shot(cam, digits_y, digits_h, half, star, gold, seven, bursts, rd, ss, shapes=()):
    """seven: the 7 comes out a little small and off its place in the wide one: how much larger, and moved across and down.
    shapes: (name, across, down, how wide in picture widths, turned to look the other way)."""
    fire, depth = [], 800
    scale = digits_h * 2 * cam.t * depth / TALL
    for i, d in enumerate("2027"):
        big, dx, dy = seven if d == "7" else (1, 0, 0)
        at = cam.at(half * (i - 1.5) / 1.5 + dx, digits_y + dy, depth)
        yaw = math.degrees(math.atan2(at[0] - cam.p[0], at[2] - cam.p[2]))
        # yaw and roll turn it square to the picture; every star of the model, so the strokes are solid
        fire.append({"use": "figure", "t": 1.2, "shape": "image", "file": f"shapes/digit_{d}.json", "at": at, "scale": round(scale * big, 4),
                     "yaw": round(yaw, 2), "roll": round(-math.degrees(math.asin(cam.f[1])), 2), "cells": 230, "star": round(star * scale, 3),
                     "colors": gold, "life": 24, "dissolve_at": 0.7, "climb": 270})
    for name, x, y, wide, turned in shapes:
        with open(os.path.join(HERE, "shapes", name + ".json"), encoding="utf-8") as fh: model = json.load(fh)
        s, at = wide * 2 * cam.t * cam.aspect * depth / model["w"], cam.at(x, y, depth)  # (they open to about 0.82 of that)
        yaw, tilt = math.degrees(math.atan2(at[0] - cam.p[0], at[2] - cam.p[2])), math.degrees(math.asin(cam.f[1]))
        file = f"shapes/{name}.json"
        if name in DIM:  # (the peacock and the butterfly are flat enough)
            file, (across, up, away) = facing(cam, name, model, x, y, s, turned)
            at = [round(float(c), 1) for c in at + cam.r * across + cam.u * up + cam.f * away]
        fire.append({"use": "figure", "t": 1.2, "shape": "image", "file": file, "at": at, "scale": round(s, 4),
                     "yaw": round(yaw + 180 * turned, 2), "roll": round(tilt if turned else -tilt, 2), "cells": 230 if name in DIM else 170, "star": round({"kitsune": 1.0, "peacock": 0.62, "butterfly": 0.62}.get(name, 0.8) * s, 3),
                     "colors": [deeper(c, *DIM.get(name, (1, 1))) for c in model["colors"]], "life": 24, "dissolve_at": 0.7, "climb": 270})
    for x, y, size, t, *colors in bursts:  # size: how wide it opens, in picture heights
        s = size * 2 * cam.t * 1250 / 250
        fire.append({"use": "chrys", "t": t, "at": cam.at(x, y, 1250), "r": 120, "scale": round(s, 3), "colors": colors, "life": 4.4,
                     "sink_max": round(0.3 * s, 4), "gravity": round(3.75 * s, 3), "climb": 270})
    key = {"p": list(cam.p), "look": [round(float(c), 2) for c in np.add(cam.p, cam.f * 500)], "fov": cam.fov}
    return {"name": "thumb", "duration": 5.5, "time": 110300, "max_px": 14, "min_px": 3.4, "stills": [], "keys": [{"t": 0.0, **key}, {"t": 5.5, **key}],
            "fireworks": fire, "rd_max": rd, "supersample": ss, "proxy_beyond": 1100}


def save(name, like, aspect, one):
    with open(os.path.join(HERE, like), encoding="utf-8") as fh: root = json.load(fh)
    root.pop("music_fade", None)
    for d in root["dress"]:
        if {"16_tower", "19_finale"} & set(d.get("shots", [])): d["shots"] = d["shots"] + ["thumb"]
    root["aspect"], root["shots"] = aspect, [one]
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh: json.dump(root, fh)
    print(name, len(one["fireworks"]), "fireworks")


UP = Camera((-1969, 72, 1995), (-1969, 208, 2495), 60.8, 9 / 16)
UP_GOLD = ["#FFD070", "#F2AC36", "#E4761E"]
UP_BURSTS = [
    (-0.82, 0.07, .25, 3.1, G), (-0.02, 0.10, .31, 3.0, B, C), (0.80, 0.06, .26, 3.3, V, P),
    (-1.02, 0.27, .24, 3.5, C, B), (-0.40, 0.22, .25, 3.6, M, V), (0.44, 0.24, .26, 3.4, V, B), (1.00, 0.27, .25, 3.2, R, P),
    (-0.70, 0.41, .27, 3.2, R, P), (0.00, 0.38, .20, 3.7, B, C), (0.70, 0.40, .28, 3.5, M, P),
    (-0.58, 0.58, .17, 3.8, L, G), (0.60, 0.57, .18, 3.7, C, W), (-1.05, 0.54, .19, 3.4, V), (1.05, 0.53, .17, 3.6, G)]
save("thumb_vertical.json", "song_vertical.json", 9 / 16, shot(UP, 0.29, 0.155, 0.69, 1.5, UP_GOLD, (1.01, 0, -0.004), UP_BURSTS, 40, 2))
SIDE = Camera((-1969, 72, 1975), (-1969, 246, 2475), 58, 16 / 9)
SIDE_GOLD = ["#FFC44E", "#F29E22", "#E26212"]
SIDE_BURSTS = [
    (-0.90, 0.10, .52, 3.1, G, C), (-0.46, 0.06, .52, 3.5, V, B), (0.00, 0.10, .60, 3.0, B, C), (0.46, 0.05, .52, 3.6, R, P), (0.90, 0.10, .52, 3.2, C, B),
    (-1.00, 0.50, .50, 3.5, M, P), (-0.62, 0.42, .52, 3.2, R, P), (-0.24, 0.46, .44, 3.7, V, B), (0.22, 0.44, .46, 3.4, M, V),
    (0.62, 0.42, .52, 3.1, B, C), (1.00, 0.50, .50, 3.6, V, P), (-0.46, 0.68, .30, 3.8, C, W), (0.40, 0.67, .30, 3.7, G, L), (0.76, 0.72, .30, 3.4, P, R),
    (-0.80, 0.73, .30, 3.6, B, V)]
save("thumb_wide.json", "song_wide.json", 16 / 9, shot(SIDE, 0.305, 0.41, 0.66, 1.15, SIDE_GOLD, (1.05, 0.03, -0.028), SIDE_BURSTS, 40, 2))

# smaller numbers: more of the show and the tower around them
save("thumb_vertical_small.json", "song_vertical.json", 9 / 16, shot(UP, 0.28, 0.125, 0.557, 1.5, UP_GOLD, (1.01, 0, -0.003), UP_BURSTS, 40, 2))
save("thumb_wide_small.json", "song_wide.json", 16 / 9, shot(SIDE, 0.285, 0.32, 0.515, 1.15, SIDE_GOLD, (1.05, 0.023, -0.022), SIDE_BURSTS, 40, 2))

# shaped fireworks on both sides of the tower, looking at it; the bursts keep to the sky behind the numbers and the gaps
save("thumb_vertical_shapes.json", "song_vertical.json", 9 / 16, shot(UP, 0.17, 0.12, 0.535, 1.5, UP_GOLD, (1.01, 0, -0.003), [
    (-0.86, 0.05, .22, 3.1, G), (-0.30, 0.06, .22, 3.4, V, B), (0.30, 0.05, .22, 3.0, B, C), (0.86, 0.06, .22, 3.3, M, P),
    (-0.95, 0.24, .20, 3.5, C, B), (0.00, 0.26, .20, 3.6, V, M), (0.95, 0.24, .20, 3.2, R, P)], 40, 2, [
    ("phoenix", -0.52, 0.37, 0.46, 0), ("kitsune", 0.52, 0.375, 0.46, 0), ("dragon", -0.53, 0.575, 0.45, 0), ("koi", 0.49, 0.575, 0.43, 1)]))
save("thumb_wide_shapes.json", "song_wide.json", 16 / 9, shot(SIDE, 0.20, 0.25, 0.42, 1.15, SIDE_GOLD, (1.05, 0.019, -0.017), [
    (-0.86, 0.12, .42, 3.1, G, C), (-0.42, 0.08, .42, 3.5, V, B), (0.00, 0.12, .46, 3.0, B, C), (0.42, 0.08, .42, 3.6, M, P), (0.86, 0.12, .42, 3.2, R, P),
    (-0.98, 0.76, .26, 3.7, V, P), (0.98, 0.76, .26, 3.6, B, C)], 40, 2, [
    ("phoenix", -0.72, 0.53, 0.27, 0), ("dragon", -0.35, 0.74, 0.27, 0), ("koi", 0.33, 0.74, 0.245, 1), ("kitsune", 0.71, 0.53, 0.28, 0),
    ("peacock", -0.24, 0.475, 0.19, 0), ("butterfly", 0.245, 0.48, 0.18, 0)]))
