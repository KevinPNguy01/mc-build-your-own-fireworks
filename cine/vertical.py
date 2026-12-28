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
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import song_cut  # noqa: E402
from song_cut import CYAN, GOLD, LIME, MAGENTA, MINT, PINK, RED, VIOLET, WHITE  # noqa: E402
from preview import camera  # noqa: E402

WIDE, TALL = 16 / 9, 9 / 16
# scene: (how much more it sees up and down, where across the wide view it points, screen height of the horizon)
FRAMES = {"04_station": (1.45, 0.50, 0.72), "05_sunset": (1.5, 0.50, 0.62), "06_towers": (1.6, 0.25, 0.60),
          "07_stadium": (1.35, 0.50, 0.42), "08_aerial": (1.4, 0.50, 0.60), "09_crowd": (1.4, 0.50, 0.80),
          "10_odaiba": (1.5, 0.27, 0.74), "11_reach": (1.6, 0.50, None), "12_sumida": (1.45, 0.62, 0.68),
          "13_nijubashi": (1.5, 0.62, 0.74), "14_bay": (1.45, 0.52, 0.66), "16_tower": (1.35, 0.50, 0.70)}
# scene: how far down the screen its fireworks may reach, and what stands higher than that (left, right, top)
SKY = {"04_station": (0.55, [(0.0, 0.32, 0.38), (0.70, 1.0, 0.40)]), "05_sunset": (0.60, []), "06_towers": (0.62, [(0.08, 0.36, 0.50)]),
       "07_stadium": (0.60, []), "08_aerial": (0.62, []), "09_crowd": (0.62, []), "10_odaiba": (0.50, []),
       "12_sumida": (0.58, [(0.0, 0.36, 0.55), (0.60, 0.78, 0.38)]), "13_nijubashi": (0.62, []), "14_bay": (0.55, [(0.62, 0.80, 0.50)])}
# scene: what its camera does on top of the film's own move, only where that is next to none: where it is at the start and at the
# end against there, in blocks (right, up, ahead), and how far off what it keeps turning to is (None: it does not turn).
# Gentle, a block or three a second: five times that was too strong for the user, as was adding to scenes that did move.
MOVES = {"04_station": ((-4, 0, 0), (4, 8, 0), None), "09_crowd": ((-4, 0, -2), (4, 5, 6), None), "10_odaiba": ((5, 0, 0), (-4, 4, 0), 170),
         "11_reach": ((-7, -5, 0), (7, 0, 0), 131), "13_nijubashi": ((-4, 0, -2), (4, 5, 2), None)}
# scene: big shells far behind the rest, running off the picture's edges so that the sky is full: (half beats after the scene
# starts, where on screen (roughly: arrange() moves them along the edges to where the sky is empty), radius in frame widths, colours)
FILL = {"05_sunset": [(18, 0.02, 0.32, 0.40, [GOLD, WHITE]), (24, 0.98, 0.18, 0.42, [VIOLET, CYAN])],
        "06_towers": [(4, 0.96, 0.32, 0.40, [MAGENTA, PINK]), (13, 0.03, 0.14, 0.42, [GOLD, RED]), (21, 0.95, 0.08, 0.38, [CYAN, WHITE])],
        "07_stadium": [(5, 0.26, 0.12, 0.42, [CYAN, WHITE]), (13, 0.98, 0.36, 0.38, [MINT, LIME]), (22, 0.50, 0.03, 0.40, [RED, GOLD])],
        "09_crowd": [(11, 0.02, 0.10, 0.38, [CYAN, WHITE]), (18, 0.98, 0.33, 0.36, [GOLD, RED])],
        "10_odaiba": [(3, 0.02, 0.08, 0.42, [GOLD, WHITE]), (8, 0.98, 0.36, 0.38, [MAGENTA, PINK])],
        "12_sumida": [(6, 0.97, 0.10, 0.38, [VIOLET, WHITE]), (14, 0.02, 0.36, 0.36, [CYAN, MINT])],
        "13_nijubashi": [(4, 0.97, 0.08, 0.42, [GOLD, WHITE]), (12, 0.02, 0.38, 0.38, [VIOLET, PINK])],
        "14_bay": [(5, 0.02, 0.12, 0.42, [CYAN, WHITE]), (14, 0.98, 0.32, 0.40, [MAGENTA, PINK]), (24, 0.05, 0.08, 0.40, [GOLD, RED])]}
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


def move(shot):
    """Adds the scene's MOVES to its keys."""
    if shot["name"] not in MOVES:
        return
    a, b, turns = MOVES[shot["name"]]
    keys = shot["keys"]
    for key in keys:
        p, f = np.array(key["p"], float), np.subtract(key["look"], key["p"]).astype(float)
        far = float(np.linalg.norm(f))
        f /= far
        flat = unit(np.array([f[0], 0, f[2]]))
        k = key["t"] / keys[-1]["t"]
        by = [x + (y - x) * k for x, y in zip(a, b)]
        go = by[0] * np.array([-flat[2], 0, flat[0]]) + np.array([0, by[1], 0]) + by[2] * flat
        if turns:
            f = unit(f * turns - go)
        key["p"] = [round(float(x), 2) for x in p + go]
        key["look"] = [round(float(x), 2) for x in p + go + f * far]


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


def burns(f, shells):
    """(how much of its size it has s seconds after it bursts, how long it can be seen), as filmed: see STAR_V in preview.py."""
    d = {**shells[f["use"]], **f}
    if d.get("coast"):
        full = math.log(1 + d["coast"] * d["coast_ticks"])
        share = lambda s: math.log((max(2, 20 * s) - 0.5 + 1 / d["coast"]) / (1.5 + 1 / d["coast"])) / full
    else:
        share = lambda s: 1 - d["drag"] ** (20 * s)
    return share, d["dissolve_at"] * d["life"] + 1.5 if d.get("dissolve_at") else d["life"] * 1.15


def extent(f, shells, keys):
    """How far its middle lies right of and above `at`, and its width and height, in blocks, from its very sparks (tilt and all)."""
    from preview import Burst
    _, right, up, _, _ = look(keys, max(0, f["t"]) + 1.5)
    stars = Burst(f, shells, keys, 1, 1e9).stars[:, :3]
    x, y = stars @ right, stars @ up
    return (x.min() + x.max()) / 2, (y.min() + y.max()) / 2, np.ptp(x), np.ptp(y)


# How hard fireworks that burn together push each other apart, by how far apart their middles are on screen (it falls to a third
# every APART frame widths): two shapes, a shape and a shell, two shells. Without it they only kept off each other, and gathered
# where the film had them.
PUSH, APART = {2: 5.0, 1: 2.2, 0: 1.6}, 0.30


# In the flight from LATE (s) on, pushing apart alone sent its many animals to the edges and left the middle of the sky bare: there,
# points over the sky (across, down, weight) also cost by how far the nearest firework is. One counts for as long as it is bright:
# BRIGHT s for a shape, for a shell.
LATE, BARE, BRIGHT = 13.0, 30.0, (3.2, 2.4)
# Shells it has there on top of the film's, where two animals were all there was to see: (half beats after the scene starts, about
# where on screen, colours).
MORE = [(68, 0.40, 0.20, [CYAN, WHITE]), (70, 0.60, 0.33, [VIOLET, PINK]), (72, 0.32, 0.38, [MINT, WHITE]), (94, 0.50, 0.30, [CYAN, WHITE]),
        (99, 0.38, 0.40, [MAGENTA, PINK]), (102, 0.62, 0.22, [VIOLET, WHITE]), (105, 0.50, 0.38, [RED, PINK])]
SPOTS = [(u, v, 3.0 if u == 0.5 and v > 0.1 else 1.0) for u in (0.18, 0.5, 0.82) for v in (0.09, 0.24, 0.39)]


def settle(items, strict, start, held=None):
    """Places fireworks (arrange's) one after another, over and over, each where it costs least with the others where they are.
    start: which order to go in. held: {number: place} of those that stay put, while the others also fill the bare sky.
    Returns the whole cost, and each one's (place, cost)."""
    dice, count, held = np.random.default_rng(start), range(len(items)), held or {}
    pick, left, placed = [held.get(i, int(np.argmin(o["cost"]))) for i, o in enumerate(items)], [0.0] * len(items), set(held)

    def bare(one, s, at=None):
        """How far each of SPOTS is from a firework, in frame widths (`at`: only in that place)."""
        if s * 0.3 + 0.4 - one["f"]["t"] > BRIGHT[not one["shape"]]:
            return None
        a, b, hu, hv = one["track"][s] if at is None else (x[at] for x in one["track"][s])
        return [np.hypot(np.maximum(0, abs(a - u) - hu), np.maximum(0, abs(b - v) - hv) / TALL) for u, v, _ in SPOTS]

    push = {2: 9.0, 1: 2.2, 0: 3.0} if strict else PUSH
    for sweep in range(6):
        for i in sorted(count, key=lambda i: (not items[i]["shape"], items[i]["f"]["t"] if start == 0 else dice.random())):
            if i in held:
                continue
            one = items[i]
            cost, n = one["cost"].copy(), len(one["track"])
            if held:
                cost += one["late"]
            for s in one["track"] if held else ():
                mine = bare(one, s)
                if mine is None:
                    continue
                rest = [bare(items[j], s, pick[j]) for j in placed if j != i and s in items[j]["track"]]
                for k, (_, _, w) in enumerate(SPOTS):
                    cost += np.nan_to_num(np.minimum(mine[k], min([0.6] + [float(r[k]) for r in rest if r]))) * BARE * w / n / len(SPOTS)
            for j in count:
                two = items[j]
                if j == i or (sweep == 0 and (two["shape"] < one["shape"] or (start and j not in placed))):
                    continue
                kinds = one["shape"] + two["shape"]
                weight = (60 if strict else 25) if kinds == 2 else 1.2 if "fill" in one or "fill" in two else (3 if strict else 7) if kinds else 7 if held else 1.6
                if held and kinds == 2:  # (however briefly: one opening over another that is burning out)
                    weight *= n
                for s in one["track"].keys() & two["track"].keys():
                    a, b, hu, hv = one["track"][s]
                    c, d, gu, gv = (x[pick[j]] for x in two["track"][s])
                    over = np.clip(np.minimum(a + hu, c + gu) - np.maximum(a - hu, c - gu), 0, None) * np.clip(
                        np.minimum(b + hv, d + gv) - np.maximum(b - hv, d - gv), 0, None)
                    cost += np.nan_to_num(over / (4 * np.minimum(hu * hv, gu * gv))) * weight / n
                    cost += np.nan_to_num(np.exp(-np.hypot(a - c, (b - d) / TALL) / APART)) * push[kinds] / n
            pick[i] = int(np.argmin(cost))
            left[i] = float(cost[pick[i]])
            placed.add(i)
    return sum(left), list(zip(pick, left))


def arrange(shot, wide, shells):
    """Lays a scene's fireworks out in the tall frame, spread over the whole of its sky. `wide`: the scene's own (wide) camera."""
    keys, dur, fw = shot["keys"], shot["duration"], shot["fireworks"]
    limit, blocks = SKY[shot["name"]]
    begins, start = beat_zero(shot)
    first, aims = len(fw), {}
    if shot["name"] == "08_aerial":
        like = next(f for f in fw if f["use"] == "chrys")
        for half, u, v, colours in MORE:
            t = round(begins + half * song_cut.BEAT / 2 - song_cut.LEAD - start, 3)
            p, _, up, ahead, th = look(wide, t + 0.6)  # (before the camera of that moment: it has long passed where `like` is)
            fw.append({**like, "t": t, "colors": colours, "at": [float(x) for x in p + 700 * (ahead + 0.4 * th * up)]})
            aims[id(fw[-1])] = (u, v)
    free = [f for f in fw if f["use"] not in ("pass", "embers")]
    old = {id(f): [float(x) for x in seen(wide, max(0, f["t"]) + 0.6, f["at"], WIDE)] for f in fw}
    us, vs = [old[id(f)][0] for f in free], [old[id(f)][1] for f in free]
    # where on screen; how much further off than in the film, and how much smaller. Only the flight, which would run into
    # them or pass them while they burn, has a use for further off.
    deep = [(1, 1), (1.5, 1), (2.2, 1), (3.2, 1), (1, 0.75), (1.5, 0.75), (2.2, 0.75), (3.2, 0.75)] if shot["name"] == "08_aerial" else [(1, 1), (1, 0.85)]
    spots = np.array([(u, v) for u in np.arange(0.10, 0.905, 0.025) for v in np.arange(0.08, 0.62, 0.02)])
    grid = np.concatenate([spots] * len(deep))
    off, small = (np.repeat([x[i] for x in deep], len(spots)) for i in (0, 1))
    items = []
    for f in fw:
        t = max(0, f["t"]) + 0.6
        u, v, z = old[id(f)]
        p, r, up, ahead, th = look(keys, t)
        wth = look(wide, t)[4]
        place = lambda q, z=z: p + z * (ahead + (2 * q[..., :1] - 1) * th * TALL * r + (1 - 2 * q[..., 1:]) * th * up)
        if f not in free:  # what the camera flies through: the same way off its course, a little nearer the middle
            f["at"] = [round(float(x), 1) for x in place(np.array([0.5 + (u - 0.5) * 0.4, 0.12 + v]))]
            resize(f, 1.1)
            continue
        w, h = size(f)
        shape = "file" in f
        share = max(w, h) / (2 * z * wth * WIDE)  # of the wide frame's width
        want = min(0.50, max(0.33, share * 2.3)) if shape else min(0.78, max(0.34, share * 2.0))
        if shape and w > 2.2 * h:
            want = min(0.62, want * 1.3)
        if id(f) in aims:
            want = 0.55
        k = want * 2 * z * th * TALL / max(w, h)
        resize(f, k)
        f["climb"] = round(f.get("climb", 140) * 1.9)
        aim = ((0.22 + 0.56 * (u - min(us)) / max(1e-6, max(us) - min(us))),
               0.15 + (limit - 0.27) * (v - min(vs)) / max(1e-6, max(vs) - min(vs)))
        at = place(grid, z * off[:, None])
        share, seen_for = burns(f, shells)
        times = np.arange(max(0, f["t"]) + 0.4, min(dur, f["t"] + seen_for), 0.3)
        if not len(times):
            times = np.array([dur - 0.01])
        track = {}
        cx = cy = 0.0
        if shape:
            cx, cy, w, h = (float(x) / k for x in extent(f, shells, keys))
        for s in times:
            a, b, zz = seen(keys, s, at, TALL)
            grown = share(s - f["t"]) * off * small
            track[round((s - 0.4) / 0.3)] = (a, b, grown * w * k / zz / look(keys, s)[4] / TALL / 4, grown * h * k / zz / look(keys, s)[4] / 4)
            if cx or cy:
                a, b, hu, hv = track[round((s - 0.4) / 0.3)]
                wide_, high = w or 1, h or 1
                track[round((s - 0.4) / 0.3)] = (a + 2 * hu * cx / wide_, b - 2 * hv * cy / high, hu, hv)
        behind = np.zeros(len(grid))  # hidden by the Docomo tower, or stuck on it
        if shot["name"] == "08_aerial" and (shape or f["t"] > LATE):
            for s in times:
                a, b, hu, hv = track[round((s - 0.4) / 0.3)]
                for y in range(-40, DOCOMO[3] + 1, 23):
                    c, d, zz = seen(keys, s, np.array([[DOCOMO[0], y, DOCOMO[1]]], float), TALL)
                    wide_ = DOCOMO[2] / zz[0] / look(keys, s)[4] / TALL / 2
                    behind += np.nan_to_num((np.abs(a - c[0]) < hu + wide_) & (np.abs(b - d[0]) < hv)) * 4 / len(times)
        near = 1.0
        if "torii" in f.get("file", ""):  # (a gate stands over the city, not up in a corner)
            aim, near = (0.60, limit - 0.12), 16.0
        if id(f) in aims:
            aim, near = aims[id(f)], 60.0
        late = 0 if shape else behind
        cost = (behind if shape else 0) + near * np.hypot(grid[:, 0] - aim[0], (grid[:, 1] - aim[1]) * 1.2) * 0.25 + 0.15 * np.log(off) + (1.2 if shot["name"] == "08_aerial" else 3.0) * (1 - small)
        floor = min(limit, 0.52) if shape and shot["name"] == "08_aerial" and "torii" not in f["file"] else limit  # (clear of the towers it flies toward)
        for a, b, hu, hv in track.values():
            slack = 0.0 if shape else 0.35  # a shape stays whole in the picture; round shells may run off it, which makes it full
            rim = 0.05 if shape else 0.02
            out = np.maximum(0, rim - (a - hu * (1 - slack))) + np.maximum(0, a + hu * (1 - slack) - 1 + rim)
            out += np.maximum(0, rim * 0.8 - (b - hv * (1 - slack))) * 1.5 + np.maximum(0, b + hv * (1 - slack) - floor) * 1.5
            for x0, x1, top in blocks:
                over = np.clip(np.minimum(a + hu, x1) - np.maximum(a - hu, x0), 0, None)
                out += np.minimum(over, np.maximum(0, b + hv * (1 - slack) - top)) * 1.5
            cost += np.nan_to_num(out, nan=9.0) * (500 if shape else 40) / len(track) ** 0.5
        items.append(dict(f=f, at=at, track=track, cost=cost, late=late, shape=shape, pick=int(np.argmin(cost))))
    edges = np.array([(u, v) for u in (0.0, 0.03, 0.97, 1.0) for v in np.arange(0.06, limit - 0.12, 0.02)] + [(u, 0.03) for u in np.arange(0.1, 0.95, 0.05)])
    for half, u, v, radius, colours in FILL.get(shot["name"], []):
        t = round(begins + half * song_cut.BEAT / 2 - song_cut.LEAD - start, 3)
        ball = {**song_cut.ball(keys, t, u, v, radius, colours, 1150), "climb": 270}
        share, seen_for = burns(ball, shells)
        track = {}
        for s in np.arange(max(0, t) + 0.4, min(dur, t + seen_for), 0.3):
            half_ = np.full(len(edges), radius / 0.88 * share(s - t))
            track[round((s - 0.4) / 0.3)] = (edges[:, 0], edges[:, 1], half_, half_ * TALL)
        cost = 0.4 * np.hypot(edges[:, 0] - u, edges[:, 1] - v)
        for x0, x1, top in blocks:  # (not behind a tower)
            cost = cost + 3 * ((edges[:, 0] > x0 - 0.05) & (edges[:, 0] < x1 + 0.05) & (edges[:, 1] > top - 0.1))
        items.append(dict(f=ball, at=None, track=track, cost=cost, shape=False, fill=(t, radius, colours), pick=int(np.argmin(cost))))
    strict = shot["name"] == "08_aerial"
    # (they easily get stuck across one another: the best of 16 orders)
    for one in items:  # (single precision: twice as fast)
        one["cost"] = one["cost"].astype(np.float32)
        one["track"] = {s: tuple(np.asarray(x, np.float32) for x in at) for s, at in one["track"].items()}
    known = [one for one in items if one["f"]["t"] < LATE or not any(one["f"] is f for f in fw[first:])]
    _, picks = min((settle(known, strict, n) for n in range(16)), key=lambda r: r[0])
    if strict:
        held = {i: picks[i][0] for i, one in enumerate(items) if one["f"]["t"] < LATE}
        _, picks = min((settle(items, strict, n, held) for n in range(16)), key=lambda r: r[0])
    for one, (one["pick"], one["left"]) in zip(items, picks):
        pass
    for one in items:
        if "fill" in one:
            t, radius, colours = one["fill"]
            u, v = edges[one["pick"]]
            fw.append({**song_cut.ball(keys, t, u, v, radius, colours, 1150), "climb": 270})
            one["f"] = fw[-1]
            continue
        resize(one["f"], float(off[one["pick"]] * small[one["pick"]]))
        one["f"]["at"] = [round(float(x), 1) for x in one["at"][one["pick"]]]
        assert np.isfinite(one["f"]["at"]).all(), f"{shot['name']}: a firework at {one['f']['t']} s has no place"
    print(f"{shot['name']}: worst " + ", ".join(f"{fw.index(o['f']) + 1} ({o['left']:.1f})" for o in sorted(items, key=lambda o: -o["left"])[:3]))


def close_up(shot, wide):
    """11_reach: the planet stays where it is, the comets round it draw in."""
    comets = 0
    for f in shot["fireworks"]:
        t = max(0, f["t"]) + 0.6
        u, v, z = (float(x) for x in seen(wide, t, f["at"], WIDE))
        if f["use"] == "comet":
            comets += 1
            if comets == 4:  # (it burst across the second: the corner still empty)
                u, v = 0.5 - 0.28 * TALL / 0.8, 0.5 - 0.30 / 0.75
            p, r, up, ahead, th = look(shot["keys"], t)
            resize(f, 0.75)
            half = 0.7 * f["r"] * f["scale"] / z / th / 2  # in frame heights
            f["at"] = [round(float(x), 1) for x in p + z * (ahead + (2 * clamp(0.5 + (u - 0.5) * 0.8 / TALL, half / TALL) - 1) * th * TALL * r
                                                            + (1 - 2 * clamp(0.5 + (v - 0.5) * 0.75, half)) * th * up)]


def clamp(x, half):
    """x, moved so that what reaches `half` to either side of it stays in the picture."""
    return max(half + 0.02, min(0.98 - half, x)) if half < 0.48 else 0.5


def beat_zero(shot):
    """When the scene's first beat falls and when the scene starts, s into the video (a frame's rounding apart)."""
    at = dict(song_cut.SCENES)[shot["name"]]
    begins = 0.0 if at is None else song_cut.DROP + at * 4 * song_cut.BEAT
    return begins, round(begins * song_cut.FPS) / song_cut.FPS


# The ending's coloured shells, over the whole sky and down both sides of the tower: (half beats after the last numeral bursts,
# where on screen, radius in frame widths, colours). The first go off a beat sooner than in the wide version, as the numerals do
# half a beat sooner each; by then the last one has had 2.3 s to grow.
YEAR_BEHIND = [(11, 0.50, 0.08, 0.26, [song_cut.BLUE, CYAN]), (11, 0.10, 0.36, 0.24, [RED, PINK]), (11, 0.90, 0.36, 0.24, [MAGENTA, PINK]),
               (13, 0.14, 0.07, 0.22, [MINT]), (13, 0.86, 0.07, 0.22, [VIOLET]),
               (15, 0.12, 0.54, 0.20, [PINK, WHITE]), (15, 0.88, 0.54, 0.20, [CYAN]), (15, 0.50, 0.33, 0.20, [VIOLET, WHITE]),
               (17, 0.30, 0.44, 0.20, [LIME]), (17, 0.71, 0.45, 0.20, [MAGENTA]), (17, 0.32, 0.05, 0.20, [CYAN, PINK]),
               (19, 0.02, 0.21, 0.20, [song_cut.BLUE]), (19, 0.98, 0.21, 0.20, [RED, WHITE]),
               (20, 0.68, 0.05, 0.20, [LIME, MINT]), (20, 0.28, 0.33, 0.20, [RED, PINK]), (20, 0.73, 0.32, 0.20, [GOLD, WHITE])]


def year(shot, start):
    """The ending: 2027 in one row over Tokyo Tower, the coloured shells behind and round it."""
    song_cut.SHAPE = TALL
    song_cut.YEAR_AT, song_cut.YEAR_ACROSS, song_cut.YEAR_HIGH = (song_cut.YEAR_AT[0], 0.215), (0.158, 0.386, 0.614, 0.842), 0.162
    song_cut.YEAR_STEP, song_cut.WAIT, song_cut.BEHIND = 1.5, 0, YEAR_BEHIND
    song_cut.year(shot, start, shot["duration"])
    for f in shot["fireworks"]:
        f["t"] = round(f["t"] - song_cut.LEAD, 3)
        f["climb"] = 270


def scene(shot, shells, start):
    """One scene, made upright. start: when it starts, s into the video."""
    song_cut.SHAPE = TALL
    wide = json.loads(json.dumps(shot["keys"]))
    reframe(shot)
    move(shot)
    if shot["name"] == "16_tower":
        year(shot, float(start))
    elif shot["name"] == "11_reach":
        close_up(shot, wide)
    else:
        arrange(shot, wide, shells)
    if shot["name"] == "08_aerial":  # (nearer copies of the far ones, usual beyond 800, would slide off the picture as it flies)
        shot["proxy_beyond"] = 2600
    return shot


# Changes to a layout that is approved, without laying it out anew (which would move everything else): the user's nudges ("right",
# "up", in frame widths), and the models made anew on 2026-12-28: as large to the eye as the old ones, faces to the camera.
TOUCH = {
    ("07_stadium", "maneki_neko"): {"size": 0.905, "star": 0.941, "yaw": 10, "pitch": 0, "roll": -14},
    ("07_stadium", "daruma"): {"size": 0.643, "star": 0.985, "yaw": 13, "pitch": 0, "roll": 4},
    ("07_stadium", "owl"): {"size": 0.939, "star": 0.933, "yaw": 13, "pitch": 0, "roll": -14},
    ("10_odaiba", "goldfish"): {"size": 0.752, "star": 0.851, "yaw": 20},
    ("10_odaiba", "whale"): {"size": 0.889, "star": 1.027, "yaw": -15, "pitch": 15},
    ("04_station", "shinkansen"): {"up": 0.05, "size": 0.671, "star": 0.571, "yaw": 15, "pitch": 4, "roll": -25, "cells": 180},
    ("04_station", "rose"): {"size": 0.774, "star": 1.241, "yaw": 10, "pitch": 0, "roll": -65, "cells": 108},
    ("04_station", "lotus"): {"size": 0.872, "star": 1.556, "yaw": 0, "pitch": 0, "roll": -30, "cells": 80},
    ("05_sunset", "hot_air_balloon"): {"size": 0.716, "star": 0.773, "yaw": 10, "pitch": 0, "roll": 0, "cells": 130},
    ("05_sunset", "swan"): {"size": 0.877, "star": 0.805, "yaw": -15, "pitch": 0, "roll": -20, "cells": 130},
    ("06_towers", "earth"): {"size": 0.723, "star": 0.974, "yaw": 0, "pitch": 0, "roll": 0, "cells": 92},
    ("06_towers", "diamond"): {"size": 0.556, "star": 0.737, "yaw": 10, "pitch": 10, "roll": 0, "cells": 94},
    ("08_aerial", "rabbit"): {"size": 1.299, "star": 0.799, "yaw": 0, "pitch": 0, "roll": 0, "cells": 90},
    ("08_aerial", "goat"): {"size": 1.073, "star": 0.64, "yaw": 10, "pitch": 0, "roll": 0, "cells": 86},
    ("08_aerial", "rat"): {"size": 1.506, "star": 0.524, "yaw": -10, "pitch": 0, "roll": -12, "cells": 96},
    ("08_aerial", "dragon"): {"size": 0.866, "star": 0.966, "yaw": 0, "pitch": 8, "roll": -10, "cells": 240},
    ("08_aerial", "monkey"): {"size": 1.037, "star": 0.828, "yaw": 0, "pitch": 0, "roll": -10, "cells": 82},
    ("08_aerial", "tokyo_tower"): {"size": 1.014, "star": 0.552, "yaw": 20, "pitch": 0, "roll": 0, "cells": 104},
    ("08_aerial", "tiger"): {"size": 1.428, "star": 0.576, "yaw": -10, "pitch": 0, "roll": 0, "cells": 114},
    ("08_aerial", "horse"): {"size": 0.962, "star": 0.67, "yaw": 10, "pitch": 0, "roll": -15, "cells": 126},
    ("08_aerial", "butterfly"): {"size": 0.944, "star": 0.479, "yaw": 15, "pitch": -8, "roll": 0, "cells": 130},
    ("08_aerial", "crane"): {"size": 0.59, "star": 0.775, "yaw": 10, "pitch": 0, "roll": -25, "cells": 150},
    ("08_aerial", "koi"): {"size": 0.947, "star": 1.299, "yaw": 0, "pitch": 20, "roll": 0, "cells": 150},
    ("08_aerial", "galaxy"): {"size": 0.523, "star": 0.852, "yaw": 25, "pitch": -20, "roll": 0, "cells": 106},
    ("08_aerial", "ox"): {"size": 1.01, "star": 2.616, "yaw": -10, "pitch": 0, "roll": -8, "cells": 102},
    ("09_crowd", "jellyfish"): {"size": 1.183, "star": 0.76, "yaw": 0, "pitch": -10, "roll": -38, "cells": 92},
    ("09_crowd", "storm"): {"size": 0.901, "star": 0.693, "yaw": 10, "pitch": 0, "roll": 0, "cells": 106},
    ("11_reach", "planet"): {"size": 0.994, "star": 1.754, "yaw": 20, "pitch": 10, "roll": 0, "cells": 112},
    ("12_sumida", "pagoda"): {"size": 0.77, "star": 1.155, "yaw": 25, "pitch": 0, "roll": -8, "cells": 118},
    ("13_nijubashi", "dragonfly"): {"size": 0.998, "star": 0.724, "yaw": 0, "pitch": 50, "roll": 0, "cells": 150},
    ("14_bay", "ferris_wheel"): {"size": 0.848, "star": 0.852, "yaw": 15, "pitch": 0, "roll": 0, "cells": 140},
    ("14_bay", "dolphins"): {"right": 0.035, "size": 0.849, "star": 1.026, "yaw": 10, "pitch": 0, "roll": 0, "cells": 153},
}


def touch(root):
    """Applies TOUCH, once, to a layout."""
    for shot in root["shots"]:
        for f in shot["fireworks"]:
            change = dict(TOUCH.get((shot["name"], os.path.basename(f.get("file", ""))[:-5]), {}))
            if not change:
                continue
            p, r, up, ahead, th = look(shot["keys"], max(0, f["t"]) + 0.6)
            z = float((np.array(f["at"]) - p) @ ahead)
            move = 2 * z * th * TALL * (change.pop("right", 0) * r + change.pop("up", 0) * up)
            f["at"] = [round(float(x), 1) for x in np.array(f["at"]) + move]
            f["scale"], f["star"] = round(f["scale"] * change.pop("size", 1), 4), round(f["star"] * change.pop("star", 1), 4)
            f.update(change)


def main():
    if sys.argv[1] == "--touch":
        with open(sys.argv[2]) as fh:
            root = json.load(fh)
        touch(root)
        with open(sys.argv[3], "w") as fh:
            json.dump(root, fh, indent=1)
        return
    with open(sys.argv[1]) as fh:
        root = json.load(fh)
    root["aspect"] = TALL
    begins = np.cumsum([0.0] + [s["duration"] for s in root["shots"]])
    with ProcessPoolExecutor(6) as ex:
        root["shots"] = list(ex.map(scene, root["shots"], [root["shells"]] * len(root["shots"]), begins))
    with open(sys.argv[2], "w") as fh:
        json.dump(root, fh, indent=1)


if __name__ == "__main__":
    main()
