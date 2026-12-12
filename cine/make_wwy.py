"""Writes cine/wwy.json: the shot list for the fireworks scene, recreated in the Tokyo world.

Five shots follow the camera work of the scene; positions are world blocks (x east, z south, y up; sea level
y = -96). Every burst is matched to one in the reference footage: when it bursts, where it sits on screen at a
reference moment (u, v: 0..1 from the top left), and how big it looks there (r: radius as a fraction of the frame
width). `roto` turns that back into a world position through this shot's camera, at a chosen distance.
A few bursts are swapped for 3D zodiac animals of the same size and place.

Run: python cine/make_wwy.py
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ASPECT = 16 / 9

# colours picked from the reference frames
ORANGE, GOLD, PALE, MINT, CYAN = "#F28A3A", "#F6C86E", "#FBE3A8", "#5FE3A1", "#6AD6F2"
SALMON, PINK, MAGENTA, RED, WHITE = "#F49A88", "#F07FB8", "#E060D0", "#F0584E", "#F4F2FF"
BLUE, PURPLE, LIME, AMBER = "#5A6CF0", "#A070F0", "#9BE86A", "#F4A848"

SHELLS = {
    # chrysanthemums: stars with long fading tails
    "chrys": {"shape": "peony", "stars": 260, "star": 0.4, "streak": 22, "streak_life": 16, "life": 3.4,
              "gravity": 1.3, "rise": 1.6, "climb": 140},
    # a fly-through: the camera passes inside it
    "pass": {"shape": "peony", "stars": 260, "star": 0.3, "streak": 18, "streak_life": 12, "life": 3.8,
             "rise": 1.2, "climb": 90},
    # small distant shells
    "small": {"shape": "peony", "stars": 120, "star": 0.4, "streak": 12, "streak_life": 10, "life": 2.8,
              "rise": 1.6, "climb": 140},
    # a few big twinkling stars (strobe / crossette look)
    "dots": {"shape": "peony", "stars": 36, "star": 0.9, "twinkle": True, "life": 2.0, "rise": 1.5, "climb": 120},
    # a few fat comets with long tails (the close-up)
    "comet": {"shape": "peony", "stars": 16, "star": 7.0, "streak": 30, "streak_life": 26, "life": 4.0,
              "drag": 0.94, "rise": 1.0, "climb": 100},
    # falling embers, slow and long-lived
    "embers": {"shape": "peony", "stars": 90, "star": 0.45, "streak": 3, "streak_life": 4, "life": 5.0,
               "drag": 0.93, "gravity": 0.6, "rise": 1.2, "climb": 100},
    "figure": {"star": 0.4, "life": 2.8, "rise": 1.6, "climb": 140},
}
# expansion: a star covers this share of its way out after dt seconds (velocity kept per tick = drag)
DEFAULT_DRAG = 0.91


def grow(dt, drag=DEFAULT_DRAG):
    return 1 - drag ** max(1.0, dt * 20)


# ---------------------------------------------------------------- camera (same interpolation as Cine.poseAt)
def _cr(a, b, c, d, u):
    return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)


def camera(keys, t):
    if len(keys) == 1 or t <= keys[0]["t"]:
        k = keys[0]
        return k["p"], k["look"], k["fov"]
    if t >= keys[-1]["t"]:
        k = keys[-1]
        return k["p"], k["look"], k["fov"]
    i = 0
    while keys[i + 1]["t"] < t:
        i += 1
    k0, k1, k2, k3 = keys[max(0, i - 1)], keys[i], keys[i + 1], keys[min(len(keys) - 1, i + 2)]
    u = (t - k1["t"]) / (k2["t"] - k1["t"])
    p = [_cr(k0["p"][j], k1["p"][j], k2["p"][j], k3["p"][j], u) for j in range(3)]
    look = [_cr(k0["look"][j], k1["look"][j], k2["look"][j], k3["look"][j], u) for j in range(3)]
    return p, look, _cr(k0["fov"], k1["fov"], k2["fov"], k3["fov"], u)


def _norm(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def basis(keys, t):
    p, look, fov = camera(keys, t)
    f = _norm([look[j] - p[j] for j in range(3)])
    r = _norm([-f[2], 0, f[0]])  # Minecraft: facing south (+z), screen right is west (-x)
    up = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    th = math.tan(math.radians(fov) / 2)
    return p, f, r, up, th * ASPECT, th


def roto(keys, t, tref, u, v, r, dist=None, R=None, drag=DEFAULT_DRAG):
    """World position and final radius of a burst at t that looks r (radius / frame width) at screen (u, v) at tref.
    Give the distance (dist) or the final radius (R); the other follows."""
    p, f, rt, up, tx, ty = basis(keys, tref)
    d = _norm([f[j] + rt[j] * (2 * u - 1) * tx + up[j] * (1 - 2 * v) * ty for j in range(3)])
    g = grow(tref - t, drag)
    width = lambda D: 2 * D * tx  # frame width in blocks at distance D
    if dist is None:
        dist = R * g / (r * width(1))
    if R is None:
        R = r * width(dist) / g
    return [p[j] + d[j] * dist for j in range(3)], R


def through(keys, t_pass, side=0.0, up_=0.0, ahead=0.0):
    """A point the camera flies through at t_pass, offset to its right / up / ahead."""
    p, f, r, up, _, _ = basis(keys, t_pass)
    return [p[j] + r[j] * side + up[j] * up_ + f[j] * ahead for j in range(3)]


def shell(use, t, at, R, colors, **kw):
    """A peony-type shell of final radius R blocks."""
    rv = max(4, min(120, int(round(R))))
    d = {"use": use, "t": round(t, 2), "at": [round(x, 1) for x in at], "r": rv, "scale": round(R / rv, 3),
         "colors": colors}
    d.update(kw)
    return d


# A shaped shell gets about one star every SPACING_PX pixels across its on-screen width: small shapes are resampled to
# fewer, bigger stars rather than clumping, big ones keep their detail. Stars are about half a cell wide.
SPACING_PX = 3.5
FRAME_W = 1920


def zodiac(t, at, name, width, yaw=0, px=None, **kw):
    """A 3D shape (a zodiac animal from cine/zodiac3d.py or a showcase shape from cine/shapes3d.py) about `width`
    blocks across. `yaw` turns its nose toward the camera; `pitch` (nose up) and `roll` (bank) tilt it first."""
    file = f"shapes/{name}.json"
    with open(os.path.join(HERE, file)) as fh:
        meta = json.load(fh)
    d = {"use": "figure", "t": round(t, 2), "at": [round(x, 1) for x in at], "shape": "image", "file": file,
         "scale": round(width / max(meta["w"], meta["h"]), 3), "yaw": yaw}
    if px:
        cells = int(max(28, min(240, px / SPACING_PX)))
        d["cells"] = cells
        d["star"] = round(0.55 * width / cells, 3)
    d.update(kw)
    return d


def R_(keys, t, tref, u, v, r, dist, use, colors, **kw):
    """A shell placed from the footage at a chosen distance."""
    drag = kw.get("drag", DEFAULT_DRAG)
    at, R = roto(keys, t, tref, u, v, r, dist=dist, drag=drag)
    return shell(use, t, at, R, colors, **kw)


def Z_(keys, t, tref, u, v, r, dist, name, **kw):
    """A shaped shell standing in for one of the film's bursts (same time, place and size, never an extra one): it
    looks 2r of the frame width across at tref."""
    at, _ = roto(keys, t, tref, u, v, r, dist=dist)
    tx = basis(keys, tref)[4]
    return zodiac(t, at, name, 2 * r * 2 * dist * tx, px=2 * r * FRAME_W, **kw)


def P_(keys, t, tref, u, v, r, t_pass, use, colors, **kw):
    """A shell the camera flies into: seen at (u, v) at tref, at the distance the camera covers by t_pass."""
    a, b = camera(keys, tref)[0], camera(keys, t_pass)[0]
    dist = math.sqrt(sum((a[j] - b[j]) ** 2 for j in range(3)))
    return R_(keys, t, tref, u, v, r, dist, use, colors, **kw)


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
K = A_KEYS
A = [
    # the opening: one small orange shell far ahead that the camera flies into
    P_(K, 1.9, 2.5, 0.71, 0.13, 0.22, 3.4, "pass", [ORANGE, AMBER], tail=10),
    # then a pale gold one to the left, flown through next
    P_(K, 3.3, 4.0, 0.18, 0.34, 0.18, 5.2, "pass", [PALE, GOLD]),
    Z_(K, 4.7, 5.0, 0.43, 0.07, 0.05, 160, "sun", pitch=14),
    # green with gold, flown through
    shell("pass", 5.7, through(K, 7.0, 4, 10), 40, [MINT, GOLD]),
    R_(K, 7.2, 7.5, 0.33, 0.50, 0.08, 140, "small", [WHITE], twinkle=True),
    # a sparse row of small shells along the horizon, and a long sparkling serpent above them: the dragon
    Z_(K, 7.6, 8.0, 0.18, 0.47, 0.045, 450, "torii", yaw=-28),
    Z_(K, 7.7, 8.0, 0.43, 0.55, 0.07, 380, "rabbit", yaw=205),
    Z_(K, 7.8, 8.0, 0.58, 0.45, 0.05, 450, "goat", yaw=-50),
    R_(K, 7.7, 8.0, 0.85, 0.45, 0.045, 450, "small", [GOLD]),
    R_(K, 8.2, 8.5, 0.38, 0.42, 0.03, 480, "small", [PINK]),
    R_(K, 8.6, 9.0, 0.06, 0.42, 0.035, 480, "small", [MINT]),
    R_(K, 8.6, 9.0, 0.18, 0.52, 0.07, 450, "small", [RED, SALMON]),
    Z_(K, 8.7, 9.0, 0.95, 0.45, 0.05, 450, "rat", yaw=230, pitch=-8),
    Z_(K, 8.4, 9.0, 0.58, 0.12, 0.30, 380, "dragon", yaw=15, pitch=8),
    R_(K, 9.2, 9.5, 0.42, 0.45, 0.05, 480, "small", [ORANGE]),
    Z_(K, 9.3, 9.5, 0.07, 0.45, 0.05, 450, "monkey", yaw=35),
    # cyan to the upper left and salmon pink above: both flown through
    P_(K, 10.0, 11.0, 0.05, 0.15, 0.35, 13.6, "pass", [CYAN, WHITE], life=4.6),
    P_(K, 10.3, 11.5, 0.60, 0.15, 0.18, 13.9, "pass", [SALMON, ORANGE], life=4.6),
    # their streaks still fill the top of the frame as the camera comes out (13-14 s)
    R_(K, 12.4, 13.5, 0.30, 0.20, 0.45, 70, "pass", [CYAN, WHITE], life=3.6),
    R_(K, 12.6, 13.5, 0.78, 0.18, 0.35, 80, "pass", [SALMON, ORANGE], life=3.6),
    Z_(K, 10.1, 10.5, 0.43, 0.50, 0.05, 600, "tokyo_tower", yaw=20),
    Z_(K, 10.2, 10.5, 0.78, 0.45, 0.04, 600, "tiger", yaw=160, pitch=10),
    # four rockets climb with long gold tails and burst one after another
    R_(K, 15.9, 16.5, 0.05, 0.12, 0.15, 200, "chrys", [SALMON, PINK], rise=1.8, climb=210, tail=18, rocket=GOLD, rocket_size=1.2),
    R_(K, 16.3, 17.0, 0.45, 0.20, 0.15, 230, "chrys", [WHITE, CYAN], rise=1.9, climb=220, tail=18, rocket=GOLD, rocket_size=1.2),
    R_(K, 16.7, 17.0, 0.65, 0.10, 0.12, 260, "chrys", [MINT], rise=2.0, climb=230, tail=18, rocket=GOLD, rocket_size=1.2),
    R_(K, 16.8, 17.0, 0.82, 0.10, 0.05, 300, "small", [PALE], rise=2.0, climb=230, tail=18, rocket=GOLD, rocket_size=1.2),
    # the barrage across the top, then its embers falling
    R_(K, 16.9, 17.5, 0.15, 0.10, 0.10, 260, "chrys", [PINK, RED]),
    Z_(K, 17.0, 17.5, 0.30, 0.12, 0.08, 280, "horse", yaw=-30, pitch=12),
    R_(K, 17.0, 17.5, 0.55, 0.15, 0.06, 280, "dots", [GOLD]),
    Z_(K, 17.1, 17.5, 0.60, 0.32, 0.05, 260, "butterfly", yaw=25, pitch=-20),
    R_(K, 17.2, 17.5, 0.92, 0.12, 0.08, 300, "small", [PALE]),
    R_(K, 17.3, 17.8, 0.45, 0.25, 0.10, 160, "embers", [RED, CYAN, MINT]),
    R_(K, 17.6, 18.2, 0.70, 0.35, 0.10, 160, "embers", [RED, WHITE, MINT]),
    # smaller shells ahead as the camera nears the towers
    Z_(K, 19.3, 19.5, 0.36, 0.20, 0.05, 320, "crane", yaw=200, pitch=8),
    Z_(K, 19.8, 20.5, 0.82, 0.33, 0.15, 170, "koi", pitch=30),
    P_(K, 19.7, 20.5, 0.20, 0.10, 0.40, 21.0, "pass", [MINT]),
    Z_(K, 20.2, 20.5, 0.40, 0.10, 0.12, 160, "galaxy", yaw=25, pitch=-20),
    R_(K, 21.1, 21.5, 0.45, 0.10, 0.15, 150, "chrys", [AMBER, GOLD]),
    Z_(K, 21.7, 22.0, 0.15, 0.20, 0.06, 250, "sakura", yaw=-20, pitch=-10),
    R_(K, 21.7, 22.0, 0.55, 0.08, 0.06, 250, "small", [GOLD]),
    Z_(K, 21.8, 22.5, 0.75, 0.55, 0.30, 60, "helix", pitch=25),
    R_(K, 22.2, 23.0, 0.17, 0.25, 0.25, 120, "chrys", [AMBER, GOLD]),
    Z_(K, 22.2, 23.0, 0.60, 0.13, 0.20, 130, "ox", yaw=210),
]

# ---------------------------------------------------------------- B: the crowd at Jingu Stadium (4.8 s)
B_KEYS = [{"t": 0, "p": [-4515, -63.3, 700], "look": [-4560, -36, 830], "fov": 55},
          {"t": 4.8, "p": [-4515.5, -63.3, 700.5], "look": [-4560, -35, 830], "fov": 55}]
K = B_KEYS
B = [
    # four gold-orange chrysanthemums in a row
    R_(K, 0.55, 2.0, 0.41, 0.28, 0.086, 320, "chrys", [AMBER, GOLD], life=4.2, stars=320, streak=70),
    R_(K, 0.85, 2.0, 0.50, 0.11, 0.090, 340, "chrys", [AMBER, GOLD], life=4.2, stars=320, streak=70),
    R_(K, 0.95, 2.0, 0.71, 0.22, 0.070, 340, "chrys", [ORANGE, AMBER], life=4.2, stars=320, streak=70),
    R_(K, 1.15, 2.0, 0.84, 0.24, 0.065, 360, "chrys", [ORANGE, AMBER], life=4.2, stars=320, streak=70),
    # then small coloured ones to the left and middle
    Z_(K, 2.6, 3.0, 0.17, 0.16, 0.035, 340, "storm", yaw=20),
    R_(K, 2.8, 3.0, 0.10, 0.28, 0.03, 340, "dots", [GOLD]),
    R_(K, 2.9, 3.2, 0.20, 0.32, 0.035, 340, "dots", [PINK]),
    Z_(K, 3.1, 3.5, 0.23, 0.50, 0.035, 300, "jellyfish", pitch=-15),
    Z_(K, 3.4, 3.75, 0.48, 0.36, 0.03, 340, "umbrella", pitch=20),
    R_(K, 3.6, 3.75, 0.60, 0.24, 0.025, 340, "dots", [PALE]),
    R_(K, 3.85, 4.0, 0.62, 0.19, 0.035, 360, "dots", [LIME, GOLD]),
    Z_(K, 3.9, 4.25, 0.67, 0.36, 0.035, 340, "rainbow", yaw=15),
]

# ---------------------------------------------------------------- C: telephoto close-up (3 s)
C_LOOK = [-4480, 520, 760]
C_KEYS = [{"t": 0, "p": [-3440, 168.5, 2290], "look": C_LOOK, "fov": 12},
          {"t": 3, "p": [-3440, 168.5, 2290], "look": [C_LOOK[0] - 2, C_LOOK[1] - 2, C_LOOK[2] - 2], "fov": 12}]
K = C_KEYS
C = [
    # the big one: fat orange comets with magenta dots scattered between them
    R_(K, -0.1, 1.0, 0.50, 0.42, 0.33, 1800, "comet", [AMBER]),
    R_(K, -0.05, 1.0, 0.50, 0.42, 0.40, 1820, "dots", [MAGENTA], stars=70, star=4.5, life=3.6),
    Z_(K, 0.75, 1.25, 0.07, 0.15, 0.10, 1900, "planet", yaw=20, pitch=10),
    R_(K, 0.6, 1.25, 0.18, 0.72, 0.09, 1750, "comet", [PALE, MINT]),
    R_(K, 1.3, 2.0, 0.90, 0.10, 0.12, 1900, "comet", [AMBER]),
    R_(K, 1.4, 2.25, 0.15, 0.75, 0.15, 1700, "comet", [AMBER, MINT]),
]

# ---------------------------------------------------------------- D: low on the helipad (7.7 s): one colour-changing shell
D_KEYS = [{"t": 0, "p": [-3433, 170.5, 2333], "look": [-4440, 230, 860], "fov": 30},
          {"t": 7.7, "p": [-3433, 170.5, 2333], "look": [-4440, 229, 860], "fov": 30}]
K = D_KEYS
HENKA_OUT = [[0, "#FFD0E8"], [0.2, "#7CF07A"], [1.75, "#5070F5"], [4.1, "#A860F0"], [4.7, "#F0508C"]]
HENKA_CORE = [[0, "#FFD0E8"], [0.2, "#7CF07A"], [1.75, "#5878F0"], [2.1, "#FFD27A"], [3.5, "#F0A070"],
              [4.1, "#A860F0"], [4.7, "#F0508C"]]
D = [
    R_(K, 0.0, 5.0, 0.50, 0.25, 0.21, 1500, "chrys", [PINK, PALE], stars=1300, star=3.0, streak=26, streak_life=10,
       life=6.8, drag=0.96, gravity=0.3, henka=[HENKA_OUT, HENKA_CORE], rise=0.6, climb=60),
]

# ---------------------------------------------------------------- E: Mori Tower and the stadium (6.3 s)
E_KEYS = [{"t": 0, "p": [-3088, 150, 2593], "look": [-4744, 60, 373], "fov": 24},
          {"t": 6.3, "p": [-3091, 150, 2590], "look": [-4744, 60, 373], "fov": 24}]
K = E_KEYS
EF = 2700  # the stadium's distance
E = [
    Z_(K, -0.3, 0.6, 0.38, 0.39, 0.04, EF, "snake", yaw=140),
    Z_(K, 0.0, 1.1, 0.63, 0.37, 0.05, EF, "pig", yaw=-40),
    R_(K, 0.9, 1.1, 0.46, 0.48, 0.025, EF, "small", [ORANGE]),
    Z_(K, 1.8, 2.1, 0.47, 0.47, 0.03, EF, "wireframe", yaw=35, pitch=20),
    R_(K, 2.0, 2.6, 0.52, 0.35, 0.015, EF, "dots", [ORANGE]),
    R_(K, 2.4, 2.6, 0.41, 0.46, 0.015, EF, "dots", [GOLD]),
    R_(K, 2.4, 2.6, 0.59, 0.51, 0.015, EF, "dots", [GOLD]),
    R_(K, 2.9, 3.1, 0.41, 0.46, 0.03, EF, "small", [PALE]),
    R_(K, 3.0, 3.1, 0.52, 0.51, 0.02, EF, "dots", [ORANGE]),
    R_(K, 3.1, 3.1, 0.60, 0.51, 0.02, EF, "dots", [ORANGE]),
    Z_(K, 3.4, 4.1, 0.42, 0.47, 0.045, EF, "rooster", yaw=200),
    R_(K, 3.5, 4.1, 0.62, 0.41, 0.03, EF, "small", [ORANGE]),
    R_(K, 3.8, 4.1, 0.50, 0.52, 0.025, EF, "small", [ORANGE], stars=60, streak=14),
    R_(K, 3.9, 4.1, 0.56, 0.52, 0.025, EF, "small", [ORANGE], stars=60, streak=14),
    R_(K, 4.0, 4.1, 0.62, 0.52, 0.025, EF, "small", [AMBER], stars=60, streak=14),
    Z_(K, 4.4, 5.1, 0.63, 0.42, 0.04, EF, "dog", yaw=30),
    R_(K, 4.6, 5.1, 0.55, 0.50, 0.025, EF, "small", [ORANGE], stars=60, streak=14),
    R_(K, 4.8, 5.1, 0.60, 0.50, 0.025, EF, "small", [AMBER], stars=60, streak=14),
]

# ================================================================ our own scenes around Tokyo (no film reference)
# Bursts are placed by where they should appear on screen: (u, v) from the top left, radius r as a share of the frame
# width, at distance dist, judged at t + 0.6 s. About two bursts a second, with two or three shaped shells per scene.

def orbit(tx, tz, bearing, dist, height, ground=-63):
    """A camera position `dist` blocks from (tx, tz) toward compass `bearing`, `height` above the street."""
    b = math.radians(bearing)
    return [round(tx + dist * math.sin(b), 1), ground + height, round(tz - dist * math.cos(b), 1)]


def B_(keys, t, u, v, r, dist, use, colors, **kw):
    return R_(keys, t, t + 0.6, u, v, r, dist, use, colors, **kw)


def S_(keys, t, u, v, r, dist, name, **kw):
    return Z_(keys, t, t + 0.6, u, v, r, dist, name, **kw)


# ---------------------------------------------------------------- F: Shibuya, looking up past the towers (10 s)
F_KEYS = [{"t": 0, "p": [-6079, -60.5, 2381], "look": [-5860, 40, 2516], "fov": 60},
          {"t": 10, "p": [-6066, -60, 2392], "look": [-5860, 62, 2516], "fov": 58}]
K = F_KEYS
F = [
    B_(K, 0.3, 0.55, 0.16, 0.06, 600, "small", [PINK]),
    B_(K, 0.8, 0.30, 0.12, 0.10, 650, "chrys", [GOLD, PALE]),
    B_(K, 1.6, 0.78, 0.18, 0.05, 700, "small", [CYAN]),
    S_(K, 2.2, 0.62, 0.26, 0.12, 520, "maneki_neko", yaw=-20),
    B_(K, 3.0, 0.40, 0.28, 0.05, 550, "dots", [MAGENTA]),
    B_(K, 3.6, 0.20, 0.10, 0.09, 700, "chrys", [ORANGE, GOLD]),
    B_(K, 4.6, 0.82, 0.25, 0.05, 600, "small", [MINT]),
    B_(K, 5.2, 0.50, 0.08, 0.10, 650, "chrys", [PINK, PALE]),
    S_(K, 6.0, 0.28, 0.22, 0.11, 520, "heart", yaw=15, pitch=8),
    B_(K, 6.8, 0.84, 0.14, 0.05, 700, "small", [GOLD]),
    B_(K, 7.5, 0.55, 0.30, 0.05, 600, "dots", [CYAN]),
    B_(K, 8.2, 0.68, 0.10, 0.09, 650, "chrys", [SALMON, ORANGE]),
    B_(K, 8.9, 0.36, 0.06, 0.05, 700, "small", [WHITE], twinkle=True),
]

# ---------------------------------------------------------------- G: West Shinjuku, a crane rising past the towers (12 s)
G_KEYS = [{"t": 0, "p": [-7050, -10, -800], "look": [-6000, 55, -800], "fov": 55},
          {"t": 6, "p": [-7035, 45, -805], "look": [-6000, 75, -805], "fov": 55},
          {"t": 12, "p": [-7020, 110, -810], "look": [-6000, 90, -810], "fov": 55}]
K = G_KEYS
G = [
    B_(K, 0.4, 0.65, 0.15, 0.10, 1100, "chrys", [MINT, GOLD]),
    B_(K, 1.2, 0.86, 0.25, 0.05, 1200, "small", [ORANGE]),
    S_(K, 2.0, 0.42, 0.23, 0.11, 1050, "snowflake", pitch=15),
    B_(K, 3.0, 0.20, 0.12, 0.10, 1200, "chrys", [CYAN, WHITE]),
    B_(K, 3.8, 0.72, 0.30, 0.05, 1100, "dots", [PINK]),
    S_(K, 4.8, 0.66, 0.18, 0.10, 1000, "knot", yaw=30, pitch=20),
    B_(K, 5.6, 0.28, 0.30, 0.05, 1100, "small", [GOLD]),
    B_(K, 6.3, 0.82, 0.10, 0.09, 1200, "chrys", [AMBER, GOLD]),
    S_(K, 7.2, 0.60, 0.26, 0.12, 1000, "dragonfly", yaw=20, pitch=-15),
    B_(K, 8.2, 0.82, 0.34, 0.05, 1100, "dots", [MINT]),
    B_(K, 8.9, 0.55, 0.08, 0.12, 1200, "chrys", [SALMON, PINK]),
    B_(K, 9.7, 0.14, 0.24, 0.05, 1100, "small", [WHITE], twinkle=True),
    B_(K, 10.4, 0.76, 0.22, 0.06, 1100, "small", [PURPLE, BLUE]),
    B_(K, 11.0, 0.40, 0.12, 0.10, 1200, "chrys", [GOLD, PALE]),
]

# ---------------------------------------------------------------- H: Tokyo Bay, low over the water by Rainbow Bridge (14 s)
H_KEYS = [{"t": 0, "p": orbit(-350, 4963, 137, 900, 12), "look": [-520, 20, 4790], "fov": 45},
          {"t": 14, "p": orbit(-350, 4963, 129, 840, 16), "look": [-520, 26, 4790], "fov": 45}]
K = H_KEYS
H = [
    B_(K, 0.4, 0.35, 0.28, 0.10, 700, "chrys", [GOLD, PALE]),
    B_(K, 1.0, 0.62, 0.26, 0.10, 750, "chrys", [PALE, GOLD]),
    S_(K, 1.8, 0.50, 0.28, 0.14, 650, "wave"),
    B_(K, 2.9, 0.18, 0.34, 0.05, 800, "small", [CYAN]),
    B_(K, 3.5, 0.82, 0.32, 0.05, 800, "small", [MINT]),
    S_(K, 4.4, 0.36, 0.26, 0.15, 650, "whale", yaw=-15, pitch=15),
    B_(K, 5.5, 0.72, 0.20, 0.06, 800, "dots", [BLUE]),
    B_(K, 6.2, 0.22, 0.20, 0.12, 750, "chrys", [CYAN, WHITE]),
    S_(K, 7.2, 0.68, 0.28, 0.13, 700, "ferris_wheel", yaw=20),
    B_(K, 8.2, 0.45, 0.16, 0.05, 800, "small", [PINK]),
    B_(K, 8.8, 0.14, 0.26, 0.11, 750, "chrys", [AMBER, GOLD]),
    B_(K, 9.6, 0.55, 0.34, 0.05, 800, "dots", [MAGENTA]),
    B_(K, 10.3, 0.86, 0.22, 0.05, 800, "small", [GOLD]),
    B_(K, 11.0, 0.40, 0.18, 0.12, 750, "chrys", [MINT, CYAN]),
    B_(K, 11.9, 0.66, 0.30, 0.05, 800, "small", [ORANGE]),
    B_(K, 12.6, 0.28, 0.32, 0.05, 800, "small", [WHITE], twinkle=True),
]

# ---------------------------------------------------------------- I: Tokyo Tower from the northwest, slow orbit (14 s)
TT = (-1969, 2510)
I_KEYS = [{"t": 0, "p": orbit(*TT, 314, 460, 118), "look": [TT[0], 70, TT[1]], "fov": 45},
          {"t": 14, "p": orbit(*TT, 330, 440, 128), "look": [TT[0], 90, TT[1]], "fov": 45}]
K = I_KEYS
I = [
    B_(K, 0.3, 0.28, 0.15, 0.10, 800, "chrys", [ORANGE, GOLD]),
    B_(K, 1.0, 0.72, 0.20, 0.05, 900, "small", [PALE]),
    S_(K, 1.7, 0.72, 0.16, 0.11, 750, "sensu", pitch=-10),
    B_(K, 2.7, 0.24, 0.26, 0.10, 850, "chrys", [RED, SALMON]),
    B_(K, 3.4, 0.40, 0.08, 0.05, 900, "dots", [GOLD]),
    B_(K, 4.1, 0.86, 0.30, 0.05, 900, "small", [CYAN]),
    S_(K, 4.9, 0.28, 0.27, 0.13, 750, "kiku", yaw=-15),
    B_(K, 5.9, 0.76, 0.12, 0.11, 850, "chrys", [PINK, PALE]),
    B_(K, 6.7, 0.62, 0.28, 0.05, 900, "dots", [MINT]),
    B_(K, 7.4, 0.14, 0.30, 0.05, 900, "small", [ORANGE]),
    S_(K, 8.2, 0.68, 0.26, 0.12, 750, "jellyfish", pitch=-10),
    B_(K, 9.1, 0.30, 0.10, 0.12, 850, "chrys", [WHITE, CYAN]),
    B_(K, 9.9, 0.86, 0.22, 0.05, 900, "small", [GOLD]),
    B_(K, 10.6, 0.42, 0.30, 0.05, 900, "dots", [PINK]),
    B_(K, 11.4, 0.72, 0.10, 0.11, 850, "chrys", [AMBER, GOLD]),
    B_(K, 12.3, 0.20, 0.20, 0.05, 900, "small", [MINT]),
]

# ---------------------------------------------------------------- J: the Sumida River fireworks, Skytree on the right (14 s)
J_KEYS = [{"t": 0, "p": [2600, -45, -2800], "look": [3500, 60, -3500], "fov": 55},
          {"t": 14, "p": [2690, -42, -2950], "look": [3550, 70, -3600], "fov": 55}]
K = J_KEYS
J = [
    B_(K, 0.4, 0.35, 0.25, 0.10, 800, "chrys", [GOLD, PALE]),
    B_(K, 1.2, 0.15, 0.30, 0.05, 900, "small", [ORANGE]),
    S_(K, 1.9, 0.40, 0.28, 0.12, 700, "lanterns", yaw=10),
    B_(K, 2.9, 0.20, 0.18, 0.10, 900, "chrys", [PINK, PALE]),
    B_(K, 3.7, 0.55, 0.20, 0.05, 900, "dots", [MINT]),
    B_(K, 4.4, 0.60, 0.10, 0.05, 1000, "small", [CYAN]),
    S_(K, 5.1, 0.28, 0.22, 0.12, 750, "koi", pitch=25),
    B_(K, 6.0, 0.55, 0.12, 0.11, 900, "chrys", [AMBER, GOLD]),
    B_(K, 6.8, 0.10, 0.25, 0.05, 900, "small", [SALMON]),
    B_(K, 7.6, 0.45, 0.32, 0.05, 900, "dots", [GOLD]),
    S_(K, 8.4, 0.46, 0.30, 0.11, 750, "crane", yaw=200, pitch=4),
    B_(K, 9.4, 0.20, 0.10, 0.12, 900, "chrys", [MINT, WHITE]),
    B_(K, 10.2, 0.62, 0.28, 0.05, 900, "small", [PINK]),
    B_(K, 11.0, 0.38, 0.15, 0.11, 900, "chrys", [ORANGE, GOLD]),
    B_(K, 11.8, 0.25, 0.30, 0.05, 900, "dots", [MAGENTA]),
    B_(K, 12.6, 0.55, 0.25, 0.05, 900, "small", [GOLD]),
]

# ---------------------------------------------------------------- K: the finale, pulling back from Tokyo Tower (20 s)
K_KEYS = [{"t": 0, "p": orbit(*TT, 150, 330, 110), "look": [TT[0], 100, TT[1]], "fov": 50},
          {"t": 10, "p": orbit(*TT, 155, 480, 150), "look": [TT[0], 108, TT[1]], "fov": 50},
          {"t": 20, "p": orbit(*TT, 160, 650, 185), "look": [TT[0], 112, TT[1]], "fov": 50}]
K = K_KEYS
HENKA_FIN = [[0, "#FFE8B0"], [0.3, "#F8C048"], [1.6, "#F07FB8"], [3.0, "#5A6CF0"], [4.2, "#F4F2FF"]]
# bursts brought in to ~60% distance: the same place and size on screen, but low enough to stay clear of the
# clouds, which otherwise blot high bursts seen against the dark north-west sky
FIN = [
    B_(K, 0.3, 0.28, 0.15, 0.10, 434, "chrys", [GOLD, PALE]),
    B_(K, 1.0, 0.72, 0.18, 0.10, 465, "chrys", [PINK, PALE]),
    B_(K, 1.8, 0.15, 0.30, 0.05, 496, "small", [CYAN]),
    B_(K, 2.4, 0.86, 0.30, 0.05, 496, "small", [MINT]),
    B_(K, 3.0, 0.50, 0.08, 0.05, 496, "dots", [GOLD]),
    S_(K, 3.8, 0.30, 0.18, 0.20, 496, "dragon", yaw=15, pitch=8),
    B_(K, 5.0, 0.76, 0.12, 0.11, 496, "chrys", [AMBER, GOLD]),
    B_(K, 5.8, 0.22, 0.32, 0.10, 496, "chrys", [CYAN, WHITE]),
    B_(K, 6.5, 0.62, 0.26, 0.05, 496, "small", [ORANGE]),
    B_(K, 6.7, 0.40, 0.30, 0.05, 496, "small", [PINK]),
    B_(K, 7.3, 0.82, 0.30, 0.05, 496, "dots", [MAGENTA]),
    B_(K, 7.7, 0.50, 0.12, 0.09, 496, "chrys", [GOLD, AMBER]),
    B_(K, 8.0, 0.15, 0.12, 0.11, 496, "chrys", [SALMON, PINK]),
    B_(K, 8.4, 0.85, 0.20, 0.06, 496, "small", [CYAN, WHITE]),
    S_(K, 9.0, 0.60, 0.36, 0.17, 465, "phoenix"),
    B_(K, 10.5, 0.28, 0.10, 0.12, 496, "chrys", [GOLD, PALE]),
    B_(K, 10.8, 0.86, 0.20, 0.10, 496, "chrys", [MINT]),
    B_(K, 11.5, 0.45, 0.32, 0.05, 496, "small", [PALE], twinkle=True),
    B_(K, 11.8, 0.20, 0.28, 0.05, 496, "small", [PINK]),
    S_(K, 12.4, 0.34, 0.27, 0.13, 465, "sun", pitch=14),
    B_(K, 13.0, 0.72, 0.10, 0.12, 496, "chrys", [WHITE, CYAN]),
    B_(K, 13.6, 0.15, 0.20, 0.11, 496, "chrys", [ORANGE, GOLD]),
    # the closing barrage across the sky, then one great colour-changing shell
    B_(K, 14.2, 0.10, 0.14, 0.10, 496, "chrys", [PINK, PALE]),
    B_(K, 14.35, 0.30, 0.08, 0.10, 496, "chrys", [GOLD]),
    B_(K, 14.5, 0.50, 0.12, 0.10, 496, "chrys", [CYAN, WHITE]),
    B_(K, 14.65, 0.70, 0.08, 0.10, 496, "chrys", [AMBER, GOLD]),
    B_(K, 14.8, 0.90, 0.14, 0.10, 496, "chrys", [MINT, GOLD]),
    B_(K, 15.4, 0.50, 0.18, 0.30, 527, "chrys", [PALE, GOLD], stars=900, star=1.2, streak=26, streak_life=10,
       life=5.0, drag=0.95, gravity=0.4, henka=HENKA_FIN),
    B_(K, 16.2, 0.25, 0.30, 0.05, 496, "dots", [GOLD]),
    B_(K, 16.4, 0.75, 0.30, 0.05, 496, "dots", [GOLD]),
    B_(K, 17.0, 0.35, 0.22, 0.15, 372, "embers", [GOLD, WHITE, PALE]),
    B_(K, 17.2, 0.65, 0.22, 0.15, 372, "embers", [GOLD, WHITE, PALE]),
    B_(K, 18.2, 0.50, 0.10, 0.05, 496, "small", [WHITE], twinkle=True),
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
    {"name": "A_aerial", "duration": 24.0, "time": 13800, "max_px": 7,
     "stills": [2.5, 4.0, 6.5, 9.0, 11.0, 13.5, 16.5, 17.5, 20.5, 23.0], "keys": A_KEYS, "fireworks": A},
    {"name": "B_crowd", "duration": 4.8, "time": 14000, "max_px": 6, "stills": [1.0, 2.0, 3.0, 4.0],
     "keys": B_KEYS, "fireworks": B},
    {"name": "C_reach", "duration": 3.0, "time": 14300, "min_px": 4, "max_px": 34, "proxy_beyond": 350,
     "stills": [0.5, 1.5, 2.5], "keys": C_KEYS, "fireworks": C},
    {"name": "D_helipad", "duration": 7.7, "time": 14300, "min_px": 4.5, "max_px": 10, "proxy_beyond": 180,
     "stills": [0.5, 1.5, 2.5, 3.5, 4.5, 5.0, 6.5], "keys": D_KEYS, "fireworks": D},
    {"name": "E_skyline", "duration": 6.3, "time": 14300, "min_px": 2.5, "max_px": 6,
     "stills": [0.6, 2.1, 3.1, 4.1, 5.6], "keys": E_KEYS, "fireworks": E},
    # our own scenes
    {"name": "F_shibuya", "duration": 10.0, "time": 14300, "max_px": 7, "stills": [1.5, 3.4, 7.0, 9.0],
     "keys": F_KEYS, "fireworks": F},
    {"name": "G_shinjuku", "duration": 12.0, "time": 14300, "max_px": 7, "stills": [1.5, 3.0, 6.0, 8.5, 11.5],
     "keys": G_KEYS, "fireworks": G},
    {"name": "H_bay", "duration": 14.0, "time": 14300, "max_px": 7, "stills": [1.5, 3.0, 5.5, 8.5, 12.0],
     "keys": H_KEYS, "fireworks": H},
    {"name": "I_tower", "duration": 14.0, "time": 14300, "max_px": 7, "stills": [1.5, 3.0, 6.0, 9.5, 12.5],
     "keys": I_KEYS, "fireworks": I},
    {"name": "J_sumida", "duration": 14.0, "time": 14300, "max_px": 7, "stills": [1.5, 3.0, 6.5, 9.5, 12.5],
     "keys": J_KEYS, "fireworks": J},
    {"name": "K_finale", "duration": 20.0, "time": 14300, "max_px": 7,
     "stills": [2.0, 5.0, 8.0, 10.5, 13.5, 15.5, 17.5, 19.5], "keys": K_KEYS, "fireworks": FIN},
]

root = {"world": "tokyo23-cine", "fps": 24, "tps": 4, "settle": 22, "min_px": 2.2, "max_px": 8, "proxy_beyond": 800,
        "clear_trees": [[-4600, -66, 670, -4455, -35, 815]], "dress": DRESS, "shells": SHELLS, "shots": shots}
with open(os.path.join(HERE, "wwy.json"), "w") as fh:
    json.dump(root, fh, indent=1)
print("shells per shot:", {s["name"]: len(s["fireworks"]) for s in shots})
