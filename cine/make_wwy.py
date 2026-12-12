"""Writes cine/wwy.json: the shot list for the fireworks scene, recreated in the Tokyo world.

Five shots follow the camera work of the scene; positions are world blocks (x east, z south, y up; sea level
y = -96). The opening aerial gets a dense, seeded barrage along its flight path; the others are placed by hand.
Run: python cine/make_wwy.py
"""
import json
import math
import os
import random

rnd = random.Random(2019)

SHELLS = {
    "peony": {"shape": "peony", "r": 50, "scale": 2, "stars": 320, "star": 0.6, "rise": 2.0, "climb": 160},
    "chrys": {"shape": "peony", "r": 55, "scale": 2, "stars": 300, "star": 0.6, "streak": 22, "streak_life": 10, "rise": 2.2, "climb": 170},
    "small": {"shape": "peony", "r": 30, "scale": 2, "stars": 180, "star": 0.5, "streak": 12, "streak_life": 7, "rise": 1.8, "climb": 150},
    "figure": {"r": 18, "scale": 5, "star": 0.8, "rise": 2.0, "climb": 160},
    "huge": {"shape": "peony", "r": 70, "scale": 2.25, "stars": 560, "star": 0.9, "streak": 18, "streak_life": 9, "rise": 2.4, "climb": 220},
}

PALETTES = [["orange"], ["gold", "orange"], ["yellow"], ["lime", "yellow"], ["light_blue", "white"], ["pink", "orange"],
            ["magenta", "pink"], ["red", "white"], ["lime"], ["glow", "orange"], ["cyan", "white"], ["purple", "pink"], ["gold"]]
FIGURES = [("heart", ["pink"]), ("sun", ["yellow", "orange"]), ("sakura", ["pink", "white"]), ("smiley", ["yellow", "orange"]),
           ("cat", ["light_blue", "white"]), ("star", ["gold"]), ("teruteru", ["white", "red", "light_blue"]),
           ("umbrella", ["pink", "white", "red"]), ("saturn", ["orange", "light_blue"])]


ZODIAC = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]


def fw(use, t, at, colors, **kw):
    d = {"use": use, "t": round(t, 2), "at": [round(v, 1) for v in at]}
    if colors:
        d["colors"] = colors
    d.update(kw)
    return d


# ---------------------------------------------------------------- A: aerial through the barrage (24 s)
A_KEYS = [
    {"t": 0, "p": [-4590, 105, 796], "look": [-5219, -79, 19], "fov": 44},
    {"t": 3, "p": [-4640, 95, 720], "look": [-5230, -60, -40], "fov": 46},
    {"t": 6, "p": [-4720, 82, 610], "look": [-5260, -30, -90], "fov": 50},
    {"t": 10, "p": [-4880, 62, 470], "look": [-5420, 10, -160], "fov": 52},
    {"t": 14, "p": [-5080, 40, 300], "look": [-5640, 40, -260], "fov": 52},
    {"t": 18, "p": [-5300, 22, 130], "look": [-5800, 80, -300], "fov": 54},
    {"t": 24, "p": [-5600, 8, -90], "look": [-5900, 150, -330], "fov": 56},
]


def catmull(a, b, c, d, u):
    return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)


def cam(t):
    k = A_KEYS
    if t <= k[0]["t"]:
        return k[0]["p"], k[0]["look"]
    if t >= k[-1]["t"]:
        return k[-1]["p"], k[-1]["look"]
    i = 0
    while k[i + 1]["t"] < t:
        i += 1
    k0, k1, k2, k3 = k[max(0, i - 1)], k[i], k[i + 1], k[min(len(k) - 1, i + 2)]
    u = (t - k1["t"]) / (k2["t"] - k1["t"])
    p = [catmull(k0["p"][j], k1["p"][j], k2["p"][j], k3["p"][j], u) for j in range(3)]
    look = [catmull(k0["look"][j], k1["look"][j], k2["look"][j], k3["look"][j], u) for j in range(3)]
    return p, look


def basis(t):
    p, look = cam(t)
    f = [look[0] - p[0], 0, look[2] - p[2]]
    n = math.hypot(f[0], f[2])
    f = [f[0] / n, 0, f[2] / n]
    r = [-f[2], 0, f[0]]
    return p, f, r


def around(t, ahead, side, up):
    p, f, r = basis(t)
    return [p[0] + f[0] * ahead + r[0] * side, p[1] + up, p[2] + f[2] * ahead + r[2] * side]


def zodiac(t, at, name, width, kanji=False, yaw=30, **kw):
    """A zodiac shell: the 3D animal (cine/zodiac3d.py) turned `yaw` degrees toward the camera, or its kanji
    (cine/zodiac.py), about `width` blocks across."""
    file = f"shapes/{name}{'_kanji' if kanji else ''}.json"
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), file)) as fh:
        meta = json.load(fh)
    scale = width / max(meta["w"], meta["h"])
    if not kanji:
        kw["yaw"] = yaw
    return fw("figure", t, at, None, shape="image", file=file, scale=round(scale, 3), **kw)


A = []
t = 1.6
while t < 23.2:
    roll = rnd.random()
    if roll < 0.12:
        name, colors = FIGURES[len([x for x in A if "shape" in x and x["use"] == "figure"]) % len(FIGURES)]
        at = around(t + 0.8, rnd.uniform(240, 340), rnd.uniform(-120, 120), rnd.uniform(40, 110))
        A.append(fw("figure", t, at, colors, shape=name))
    else:
        use = "chrys" if roll < 0.62 else ("peony" if roll < 0.82 else "small")
        at = around(t + 0.6, rnd.uniform(70, 330), rnd.uniform(-200, 200), rnd.uniform(-10, 100))
        A.append(fw(use, t, at, rnd.choice(PALETTES)))
    t += rnd.uniform(0.25, 0.6)
# the twelve zodiac animals, in order, across the flight (cine/zodiac.py draws them)
zr = random.Random(12)
for i, name in enumerate(ZODIAC):
    tt = 1.8 + i * 1.75
    at = around(tt + 0.8, zr.uniform(280, 340), (-1) ** i * zr.uniform(40, 110), zr.uniform(25, 60))
    A.append(zodiac(tt, at, name, 130 if name == "dragon" else 95, yaw=25, star=0.4))
# fly-throughs: the camera passes right through these
for tt, colors in ((3.0, ["gold", "orange"]), (4.9, ["lime", "yellow"]), (9.6, ["light_blue", "white"]),
                   (10.4, ["pink", "orange"]), (17.0, ["lime"]), (18.6, ["orange"]), (20.6, ["gold"])):
    p, f, r = basis(tt + 0.7)
    at = [p[0] + f[0] * 25 + rnd.uniform(-15, 15), p[1] + rnd.uniform(-8, 8), p[2] + f[2] * 25 + rnd.uniform(-15, 15)]
    A.append(fw("chrys", tt, at, colors, star=0.25))
# rockets rising past the camera, then bursting overhead (film 40:12-40:16)
for i in range(7):
    tt = 14.2 + i * 0.22
    at = around(tt, rnd.uniform(60, 160), rnd.uniform(-90, 90), rnd.uniform(50, 90))
    A.append(fw("small", tt, at, rnd.choice(PALETTES), rise=3.2, climb=150, twinkle=i % 3 == 0))

# ---------------------------------------------------------------- B: the crowd at Jingu Stadium (4.8 s)
B = [
    fw("chrys", -0.4, [-4640, 110, 1000], ["gold"]),
    fw("chrys", 0.2, [-4700, 90, 960], ["glow"]),
    fw("small", 0.8, [-4560, 125, 1060], ["orange", "gold"]),
    fw("chrys", 1.5, [-4720, 100, 1020], ["gold"]),
    fw("chrys", 1.8, [-4640, 115, 1090], ["orange"]),
    fw("chrys", 2.1, [-4580, 95, 1150], ["gold", "orange"]),
    fw("chrys", 2.3, [-4800, 105, 990], ["gold"]),
    zodiac(2.6, [-4760, 120, 930], "ox", 170, star=0.6),
    fw("small", 3.1, [-4520, 140, 1180], ["magenta"], twinkle=True),
    fw("small", 3.6, [-4740, 80, 1000], ["lime"], twinkle=True),
    fw("small", 4.0, [-4660, 130, 1100], ["orange"]),
]

# ---------------------------------------------------------------- C: telephoto from the Mori Tower roof (3 s)
C_LOOK = [-4480, 330, 760]
C = [
    fw("huge", -0.4, [-4470, 330, 770], ["magenta", "pink"]),
    fw("figure", 0.3, [-4380, 400, 800], ["white"], shape="star", r=10, twinkle=True),
    fw("figure", 0.6, [-4560, 270, 720], ["pink", "white"], shape="sakura", r=12),
    fw("chrys", 1.0, [-4600, 410, 700], ["orange"]),
    fw("small", 1.6, [-4360, 280, 840], ["light_blue", "white"]),
    fw("chrys", 2.0, [-4520, 240, 740], ["orange", "gold"]),
]

# ---------------------------------------------------------------- D: low on the helipad (6.8 s)
D = [
    fw("huge", 0.4, [-4600, 430, 960], ["lime", "yellow"], r=100, scale=2.4, stars=700, star=3.0),
    fw("huge", 1.6, [-4620, 440, 940], ["blue", "gold"], shape="double", r=120, scale=2.4, stars=900, star=3.0),
    zodiac(2.8, [-4684, 450, 1045], "dragon", 520, yaw=20, star=1.6),
    zodiac(3.3, [-4400, 430, 850], "dragon", 260, kanji=True, star=1.8),
    fw("figure", 4.6, [-4600, 410, 900], ["white", "red", "light_blue"], shape="teruteru", r=34, scale=11, star=1.6),
]

# ---------------------------------------------------------------- E: Mori Tower and the stadium from Nishi-Azabu (7.2 s)
E = [
    zodiac(-0.6, [-4900, 200, 520], "tiger", 300, star=1.3),
    zodiac(0.4, [-4600, 170, 260], "rabbit", 230, star=1.3),
    zodiac(1.3, [-4760, 300, 380], "rooster", 240, star=1.3),
    fw("chrys", 2.2, [-4700, 170, 380], ["orange"]),
    zodiac(2.8, [-4620, 260, 300], "horse", 280, star=1.3),
    fw("chrys", 3.6, [-4820, 185, 460], ["red", "white"]),
    zodiac(4.6, [-4700, 220, 360], "monkey", 240, star=1.3),
    zodiac(5.0, [-4560, 250, 270], "monkey", 220, kanji=True, star=1.4),
    fw("chrys", 5.4, [-4580, 180, 300], ["gold"]),
    fw("small", 6.0, [-4760, 210, 400], ["magenta"]),
]

# helipad on the Mori Tower roof (roof surface y = 166), on the camera's line toward the fireworks
HC = [-3448, 166, 2309]
DRESS = [
    {"op": "clear", "a": [-3490, 167, 2245], "b": [-3378, 210, 2362]},
    {"op": "disc", "c": HC, "r": 15, "block": "minecraft:green_concrete"},
    {"op": "ring", "c": HC, "r0": 10.4, "r": 11.4, "block": "minecraft:yellow_concrete"},
    {"op": "box", "a": [HC[0] - 4, 166, HC[2] - 5], "b": [HC[0] - 3, 166, HC[2] + 5], "block": "minecraft:white_concrete"},
    {"op": "box", "a": [HC[0] + 3, 166, HC[2] - 5], "b": [HC[0] + 4, 166, HC[2] + 5], "block": "minecraft:white_concrete"},
    {"op": "box", "a": [HC[0] - 2, 166, HC[2] - 1], "b": [HC[0] + 2, 166, HC[2]], "block": "minecraft:white_concrete"},
    {"op": "ring", "c": HC, "r0": 18.6, "r": 19.4, "block": "minecraft:ochre_froglight"},
]

shots = [
    {"name": "A_aerial", "duration": 24.0, "time": 13800, "stills": [0.5, 3.4, 6.0, 9.5, 13.0, 16.0, 19.0, 22.5],
     "keys": A_KEYS, "fireworks": A},
    {"name": "B_crowd", "duration": 4.8, "time": 14000, "stills": [0.5, 2.5, 4.4],
     "keys": [{"t": 0, "p": [-4515, -63.3, 700], "look": [-4560, -36, 830], "fov": 55},
              {"t": 4.8, "p": [-4515.5, -63.3, 700.5], "look": [-4560, -35, 830], "fov": 55}], "fireworks": B},
    {"name": "C_reach", "duration": 3.0, "time": 14300, "min_px": 3.5, "proxy_beyond": 350, "stills": [0.6, 1.6, 2.6],
     "keys": [{"t": 0, "p": [-3440, 168.5, 2290], "look": C_LOOK, "fov": 12},
              {"t": 3, "p": [-3440, 168.5, 2290], "look": [C_LOOK[0] - 2, C_LOOK[1] - 2, C_LOOK[2] - 2], "fov": 12}], "fireworks": C},
    {"name": "D_helipad", "duration": 6.8, "time": 14300, "min_px": 5.0, "proxy_beyond": 300, "stills": [0.8, 2.0, 3.4, 4.6, 6.2],
     "keys": [{"t": 0, "p": [-3433, 170.5, 2333], "look": [-4440, 230, 860], "fov": 30},
              {"t": 6.8, "p": [-3433, 170.5, 2333], "look": [-4440, 229, 860], "fov": 30}], "fireworks": D},
    {"name": "E_skyline", "duration": 7.2, "time": 14300, "min_px": 3.5, "stills": [1.0, 3.5, 6.5],
     "keys": [{"t": 0, "p": [-3088, 150, 2593], "look": [-4744, 60, 373], "fov": 24},
              {"t": 7.2, "p": [-3091, 150, 2590], "look": [-4744, 60, 373], "fov": 24}], "fireworks": E},
]

root = {"world": "tokyo23-cine", "fps": 24, "tps": 4, "settle": 22, "min_px": 2.2, "proxy_beyond": 800,
        "clear_trees": [[-4600, -66, 670, -4455, -35, 815]], "dress": DRESS, "shells": SHELLS, "shots": shots}
with open(__file__.replace("make_wwy.py", "wwy.json"), "w") as fh:
    json.dump(root, fh, indent=1)
print("A shells:", len(A), "total:", sum(len(s["fireworks"]) for s in shots))
