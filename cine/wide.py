"""The wide (16:9) shot list's fireworks laid out again: every shape on a spot of its own, whole in the picture and clear of
the towers, turned to the camera; the round shells spread over the rest of the sky, some of them far behind and running off
the picture's edges. Cameras and timing stay as they are, and so does the ending from the finale's big burst on.

The input is the list as cine/song_full.py makes it (commit 44d9275 has it as cine/song_wide.json), not this script's own output:
it adds shells each time.

Run: python cine/wide.py <shots in.json> <shots out.json> [scenes: only these anew, the others as they are in <shots out.json>]
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import song_cut  # noqa: E402
import vertical  # noqa: E402
from song_cut import BEAT, BLUE, CYAN, GOLD, LIME, MAGENTA, MINT, PINK, RED, VIOLET, WHITE  # noqa: E402
from vertical import WIDE, burns, extent, look, resize, seen, settle  # noqa: E402

song_cut.SHAPE = vertical.TALL = WIDE  # (vertical.py's tools, for a wide frame)
vertical.APART = 0.17
vertical.SPOTS = [(u, v, 1.6 if 0.3 < u < 0.7 else 1.0) for u in (0.12, 0.31, 0.5, 0.69, 0.88) for v in (0.12, 0.34)]

# scene: how far down the screen its fireworks may reach, and what stands higher than that (left, right, top)
SKY = {"01_asakusa": (0.52, [(0.44, 0.50, 0.17)]),
       "02_shibuya": (0.42, [(0.23, 0.42, 0.31), (0.40, 0.62, 0.0), (0.66, 0.95, 0.29)]),
       "03_shinjuku": (0.40, []),
       "04_station": (0.50, [(0.0, 0.06, 0.28), (0.13, 0.29, 0.28), (0.28, 0.41, 0.20), (0.60, 0.74, 0.22), (0.80, 1.0, 0.14)]),
       "05_sunset": (0.46, []),
       "06_towers": (0.62, [(0.0, 0.21, 0.0), (0.79, 1.0, 0.04)]),
       "07_stadium": (0.62, []),
       "08_aerial": (0.62, []),
       "09_crowd": (0.42, [(0.80, 1.0, 0.13)]),
       "10_odaiba": (0.42, [(0.0, 0.42, 0.35), (0.55, 0.80, 0.35)]),
       "12_sumida": (0.52, [(0.68, 0.75, 0.05)]),
       "13_nijubashi": (0.48, []),
       "14_bay": (0.48, [(0.58, 0.70, 0.32)]),
       "15_diet": (0.45, [(0.14, 0.28, 0.27)]),
       "16_tower": (0.48, [(0.45, 0.55, 0.0)]),
       "17_helipad": (0.56, []),
       "18_skyline": (0.47, [(0.0, 0.31, 0.15)]),
       "19_finale": (0.52, [(0.46, 0.54, 0.08)])}

# (scene, shape): the middle of where it stands in the picture (none in the flight: arrange() finds it one), its size (the root of
# width times height, in picture heights), and its turn: yaw, pitch, roll, and how many cells across it is drawn
# (None: on its own grid, star for star).
SHAPES = {
    ("01_asakusa", "star"): ((0.23, 0.27), 0.40, 0, 0, -10, 130),
    ("02_shibuya", "music_notes"): ((0.83, 0.155), 0.27, -8, 0, -20, 130),
    ("02_shibuya", "heart"): ((0.18, 0.165), 0.27, 10, 0, -20, 130),
    ("03_shinjuku", "mt_fuji"): ((0.45, 0.22), 0.36, 0, 0, 6, 128),
    ("04_station", "shinkansen"): ((0.51, 0.155), 0.27, 15, 4, -25, 180),
    ("05_sunset", "crescent_moon"): ((0.81, 0.23), 0.30, -10, 0, 0, 109),
    ("05_sunset", "hot_air_balloon"): ((0.19, 0.245), 0.36, 10, 0, 0, 130),
    ("05_sunset", "swan"): ((0.50, 0.25), 0.36, -15, 0, -10, 130),
    ("06_towers", "earth"): ((0.33, 0.23), 0.34, 0, 0, 0, 92),
    ("06_towers", "atom"): ((0.51, 0.42), 0.34, 0, 0, 0, 87),
    ("06_towers", "diamond"): ((0.68, 0.22), 0.32, 10, 10, 0, 94),
    ("07_stadium", "maneki_neko"): ((0.80, 0.33), 0.38, 10, 0, -4, 98),
    ("07_stadium", "daruma"): ((0.20, 0.34), 0.36, 13, 0, 4, 98),
    ("07_stadium", "owl"): ((0.50, 0.29), 0.38, 13, 0, -4, 98),
    ("08_aerial", "sun"): (None, 0.30, 0, 14, 0, 87),
    ("08_aerial", "torii"): (None, 0.26, -28, 0, 0, 49),
    ("08_aerial", "rabbit"): (None, 0.27, 0, 0, 0, 90),
    ("08_aerial", "goat"): (None, 0.26, 10, 0, 0, 86),
    ("08_aerial", "rat"): (None, 0.26, -10, 0, -12, 96),
    ("08_aerial", "dragon"): (None, 0.36, 0, 8, -10, 240),
    ("08_aerial", "monkey"): (None, 0.32, 0, 0, -10, 82),
    ("08_aerial", "tokyo_tower"): (None, 0.26, 20, 0, 0, 104),
    ("08_aerial", "tiger"): (None, 0.32, -10, 0, 0, 114),
    ("08_aerial", "horse"): (None, 0.30, 10, 0, -15, 126),
    ("08_aerial", "butterfly"): (None, 0.28, 15, -8, 0, 130),
    ("08_aerial", "crane"): (None, 0.32, 10, 0, -25, 150),
    ("08_aerial", "koi"): (None, 0.30, 0, 20, 0, 150),
    ("08_aerial", "galaxy"): (None, 0.28, 25, -20, 0, 106),
    ("08_aerial", "ox"): (None, 0.29, -10, 0, -8, 102),
    ("09_crowd", "storm"): ((0.115, 0.19), 0.28, 10, 0, 0, 106),
    ("09_crowd", "jellyfish"): ((0.315, 0.225), 0.32, 0, -10, -30, 92),
    ("09_crowd", "rainbow"): ((0.53, 0.14), 0.25, 0, 0, 0, 54),
    ("09_crowd", "umbrella"): ((0.725, 0.22), 0.30, 0, 0, -20, 60),
    ("10_odaiba", "goldfish"): ((0.19, 0.165), 0.27, 20, 0, 0, 109),
    ("10_odaiba", "whale"): ((0.49, 0.26), 0.29, -15, 15, 0, 109),
    ("10_odaiba", "uchiwa"): ((0.80, 0.17), 0.27, -15, 0, 0, 98),
    ("12_sumida", "pagoda"): ((0.40, 0.285), 0.34, 25, 0, -8, 118),
    ("12_sumida", "lanterns"): ((0.16, 0.20), 0.30, 10, 0, 0, 120),
    ("13_nijubashi", "dragonfly"): ((0.72, 0.25), 0.36, 0, 50, 0, 150),
    ("13_nijubashi", "snowflake"): ((0.27, 0.25), 0.36, 0, 0, -10, 120),
    ("14_bay", "sailboat"): ((0.42, 0.20), 0.32, -20, 0, 0, 142),
    ("14_bay", "ferris_wheel"): ((0.15, 0.275), 0.36, 15, 0, 0, 140),
    ("14_bay", "dolphins"): ((0.83, 0.28), 0.34, 10, 0, 0, 153),
    ("15_diet", "rose"): ((0.82, 0.27), 0.34, 10, 0, -65, 108),
    ("15_diet", "lotus"): ((0.50, 0.19), 0.34, 0, 0, -30, 80),
    ("15_diet", "sensu"): ((0.175, 0.15), 0.25, 0, -10, 0, 120),
    ("16_tower", "wave"): ((0.845, 0.28), 0.34, 0, 0, -8, 140),
    ("16_tower", "bonsai"): ((0.20, 0.26), 0.36, -10, 0, -6, 112),
    ("16_tower", "paper_plane"): ((0.66, 0.12), 0.21, 0, 0, -12, 150),
    ("17_helipad", "peacock"): ((0.50, 0.295), 0.62, 0, 0, 0, None),
    ("18_skyline", "snake"): ((0.375, 0.215), 0.27, 0, 0, -4, 88),
    ("18_skyline", "pig"): ((0.905, 0.21), 0.26, 0, 0, -4, 100),
    ("18_skyline", "wireframe"): ((0.595, 0.115), 0.16, 0, 0, 0, 58),
    ("18_skyline", "rooster"): ((0.545, 0.35), 0.23, 0, 0, 0, 110),
    ("18_skyline", "dog"): ((0.705, 0.27), 0.26, 0, 0, -2, 94),
    ("19_finale", "octopus"): ((0.355, 0.225), 0.31, 0, 0, -12, 100),
    ("19_finale", "sea_turtle"): ((0.135, 0.265), 0.30, 0, -20, -10, 128),
    ("19_finale", "skytree"): ((0.90, 0.26), 0.21, 0, 0, -8, 180),
    ("19_finale", "phoenix"): ((0.71, 0.24), 0.35, 0, 0, -8, 200)}

# scene: big shells far behind, running off the picture's edges: (half beats after the scene's first burst, roughly where on
# screen, radius in frame widths, colours)
FILL = {"01_asakusa": [(5, 0.98, 0.14, 0.22, [VIOLET, CYAN])],
        "02_shibuya": [(4, 0.02, 0.05, 0.20, [CYAN, WHITE]), (12, 0.98, 0.05, 0.20, [GOLD, RED])],
        "03_shinjuku": [(3, 0.98, 0.10, 0.22, [MAGENTA, PINK]), (9, 0.03, 0.12, 0.20, [CYAN, MINT])],
        "04_station": [(3, 0.02, 0.05, 0.22, [GOLD, WHITE]), (7, 0.98, 0.04, 0.20, [VIOLET, PINK])],
        "05_sunset": [(8, 0.98, 0.10, 0.22, [VIOLET, CYAN]), (14, 0.02, 0.10, 0.22, [GOLD, WHITE]), (20, 0.66, 0.02, 0.22, [RED, PINK])],
        "06_towers": [(5, 0.50, 0.03, 0.20, [MAGENTA, PINK]), (13, 0.30, 0.03, 0.20, [GOLD, RED])],
        "07_stadium": [(4, 0.02, 0.10, 0.21, [CYAN, WHITE]), (10, 0.98, 0.10, 0.21, [MINT, LIME])],
        "09_crowd": [(6, 0.98, 0.04, 0.20, [GOLD, RED]), (13, 0.02, 0.06, 0.20, [CYAN, WHITE])],
        "10_odaiba": [(3, 0.02, 0.05, 0.21, [GOLD, WHITE]), (8, 0.98, 0.05, 0.21, [MAGENTA, PINK])],
        "12_sumida": [(4, 0.98, 0.14, 0.22, [VIOLET, WHITE]), (10, 0.03, 0.05, 0.20, [CYAN, MINT])],
        "13_nijubashi": [(4, 0.98, 0.10, 0.22, [GOLD, WHITE]), (9, 0.02, 0.12, 0.21, [VIOLET, PINK])],
        "14_bay": [(5, 0.02, 0.08, 0.22, [CYAN, WHITE]), (12, 0.98, 0.10, 0.21, [MAGENTA, PINK])],
        "15_diet": [(5, 0.02, 0.05, 0.22, [CYAN, WHITE]), (12, 0.98, 0.10, 0.22, [GOLD, RED]), (20, 0.35, 0.03, 0.20, [VIOLET, PINK])],
        "16_tower": [(6, 0.02, 0.08, 0.22, [GOLD, WHITE]), (13, 0.98, 0.10, 0.21, [CYAN, VIOLET])],
        "17_helipad": [(8, 0.02, 0.12, 0.24, [CYAN, WHITE]), (14, 0.98, 0.14, 0.24, [MAGENTA, PINK]), (20, 0.05, 0.10, 0.22, [GOLD, RED]),
                       (24, 0.95, 0.10, 0.22, [MINT, LIME])],
        "18_skyline": [(5, 0.98, 0.05, 0.20, [CYAN, WHITE]), (11, 0.14, 0.03, 0.18, [GOLD, PINK])],
        "19_finale": [(3, 0.02, 0.06, 0.20, [BLUE, CYAN]), (8, 0.98, 0.06, 0.20, [GOLD, WHITE])]}
# more shells in the flight's second half, where two animals would be all there is (as vertical.MORE)
MORE = [(66, 0.20, 0.20, [CYAN, WHITE]), (68, 0.80, 0.26, [VIOLET, PINK]), (72, 0.50, 0.16, [MINT, WHITE]), (94, 0.30, 0.20, [CYAN, WHITE]),
        (99, 0.70, 0.30, [MAGENTA, PINK]), (102, 0.50, 0.20, [VIOLET, WHITE]), (105, 0.16, 0.34, [RED, PINK])]
# the volley the drop opens with: these shells burst all at once, and have the sky to themselves
VOLLEY = [(0.07, 0.15), (0.22, 0.30), (0.36, 0.13), (0.52, 0.29), (0.66, 0.12), (0.95, 0.30)]
# the flight: a gate stands over the city, not up in a corner; the rabbit off it, the mouse not where the sun still burns
HERE_ABOUTS = {"torii": (0.82, 0.38), "rabbit": (0.62, 0.14), "rat": (0.52, 0.34)}
KEEP = {"19_finale": 4.5}  # from here on (s) a scene's fireworks stay as they are
# where a scene's big far shells may not burst, across the screen (they crossed the peacock's fan)
NOT_HERE = {"17_helipad": (0.10, 0.90)}
# the finale's five at once, left to right: in the gaps between the shapes and this far off (blocks), behind them (they burst on the
# turtle's face and the octopus's head)
FIVE = [(0.015, 0.10), (0.235, 0.11), (0.50, 0.13), (0.815, 0.09), (0.985, 0.12)]
FIVE_AT, FIVE_FAR = 5.041, 620
# the finale's four shapes go out in the order they went up, a beat apart, from just after the biggest shell (5.886 s) on; each takes
# about a second, so the sky is clear for the year (its first numeral opens at 8.421 s)
FADE_FROM, FADE_OVER = 5.986, 2.5


# the finale's biggest burst had every spark turn pink at once, 1.6 s on, and its trails end 0.2 s later, which left sparks too small
# to see: it looked cut off. Gold to the end now, its trails as long as it burns, fading like the others.
BIG_BURST = {"colors": ["#F8C048", "#F0A030"], "streak": 100, "streak_life": 8, "streak_gap": 1.7, "life": 2.65}
# the finale asked for more graphics memory than the card has (16 GB) and crashed (render_all.sh lowers the distant city too):
# 43 chunks (the tower is at most 665 blocks off), one and a half times the size (min_px and max_px count real pixels: stars as wide as before)
FINALE = {"rd_max": 43, "supersample": 1.5, "min_px": 1.65, "max_px": 5.25}


def shape_of(f):
    return os.path.basename(f["file"])[:-5] if "file" in f else None


def best(items, strict, held=None):
    """settle() from 16 orders, the cheapest one's places. The flight has many: several orders at a time."""
    if not strict:
        return min((settle(items, strict, n) for n in range(16)), key=lambda q: q[0])[1]
    with ProcessPoolExecutor(6) as ex:
        return min(ex.map(settle, [items] * 16, [strict] * 16, range(16), [held] * 16), key=lambda q: q[0])[1]


def arrange(shot, shells):
    name, keys, dur = shot["name"], shot["keys"], shot["duration"]
    limit, blocks = SKY[name]
    flight = name == "08_aerial"
    first = min(f["t"] for f in shot["fireworks"])
    stay = [f for f in shot["fireworks"] if f["t"] >= KEEP.get(name, 1e9) or f["use"] in ("pass", "embers")]
    for f in stay:
        if name == "19_finale" and f.pop("henka", None):
            f.update(BIG_BURST)
            shot.update(FINALE)
    if name == "19_finale":
        five = sorted((f for f in stay if f["t"] == FIVE_AT), key=lambda f: float(seen(keys, FIVE_AT + 0.6, f["at"], WIDE)[0]))
        for f, (u, v) in zip(five, FIVE, strict=True):
            p, side, up, ahead, th = look(keys, FIVE_AT + 0.6)
            resize(f, FIVE_FAR / float(seen(keys, FIVE_AT + 0.6, f["at"], WIDE)[2]))
            f["at"] = [round(float(x), 1) for x in p + FIVE_FAR * (ahead + (2 * u - 1) * th * WIDE * side + (1 - 2 * v) * th * up)]
    fw = [f for f in shot["fireworks"] if not any(f is q for q in stay)]
    aims = {}
    if flight:
        like, zero = next(f for f in fw if f["use"] == "chrys"), min(f["t"] for f in fw)
        zero -= round(zero / (BEAT / 2)) * BEAT / 2
        for half, u, v, colours in MORE:
            t = round(zero + half * BEAT / 2, 3)
            p, _, up, ahead, th = look(keys, t + 0.6)
            fw.append({**like, "t": t, "colors": colours, "at": [float(x) for x in p + 700 * (ahead + 0.4 * th * up)]})
            aims[id(fw[-1])] = (u, v)
    if name == "05_sunset":
        opening = sorted((f for f in fw if f["t"] < 0), key=lambda f: float(seen(keys, 0.6, f["at"], WIDE)[0]))
        aims.update({id(f): spot for f, spot in zip(opening, VOLLEY, strict=True)})
    round_ones = [f for f in fw if "file" not in f and id(f) not in aims]
    was = {id(f): [float(x) for x in seen(keys, max(0, f["t"]) + 0.6, f["at"], WIDE)] for f in fw}
    us = [was[id(f)][0] for f in round_ones] or [0, 1]
    deep = [(1, 1), (1.5, 1), (2.2, 1), (3.2, 1), (1, 0.8), (1.5, 0.8), (2.2, 0.8), (3.2, 0.8)] if flight else [(1, 1), (1, 0.85)]
    items = []
    for f in fw:
        shape, t, z = shape_of(f), max(0, f["t"]) + 0.6, was[id(f)][2]
        p, r, up, ahead, th = look(keys, t)
        spots = np.array([(u, v) for u in np.arange(0.04, 0.965, 0.02) for v in np.arange(0.05, 0.62, 0.025)])
        near, choices = 0.25, deep
        cx = cy = 0.0
        if shape:
            aim, high, yaw, pitch, roll, cells = SHAPES[name, shape]
            f.update(yaw=yaw, pitch=pitch, roll=roll, cells=cells)
            with open(os.path.join(HERE, f["file"])) as fh:
                m = json.load(fh)
            wide = max(m["w"], m["h"], m["d"])
            if shape == "peacock":  # (stars going dark in turn, or a turn off its own grid, would leave its fine feathers ragged)
                f["twinkle"] = False
            f["star"] = 0.58 * f["scale"] * wide / (cells or wide)
            if not cells:
                del f["cells"]
            cx, cy, w, h = (float(x) for x in extent(f, shells, keys))
            k = high * 2 * z * th / (w * h) ** 0.5
            resize(f, k)
            cx, cy, w, h = cx * k, cy * k, w * k, h * k
            if aim:  # its middle there, wherever its own origin is
                spots, choices = np.array([[aim[0] - cx / (2 * z * th * WIDE), aim[1] + cy / (2 * z * th)]]), [(1, 1)]
            else:
                aim, near = (min(0.85, max(0.15, was[id(f)][0])), 0.28), 0.15
                if shape in HERE_ABOUTS:
                    aim, near = HERE_ABOUTS[shape], 6.0
        else:
            w = h = 2 * f["r"] * f["scale"]
            share = w / (2 * z * th * WIDE)
            k = min(0.30, max(0.17, share * 1.1)) / share
            resize(f, k)
            w = h = w * k
            aim = aims.get(id(f)) or (0.08 + 0.84 * (was[id(f)][0] - min(us)) / max(1e-6, max(us) - min(us)), was[id(f)][1])
            near = 30.0 if id(f) in aims else near
        grid = np.concatenate([spots] * len(choices))
        off, small = (np.repeat([x[i] for x in choices], len(spots)) for i in (0, 1))
        at = p + (z * off[:, None]) * (ahead + (2 * grid[:, :1] - 1) * th * WIDE * r + (1 - 2 * grid[:, 1:]) * th * up)
        grown, seen_for = burns(f, shells)
        times = np.arange(max(0, f["t"]) + 0.4, min(dur, f["t"] + seen_for), 0.3)
        track = {}
        for s in times if len(times) else [dur - 0.01]:
            a, b, zz = seen(keys, s, at, WIDE)
            by = grown(s - f["t"]) * off * small / zz / look(keys, s)[4]
            track[round((s - 0.4) / 0.3)] = (a + by * cx / WIDE / 2, b - by * cy / 2, by * w / WIDE / 4, by * h / 4)
        behind = np.zeros(len(grid))  # hidden by the Docomo tower the flight ends at, or stuck on it
        if flight and (shape or f["t"] > vertical.LATE):
            for s in times:
                a, b, hu, hv = track[round((s - 0.4) / 0.3)]
                for y in range(-40, vertical.DOCOMO[3] + 1, 23):
                    c, d, zz = seen(keys, s, np.array([[vertical.DOCOMO[0], y, vertical.DOCOMO[1]]], float), WIDE)
                    half = vertical.DOCOMO[2] / zz[0] / look(keys, s)[4] / WIDE / 2
                    behind += np.nan_to_num((np.abs(a - c[0]) < hu + half) & (np.abs(b - d[0]) < hv)) * 4 / len(times)
        cost = (behind if shape else 0) + near * np.hypot((grid[:, 0] - aim[0]) * WIDE, grid[:, 1] - aim[1]) + 0.15 * np.log(off) + (1.2 if flight else 3.0) * (1 - small)
        slack, rim = (0.0, 0.03) if shape else (0.35, 0.0)  # a shape stays whole in the picture
        floor = np.where(off > 1.2, 0.38, 0.50) if flight and shape else limit  # (the far ones would sink behind the skyline)
        for a, b, hu, hv in track.values():
            out = np.maximum(0, rim - (a - hu * (1 - slack))) + np.maximum(0, a + hu * (1 - slack) - 1 + rim)
            out += np.maximum(0, rim - (b - hv * (1 - slack))) + np.maximum(0, b + hv * (1 - slack) - floor)
            for x0, x1, top in blocks:
                over = np.clip(np.minimum(a + hu, x1) - np.maximum(a - hu, x0), 0, None)
                out += np.minimum(over, np.maximum(0, b + hv * (1 - slack) - top)) * 1.5
            cost += np.nan_to_num(out, nan=9.0) * (500 if shape else 120) / len(track) ** 0.5
        items.append(dict(f=f, at=at, off=off * small, track=track, cost=cost, late=0 if shape else behind, shape=bool(shape)))
    edges = np.array([(u, v) for u in (0.0, 0.03, 0.97, 1.0) for v in np.arange(0.04, max(0.10, limit - 0.2), 0.02)] + [(u, 0.02) for u in np.arange(0.08, 0.94, 0.04)])
    for half, u, v, radius, colours in FILL.get(name, []):
        t = round(first + half * BEAT / 2, 3)
        far = 1.35 * max(was[id(f)][2] for f in fw)
        ball = {**song_cut.ball(keys, t, u, v, radius, colours, far), "climb": 270}
        grown, seen_for = burns(ball, shells)
        track = {}
        for s in np.arange(max(0, t) + 0.4, min(dur, t + seen_for), 0.3):
            half_ = np.full(len(edges), radius / 0.88 * grown(s - t))
            track[round((s - 0.4) / 0.3)] = (edges[:, 0], edges[:, 1], half_, half_ * WIDE)
        if not track:
            continue
        items.append(dict(f=ball, at=None, track=track, cost=0.6 * np.hypot((edges[:, 0] - u) * WIDE, edges[:, 1] - v), late=0, shape=False,
                          fill=(t, radius, colours, far)))
    for one in items[len(fw):]:  # (a big one not behind a tower either)
        if name in NOT_HERE:
            one["cost"] = one["cost"] + 90 * ((edges[:, 0] > NOT_HERE[name][0]) & (edges[:, 0] < NOT_HERE[name][1]))
        for x0, x1, top in blocks:
            one["cost"] = one["cost"] + 3 * ((edges[:, 0] > x0 - 0.03) & (edges[:, 0] < x1 + 0.03) & (edges[:, 1] > top - 0.06))
    for one in items:
        one["cost"] = one["cost"].astype(np.float32)
        one["track"] = {s: tuple(np.asarray(x, np.float32) for x in q) for s, q in one["track"].items()}
    picks = best(items, flight)
    if flight:
        held = {i: picks[i][0] for i, one in enumerate(items) if one["f"]["t"] < vertical.LATE}
        picks = best(items, flight, held)
    done = []
    for one, (pick, _) in zip(items, picks):
        f = one["f"]
        if "fill" in one:
            t, radius, colours, far = one["fill"]
            f = {**song_cut.ball(keys, t, *edges[pick], radius, colours, far), "climb": 270}
        else:
            resize(f, float(one["off"][pick]))
            f["at"] = [round(float(x), 1) for x in one["at"][pick]]
        done.append(f)
    shot["fireworks"] = sorted(done + stay, key=lambda f: f["t"])
    if name == "19_finale":
        four = [f for f in shot["fireworks"] if shape_of(f) and f["t"] < FIVE_AT]
        for i, f in enumerate(four):
            f.update(life=round((FADE_FROM + i * BEAT - f["t"]) / f["dissolve_at"], 3), dissolve_over=FADE_OVER)
    if flight:
        shot["proxy_beyond"] = 2600  # (as in the vertical: nearer copies of far ones would slide off as it flies)
    return shot


def scene(shot, shells):
    if shot["name"] in SKY:
        return arrange(shot, shells)
    for f in shot["fireworks"]:  # 11_reach stays; its planet has a coarser grid now
        if shape_of(f) == "planet":
            f.update(cells=112, star=round(f["star"] * 1.754, 4))
    return shot


def main():
    with open(sys.argv[1]) as fh:
        root = json.load(fh)
    only = sys.argv[3:] or [s["name"] for s in root["shots"]]
    order = [s for s in root["shots"] if s["name"] in only and s["name"] != "08_aerial"]
    with ProcessPoolExecutor(6) as ex:
        done = {s["name"]: s for s in ex.map(scene, order, [root["shells"]] * len(order))}
    for s in root["shots"]:  # (this one on several processes itself)
        if s["name"] in only and s["name"] == "08_aerial":
            done[s["name"]] = scene(s, root["shells"])
    if sys.argv[3:]:
        with open(sys.argv[2]) as fh:
            done = {s["name"]: s for s in json.load(fh)["shots"]} | done
    root["shots"] = [done[s["name"]] for s in root["shots"]]
    with open(sys.argv[2], "w") as fh:
        json.dump(root, fh, indent=1)


if __name__ == "__main__":
    main()
