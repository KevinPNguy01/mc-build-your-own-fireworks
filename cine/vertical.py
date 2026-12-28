"""A vertical (9:16) version of a shot list: each scene is framed afresh rather than cropped. The camera stays where it
is on its path but sees higher and less wide, turned to the part of the view worth keeping, with the horizon low. The
fireworks keep their times and distances but are laid out again, larger, up the tall sky: in frame, over the skyline
and off each other for as long as they burn.

Run: python cine/vertical.py <shots in.json> <shots out.json>
then preview.py --shots <shots out.json> as usual (it reads the "aspect" the list carries).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import song_cut  # noqa: E402
from preview import camera  # noqa: E402

WIDE, TALL = 16 / 9, 9 / 16
# scene: (how much more it sees up and down, where across the wide view it points, screen height of the horizon)
FRAMES = {"04_station": (1.45, 0.50, 0.72), "05_sunset": (1.5, 0.50, 0.62), "06_towers": (1.6, 0.25, 0.60),
          "07_stadium": (1.35, 0.50, 0.42), "08_aerial": (1.4, 0.50, 0.60), "09_crowd": (1.4, 0.50, 0.80),
          "10_odaiba": (1.5, 0.27, 0.74), "11_reach": (1.6, 0.50, None), "12_sumida": (1.45, 0.62, 0.68),
          "13_nijubashi": (1.5, 0.62, 0.74), "14_bay": (1.45, 0.52, 0.66), "16_tower": (1.35, 0.50, 0.70)}
# scene: how far down the screen its fireworks may reach, and what stands higher than that (left, right, top)
SKY = {"04_station": (0.55, [(0.70, 1.0, 0.41)]), "05_sunset": (0.60, []), "06_towers": (0.62, [(0.08, 0.36, 0.50)]),
       "07_stadium": (0.60, []), "08_aerial": (0.62, []), "09_crowd": (0.62, []), "10_odaiba": (0.50, []),
       "12_sumida": (0.58, [(0.0, 0.36, 0.55), (0.60, 0.78, 0.38)]), "13_nijubashi": (0.62, []), "14_bay": (0.55, [(0.62, 0.80, 0.50)])}
TOP = 0.055
DOCOMO = (-5798, -361, 32, 190)  # ahead as the aerial flight ends (make_wwy.DOCOMO): x, z, half-width, top


def unit(v):
    return v / np.linalg.norm(v)


def horizon(key):
    """Screen height of the horizon in a view."""
    f = unit(np.subtract(key["look"], key["p"]).astype(float))
    return 0.5 + f[1] / math.hypot(f[0], f[2]) / math.tan(math.radians(key["fov"]) / 2) / 2


def reframe(shot):
    more, across, level = FRAMES[shot["name"]]
    keys, was = shot["keys"], [horizon(k) for k in shot["keys"]]
    for key, h in zip(keys, was):
        p, f = np.array(key["p"], float), unit(np.subtract(key["look"], key["p"]).astype(float))
        far = float(np.linalg.norm(np.subtract(key["look"], key["p"])))
        th = math.tan(math.radians(key["fov"]) / 2)
        right = unit(np.array([-f[2], 0, f[0]]))
        d = f + right * (2 * across - 1) * th * WIDE
        th *= more
        if level is not None:  # (half of the shot's own tilt is kept)
            flat = unit(np.array([d[0], 0, d[2]]))
            d = flat + np.array([0, 1, 0]) * (level + (h - (min(was) + max(was)) / 2) * 0.5 - 0.5) * 2 * th
        key["look"] = [round(float(x), 2) for x in p + unit(d) * far]
        key["fov"] = round(math.degrees(2 * math.atan(th)), 3)


def look(keys, t):
    """The camera's place at t, and its axes: right, up, ahead (scaled so that 1 is the edge of a square frame)."""
    p, at, fov = camera(keys, t)
    f = unit(np.subtract(at, p).astype(float))
    r = unit(np.array([-f[2], 0, f[0]]))
    return np.array(p, float), r, np.cross(r, f), f, math.tan(math.radians(fov) / 2)


def seen(keys, t, at, aspect):
    """(across, down, distance ahead) of world points `at` in the picture at t."""
    p, r, up, f, th = look(keys, t)
    d = np.asarray(at, float) - p
    z = d @ f
    z = np.where(z > 1, z, np.nan)
    return 0.5 + d @ r / z / th / aspect / 2, 0.5 - d @ up / z / th / 2, z


def size(f):
    """A firework's full width and height in blocks."""
    if "file" not in f:
        return 2 * f["r"] * f["scale"], 2 * f["r"] * f["scale"]
    with open(os.path.join(HERE, f["file"])) as fh:
        m = json.load(fh)
    a = math.radians(f.get("yaw", 0))
    return (abs(math.cos(a)) * m["w"] + abs(math.sin(a)) * m.get("d", 1)) * f["scale"], m["h"] * f["scale"]


def resize(f, k):
    for key in ("scale", "star", "sink_max", "gravity"):
        if key in f:
            f[key] = round(f[key] * k, 4)


def arrange(shot, wide):
    """Lays a scene's fireworks out in the tall frame. `wide`: the scene's own (wide) camera."""
    keys, dur, fw = shot["keys"], shot["duration"], shot["fireworks"]
    limit, blocks = SKY[shot["name"]]
    free = [f for f in fw if f["use"] not in ("pass", "embers")]
    old = {id(f): [float(x) for x in seen(wide, max(0, f["t"]) + 0.6, f["at"], WIDE)] for f in fw}
    us, vs = [old[id(f)][0] for f in free], [old[id(f)][1] for f in free]
    grid = np.array([(u, v) for u in np.arange(0.10, 0.905, 0.025) for v in np.arange(0.08, 0.62, 0.02)])
    items = []
    for f in fw:
        t = max(0, f["t"]) + 0.6
        u, v, z = old[id(f)]
        p, r, up, ahead, th = look(keys, t)
        wth = look(wide, t)[4]
        place = lambda q: p + z * (ahead + (2 * q[..., :1] - 1) * th * TALL * r + (1 - 2 * q[..., 1:]) * th * up)
        if f not in free:  # what the camera flies through: the same way off its course, a little nearer the middle
            f["at"] = [round(float(x), 1) for x in place(np.array([0.5 + (u - 0.5) * 0.8, 0.12 + v]))]
            resize(f, 1.1)
            continue
        w, h = size(f)
        shape = "file" in f
        share = max(w, h) / (2 * z * wth * WIDE)  # of the wide frame's width
        want = min(0.50, max(0.33, share * 2.3)) if shape else min(0.72, share * 1.75)
        if shape and w > 2.2 * h:
            want = min(0.62, want * 1.3)
        k = want * 2 * z * th * TALL / max(w, h)
        resize(f, k)
        f["climb"] = round(f.get("climb", 140) * 1.9)
        aim = ((0.22 + 0.56 * (u - min(us)) / max(1e-6, max(us) - min(us))),
               0.15 + (limit - 0.27) * (v - min(vs)) / max(1e-6, max(vs) - min(vs)))
        at = place(grid)
        times = np.arange(max(0, f["t"]) + 0.4, min(dur, f["t"] + (4.2 if shape else 3.4)), 0.3)
        if not len(times):
            times = np.array([dur - 0.01])
        track = {}
        for s in times:
            a, b, zz = seen(keys, s, at, TALL)
            grown = 0.92 if shape else 0.95
            track[round((s - 0.4) / 0.3)] = (a, b, grown * w * k / zz / look(keys, s)[4] / TALL / 4, grown * h * k / zz / look(keys, s)[4] / 4)
        behind = np.zeros(len(grid))  # hidden by the Docomo tower, or stuck on it
        if shot["name"] == "08_aerial" and shape:
            for s in times:
                a, b, hu, hv = track[round((s - 0.4) / 0.3)]
                for y in range(-40, DOCOMO[3] + 1, 23):
                    c, d, zz = seen(keys, s, np.array([[DOCOMO[0], y, DOCOMO[1]]], float), TALL)
                    wide_ = DOCOMO[2] / zz[0] / look(keys, s)[4] / TALL / 2
                    behind += np.nan_to_num((np.abs(a - c[0]) < hu + wide_) & (np.abs(b - d[0]) < hv)) * 0.6 / len(times)
        cost = behind + np.hypot(grid[:, 0] - aim[0], (grid[:, 1] - aim[1]) * 1.2) * 1.0
        for a, b, hu, hv in track.values():
            slack = 0.0 if shape else 0.35  # a round shell may lose a little over the edge
            out = np.maximum(0, 0.03 - (a - hu * (1 - slack))) + np.maximum(0, a + hu * (1 - slack) - 0.97)
            out += np.maximum(0, TOP - (b - hv * (1 - slack))) * 1.5 + np.maximum(0, b + hv * (1 - slack) - limit) * 1.5
            for x0, x1, top in blocks:
                over = np.clip(np.minimum(a + hu, x1) - np.maximum(a - hu, x0), 0, None)
                out += np.minimum(over, np.maximum(0, b + hv * (1 - slack) - top)) * 1.5
            cost += np.nan_to_num(out, nan=9.0) * (30 if shape else 12) / len(track)
        items.append(dict(f=f, at=at, track=track, cost=cost, shape=shape, pick=int(np.argmin(cost))))
    for sweep in range(6):
        for one in sorted(items, key=lambda o: (not o["shape"], o["f"]["t"])):
            cost = one["cost"].copy()
            for two in items:
                if two is one or (sweep == 0 and two["shape"] < one["shape"]):
                    continue
                weight = 14 if one["shape"] and two["shape"] else 2.5 if one["shape"] or two["shape"] else 1.6
                for s in one["track"].keys() & two["track"].keys():
                    a, b, hu, hv = one["track"][s]
                    c, d, gu, gv = (x[two["pick"]] for x in two["track"][s])
                    over = np.clip(np.minimum(a + hu, c + gu) - np.maximum(a - hu, c - gu), 0, None) * np.clip(
                        np.minimum(b + hv, d + gv) - np.maximum(b - hv, d - gv), 0, None)
                    cost += np.nan_to_num(over / (4 * np.minimum(hu * hv, gu * gv))) * weight / len(one["track"])
            one["pick"] = int(np.argmin(cost))
            one["left"] = float(cost[one["pick"]])
    for one in items:
        one["f"]["at"] = [round(float(x), 1) for x in one["at"][one["pick"]]]
    print(f"{shot['name']}: worst " + ", ".join(f"{fw.index(o['f']) + 1} ({o['left']:.1f})" for o in sorted(items, key=lambda o: -o["left"])[:3]))


def close_up(shot, wide):
    """11_reach: the planet stays where it is, the comets round it draw in."""
    for f in shot["fireworks"]:
        t = max(0, f["t"]) + 0.6
        u, v, z = (float(x) for x in seen(wide, t, f["at"], WIDE))
        if f["use"] == "comet":
            p, r, up, ahead, th = look(shot["keys"], t)
            f["at"] = [round(float(x), 1) for x in p + z * (ahead + (u - 0.5) * 1.6 * th * TALL * r + (0.5 - v) * 1.5 * th * up)]
            resize(f, 0.85)


def year(shot, start):
    """The ending: 2027 in one row over Tokyo Tower, the coloured shells behind and round it."""
    song_cut.SHAPE = TALL
    song_cut.YEAR_AT, song_cut.YEAR_ACROSS, song_cut.YEAR_HIGH = (song_cut.YEAR_AT[0], 0.215), (0.158, 0.386, 0.614, 0.842), 0.162
    song_cut.BEHIND = [(n, u, 0.07 + (v - 0.12) * 1.45, r * 1.95, c) for n, u, v, r, c in song_cut.BEHIND]
    song_cut.year(shot, start, shot["duration"])
    for f in shot["fireworks"]:
        f["t"] = round(f["t"] - song_cut.LEAD, 3)
        f["climb"] = 270


def main():
    with open(sys.argv[1]) as fh:
        root = json.load(fh)
    root["aspect"] = TALL
    start = 0.0
    for shot in root["shots"]:
        wide = json.loads(json.dumps(shot["keys"]))
        reframe(shot)
        if shot["name"] == "16_tower":
            year(shot, start)
        elif shot["name"] == "11_reach":
            close_up(shot, wide)
        else:
            arrange(shot, wide)
        start += shot["duration"]
    with open(sys.argv[2], "w") as fh:
        json.dump(root, fh, indent=1)


if __name__ == "__main__":
    main()
