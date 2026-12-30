"""The shapes only the wide version has, made anew like those in figures.py (what the film showed is written there):
deep colours, black stars for black, faces turned to the viewer, and relief instead of flat boards. Written by cine/shapes3d.py.
"""
import math

import numpy as np

import sculpt
from figures import Frame, deep, leg, poly, smooth, solid, unit
from sculpt import Model
from shapes3d import INK, Pal, points_at


def pillow(m, points, thick, color, blend=0.0, z=0.0):
    """A flat outline (x, y) blown up like a cushion, `thick` deep to either side of z."""
    out = poly(points)
    pts = np.array(points, float)

    def sdf(X, Y, Z):
        return np.hypot(np.maximum(out(X, Y) + thick, 0), Z - z) - thick
    m.parts.append(sculpt.Part(np.array([*pts.min(axis=0), z - thick]), np.array([*pts.max(axis=0), z + thick]), sdf, color, blend))


def turned(m, radius, low, high, color, squash=1.0, blend=0.0, at=(0, 0, 0)):
    """What a lathe makes: radius(height) round an upright axis, `squash` times as deep as it is wide."""
    x0, y0, z0 = at
    big = float(np.max(radius(np.linspace(low, high, 60))))

    def sdf(X, Y, Z):
        r = np.hypot(X - x0, (Z - z0) / squash)
        return np.maximum((r - radius(np.clip(Y - y0, low, high))) * 0.8, np.maximum(low - (Y - y0), (Y - y0) - high))
    m.parts.append(sculpt.Part(np.array([x0 - big, y0 + low, z0 - big * squash]), np.array([x0 + big, y0 + high, z0 + big * squash]), sdf, color, blend))


# ------------------------------------------------------------------------------------------------ signs
def star():
    """A faceted golden star, each point folded into a light and a dark half, small sparkles round it."""
    def draw(p, pal):
        LIGHT, DARK, EDGE, SPARK, BLUE = pal("#F8B408"), pal("#C86404"), pal("#FFE070"), pal("#F0E8D0"), pal("#50B8F0")
        R, r = 40, 17
        at = lambda k, q: (q * math.sin(math.pi * k / 5), q * math.cos(math.pi * k / 5), 0)
        for z in (-11, 11):
            for k in range(10):
                a, b = at(k, R if k % 2 == 0 else r), at(k + 1, r if k % 2 == 0 else R)
                p.tri((0, 0, z), a, b, LIGHT if k % 2 else DARK, EDGE if z < 0 else None)
        for x, y, s, c in ((-40, 30, 6, SPARK), (42, 26, 5, BLUE), (-46, -8, 4, BLUE), (47, -12, 6, SPARK), (-34, -40, 5, SPARK), (36, -42, 4, BLUE), (25, 44, 4, SPARK), (0, -34, 4, SPARK)):
            for dx, dy in ((1, 0), (0, 1)):
                p.line((x - s * dx, y - s * dy, 0), (x + s * dx, y + s * dy, 0), c, 0.6)
            p.ball((x, y, 0), 1.3, c)
    return points_at(draw, 13000, 0.7)


def heart():
    """A plump red heart with a gleam, Cupid's golden arrow through it."""
    pal = Pal()
    RED, GLEAM, GOLD, HEAD, FEATHER, BLUE = pal("#D80C28"), pal("#FFA0B8"), pal("#F8A808"), pal("#FFD848"), pal("#D8D4DC"), pal("#4888E0")
    m = Model("heart")
    a = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    pillow(m, list(zip(27 * np.sin(a) ** 3, 1.7 * (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) + 3)), 13, RED)
    m.paint(lambda X, Y, Z: (Z < 0) & (((X + 15 - 0.5 * (Y - 14)) / 3.0) ** 2 + ((Y - 14) / 6.5) ** 2 < 1), GLEAM)
    way = unit((0.86, 0.46, -0.22))
    at = lambda k: tuple(way * k)
    m.cone(at(-52), at(48), 1.7, 1.7, GOLD, 0)
    m.cone(at(46), at(60), 6.0, 0.8, HEAD, 0)
    up = unit(np.cross(way, (0, 0, 1)))
    for sd in (-1, 1):
        for k in range(5):
            b = way * (-52 + 3.6 * k)
            m.cone(b, b + up * 9 * sd - way * 6.5, 1.6, 0.9, BLUE if k % 2 else FEATHER, 0)
    return deep(solid(m, pal, 15000))


def music_notes():
    """A beamed pair in gold, a magenta quaver and a blue one."""
    pal = Pal()
    GOLD, AMBER, PINK, BLUE = pal("#F8AC08"), pal("#D87004"), pal("#E01C90"), pal("#1890F0")
    m = Model("music_notes")

    def note(x, y, c, tall, s=1.0):
        h = Frame(m, (x, y, 0), (0.92, 0.38, 0))
        h.ell((0, 0, 0), (9.4 * s, 6.8 * s, 6.4 * s), c, 0)
        m.cone((x + 7.4 * s, y + 2, 0), (x + 7.4 * s, y + tall, 0), 2.0 * s, 2.0 * s, c, 0)
        return x + 7.4 * s, y + tall

    a, b = note(-34, -24, GOLD, 52), note(2, -18, GOLD, 52)
    for drop, c in ((0, GOLD), (-10, AMBER)):
        for k in np.linspace(0, 1, 26):
            m.cone((a[0] + (b[0] - a[0]) * k, a[1] + drop + (b[1] - a[1]) * k - 2.2, 0), (a[0] + (b[0] - a[0]) * k, a[1] + drop + (b[1] - a[1]) * k + 2.2, 0), 2.6, 2.6, c, 0)
    for x, y, c, tall, s in ((30, -4, PINK, 36, 0.85), (50, -30, BLUE, 30, 0.7)):
        tx, ty = note(x, y, c, tall, s)
        m.tube([(tx, ty, 0), (tx + 6 * s, ty - 9 * s, 0), (tx + 13 * s, ty - 15 * s, 0), (tx + 9 * s, ty - 27 * s, 0)], [3.4 * s, 3.4 * s, 2.6 * s, 0.9], c, 0)
    return deep(solid(m, pal, 12000))


def wireframe():
    """A glass-like polyhedron: thick blue edges, a bright bead at every corner, a golden core."""
    def draw(p, pal):
        NEAR, FAR, BEAD, CORE, DEEP = pal("#18B0F0"), pal("#1450B8"), pal("#F030B0"), pal("#FFC018"), pal("#E07808")
        g = (1 + 5 ** 0.5) / 2
        v = [np.array(q, float) for a in (-1, 1) for b in (-g, g) for q in ((0, a, b), (a, b, 0), (b, 0, a))]
        tilt = 0.36
        v = [np.array([x, y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)]) * 19 for x, y, z in v]
        for i, a in enumerate(v):
            for b in v[:i]:
                if np.linalg.norm(a - b) < 2.1 * 19:
                    p.line(a, b, NEAR if a[2] + b[2] < 4 else FAR, 1.5 if a[2] + b[2] < 4 else 0.8)
        for a in v:
            p.ball(a, 4.0 if a[2] < 4 else 2.8, BEAD)
        for k, c in enumerate((DEEP, CORE)):
            for d in range(3):
                q = np.zeros(3)
                q[d] = 15 - 1.5 * k
                p.line(-q, q, c, 2.0 - 0.6 * k)
        p.ball((0, 0, 0), 7.5, CORE)
    return points_at(draw, 9000, 0.8)


def paper_plane():
    """A folded paper dart climbing, shaded fold by fold, a looping dotted trail behind it."""
    def draw(p, pal):
        WHITE, SHADE, DEEP, EDGE, TRAIL, GOLD = pal("#D8DCE4"), pal("#7898D8"), pal("#3058B0"), pal("#1C6CE8"), pal("#38B8F0"), pal("#FFC028")
        nose, near, far, keel, root, top = (46, 16, -4), (-22, 2, -34), (-26, 30, 24), (-20, -16, -2), (-22, 6, -5), (-22, 8, 3)
        p.tri(nose, top, far, SHADE, EDGE)
        p.tri(nose, top, keel, DEEP, EDGE)
        p.tri(nose, root, keel, SHADE, EDGE)
        p.tri(nose, root, near, WHITE, EDGE)
        path = [(-28 - 0.5 * k, -10 - 0.16 * k) for k in range(44)]  # out behind, once round, and away
        path += [(-50 - 13 * math.sin(a), -4 - 13 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 90)]
        path += [(-50 - 0.5 * k, -17 - 0.10 * k) for k in range(70)]
        far, k = 0.0, 0
        for a, b in zip(path, path[1:]):
            far += math.hypot(b[0] - a[0], b[1] - a[1])
            if far > 5.6:
                p.ball((*b, 0), 1.9, GOLD if k % 3 == 0 else TRAIL)
                far, k = 0.0, k + 1
    return points_at(draw, 11000, 0.7)


# ------------------------------------------------------------------------------------------------ places and plants
def mt_fuji():
    """Mount Fuji: ribbed blue slopes under a jagged cap of snow, a band of cloud across its foot, the red sun behind."""
    pal = Pal()
    BLUE, RIB, SNOW, FOLD, CLOUD, SUN = pal("#1C3CA0"), pal("#3468D0"), pal("#D8E0EC"), pal("#88A4DC"), pal("#C0CCE4"), pal("#E82010")
    m = Model("mt_fuji")
    around = lambda X, Z: np.arctan2(Z / 0.62, X)
    line = lambda X, Z: 24 + 4.2 * np.abs((around(X, Z) * 3.3) % 2 - 1) + 3.6 * np.abs((around(X, Z) * 7.3 + 0.4) % 2 - 1)

    def slopes(X, Y, Z):
        ribs = np.sin(around(X, Z) * 17 + 0.10 * Y)
        return np.where(Y > line(X, Z), np.where((Y > line(X, Z) + 2) & (ribs > 0.72), FOLD, SNOW), np.where(ribs > 0.35, RIB, BLUE))
    turned(m, lambda y: 6.5 + 50 * (1 - np.clip(y / 44, 0, 1)) ** 1.7, 0, 44, slopes, 0.62)
    m.ell((27, 44, 24), (16, 16, 5), SUN, 0)
    for k, (x, y, r) in enumerate(((-52, 5, 7), (-42, 7, 8.5), (-31, 4, 7), (-20, 6, 8), (-9, 3.5, 6.5), (4, 4, 6), (17, 2.5, 6.5), (29, 5, 8), (40, 7, 9), (51, 4, 7.5), (60, 2, 5))):
        m.ell((x, y, -27 + 0.0045 * x * x), (r * 1.25, r * 0.72, r * 0.8), CLOUD if k % 2 else FOLD, 0)
    return deep(solid(m, pal, 19000))


def wave():
    """The great wave: striped dark water curling over, claws of foam along its crest, spray flying off."""
    pal = Pal()
    DEEP, BLUE, PALE, FOAM = pal("#0C2C90"), pal("#1870D8"), pal("#78BCF0"), pal("#D4E0EC")
    m = Model("wave")
    body = smooth([(56, -24), (40, -11), (24, 6), (10, 20), (-6, 29), (-22, 30), (-36, 22), (-43, 9), (-42, -1), (-35, 6), (-27, 11), (-18, 9), (-12, 1), (-13, -9), (-22, -18), (-44, -24)])
    def bands(X, Y):  # rings round the hollow, running out along the back
        return np.hypot((X + 27) * 0.92, Y + 2) - 0.10 * np.maximum(X, 0)
    pillow(m, body, 10, lambda X, Y, Z: np.where(bands(X, Y) % 7.5 < 3.4, DEEP, np.where(bands(X, Y) % 7.5 > 5.9, PALE, BLUE)))
    crest = [(14, 17), (4, 25), (-7, 30), (-19, 31.5), (-31, 27), (-39, 19), (-44, 9), (-43, -1)]
    for k, (x, y) in enumerate(crest):
        r = 5.0 + 1.2 * math.sin(k * 2.1)
        m.sphere((x, y, -3), r * (0.7 if k == 0 else 1), FOAM, 1.0)
        m.sphere((x, y, 5), r * 0.8, FOAM, 1.0)
        if k > 1:
            for sd in (0, 1):  # fingers reaching ahead and down
                a = math.radians(165 + 17 * k + 24 * sd)
                q = np.array([x, y, -4 + 6 * sd], float)
                d = np.array([math.cos(a), math.sin(a), 0])
                m.tube([q, q + d * 7, q + d * 11 + np.array([1.2, -4.5, 0])], [3.2, 2.6, 1.0], FOAM, 0.8)
    for x, y, r in ((-52, 16, 1.7), (-56, 6, 1.5), (-49, 27, 1.8), (-38, 36, 1.7), (-26, 40, 1.4), (-55, -6, 1.3), (-60, 20, 1.2), (-46, 36, 1.2), (-12, 39, 1.3), (-50, -13, 1.2)):
        m.sphere((x, y, 0), r, FOAM, 0)
    for k in range(9):  # broken water at its foot
        m.ell((-42 + 12 * k, -24 + 1.2 * math.sin(2.4 * k), -4), (7, 2.6, 6), FOAM if k % 2 == 0 else PALE, 1)
    return deep(solid(m, pal, 17000))


def bonsai():
    """An old pine in a glazed blue pot: a winding trunk, clouds of needles on its limbs, moss at its foot."""
    pal = Pal()
    BARK, DARK, GREEN, LIME, POT, GOLD, MOSS = pal("#9C5420"), pal("#5C2C0C"), pal("#0C7C28"), pal("#48B828"), pal("#1448B8"), pal("#F0A818"), pal("#5C8C18")
    m = Model("bonsai")
    bark = lambda X, Y, Z: np.where(np.sin(X * 0.9 + 2.2 * np.sin(Y * 0.33) + Z * 0.5) > 0.62, DARK, BARK)
    m.tube([(4, -20, 0), (-3, -11, 0), (-11, 0, -2), (-6, 12, 0), (7, 19, 2), (9, 30, 0), (1, 38, 0)], [8.5, 6.6, 5.6, 5.0, 4.4, 3.4, 2.4], bark, 1.5)
    m.tube([(-10, 3, -2), (-24, 7, -4), (-36, 9, -4)], [3.8, 2.8, 1.8], bark, 1.5)
    m.tube([(6, 17, 2), (22, 18, -2), (34, 21, -3)], [3.6, 2.6, 1.6], bark, 1.5)
    for sd in (-1, 1):
        m.cone((4 + 5 * sd, -18, -3), (4 + 14 * sd, -22, -6), 3.2, 1.4, bark, 1.5)
    needles = lambda X, Y, Z: np.where(np.sin(X * 1.25 + 1.7 * np.sin(Z * 0.8)) + np.sin(Y * 1.6 + X * 0.4) > -0.1, LIME, GREEN)
    for x, y, z, w in ((-37, 13, -4, 13), (36, 25, -3, 14), (0, 44, 0, 17), (-17, 27, 6, 10)):  # clouds of needles, flat below
        for k in range(7):
            a = 2 * math.pi * k / 6
            q = 0.0 if k == 6 else 0.62
            top = y + (3.5 if k == 6 else 0)
            m.ell((x + w * q * math.cos(a), top, z + 0.6 * w * q * math.sin(a)), (w * 0.56, w * (0.52 if k == 6 else 0.36), w * 0.5), lambda X, Y, Z, y=y, w=w: np.where(Y < y - 0.12 * w, GREEN, needles(X, Y, Z)), 0.8)
    m.ell((4, -21, 0), (23, 4.5, 12), MOSS, 0)
    out = lambda X, Z: np.maximum(np.abs(X - 4) - 26, np.abs(Z) - 13)
    m.parts.append(sculpt.Part(np.array([-28, -37, -17]), np.array([36, -22, 17]), lambda X, Y, Z: np.maximum(out(X, Z) + 0.24 * (-22 - Y), np.abs(Y + 29.5) - 7.5), POT, 0))
    m.parts.append(sculpt.Part(np.array([-28, -25, -17]), np.array([36, -20, 17]), lambda X, Y, Z: np.maximum(out(X, Z) - 2, np.abs(Y + 23) - 1.9), GOLD, 0))
    m.paint(lambda X, Y, Z: (Y < -28) & (Y > -33) & (Z < -8) & (np.abs((X - 4) % 13 - 6.5) < 2.2), GOLD)
    for x in (-13, 21):
        m.cone((x, -36, -5), (x, -40, -5), 4, 3.4, GOLD, 0)
    return deep(solid(m, pal, 17000))


def skytree():
    """Tokyo Skytree in its evening lights: a blue lattice shaft, two bright decks, a mast."""
    pal = Pal()
    SHAFT, LACE, DECK, GLASS, RING, MAST = pal("#1438B0"), pal("#38B0F8"), pal("#C8D4E8"), pal("#F8B018"), pal("#9030E0"), pal("#E8E4F0")
    m = Model("skytree")
    turned(m, lambda y: 5.2 + 7.5 * np.clip(1 - (y + 60) / 90, 0, 1) ** 1.5, -60, 62, SHAFT)
    around = lambda X, Z: np.arctan2(Z, X) * 8 / (2 * math.pi)
    lace = lambda X, Y, Z: (np.abs((around(X, Z) + Y / 11) % 1 - 0.5) < 0.15) | (np.abs((around(X, Z) - Y / 11) % 1 - 0.5) < 0.15)
    m.paint(lambda X, Y, Z: (Y < 60) & lace(X, Y, Z), LACE)
    for y, r, h in ((32, 12.5, 5.0), (56, 10.0, 3.6)):
        turned(m, lambda q, r=r, h=h: r * (0.62 + 0.38 * np.clip((q + h) / (1.1 * h), 0, 1)), -h, h, DECK, at=(0, y, 0))
        m.paint(lambda X, Y, Z, y=y, h=h: (np.abs(Y - y - 0.25 * h) < 0.42 * h) & (np.hypot(X, Z) > 6), GLASS)
        m.paint(lambda X, Y, Z, y=y, h=h: (Y < y - 0.45 * h) & (Y > y - h - 0.5) & (np.hypot(X, Z) > 6), RING)
    m.cone((0, 60, 0), (0, 74, 0), 4.0, 3.2, DECK, 0)
    m.cone((0, 74, 0), (0, 98, 0), 2.4, 1.1, MAST, 0)
    m.paint(lambda X, Y, Z: (Y > 76) & (np.sin(Y * 0.8) > 0.35), RING)
    m.ell((0, -61, 0), (17, 3.4, 15), GLASS, 0)
    return deep(solid(m, pal, 11000))


# ------------------------------------------------------------------------------------------------ the zodiac's last animals, and the finale's
def snake():
    """A green snake coiled up, its neck raised in an S: diamonds down its back, a golden belly, a forked red tongue."""
    pal = Pal()
    GREEN, DARK, BELLY, INK_, GOLD, RED = pal("#14641C"), pal("#062C10"), pal("#D09820"), pal(INK), pal("#FFC820"), pal("#E81820")
    m = Model("snake")
    for r, y, w in ((27, 0, 7.2), (22, 11, 6.8), (16.5, 21, 6.2)):
        a = np.linspace(0, 2 * math.pi, 19)
        m.tube([(r * math.cos(q), y + 3 * q / 6.3, 0.62 * r * math.sin(q)) for q in a], [w, w], GREEN, 0.4, 2)
    m.tube([(27, 0, 3), (38, -2, 0), (50, -1, -4), (58, 5, -6)], [6.6, 4.8, 2.8, 0.8], GREEN, 1)
    m.tube([(10, 25, 8), (-6, 33, 6), (-13, 43, 0), (-4, 54, -3), (8, 60, -5), (14, 70, -7)], [6.4, 6.4, 6.2, 6.0, 5.8, 5.6], GREEN, 1.5)
    ring = lambda X, Z: np.arctan2(Z / 0.62, X) * 16 / (2 * math.pi)
    for y, r, k in ((0, 27, 0), (11, 22, 0.5), (21, 16.5, 0.2)):
        m.paint(lambda X, Y, Z, y=y, r=r, k=k: (np.abs(Y - y - 2.6) < 7) & (np.hypot(X, Z / 0.62) > r - 1) & (np.abs((ring(X, Z) + k) % 1 - 0.5) * 2 + np.abs(Y - y - 0.6) / 5.2 < 0.80), DARK)
        m.paint(lambda X, Y, Z, y=y, r=r, k=k: (np.abs(Y - y - 2.6) < 7) & (np.hypot(X, Z / 0.62) > r - 1) & (np.abs((ring(X, Z) + k) % 1 - 0.5) * 2 + np.abs(Y - y - 0.6) / 5.2 < 0.30), GOLD)
    for y, r in ((5.6, 27), (15.6, 22), (25.5, 16.5)):  # a dark seam between the coils
        m.paint(lambda X, Y, Z, y=y, r=r: (np.abs(Y - y - 0.7) < 1.0) & (np.hypot(X, Z / 0.62) > r - 4) & (Y < 27), DARK)
    neck = lambda X, Y: np.interp(Y, [30, 36, 43, 50, 55, 61, 68], [-1, -10, -13, -8.5, -2, 9, 13.5])
    m.paint(lambda X, Y, Z: (Y > 34) & (Y < 66) & (Z < 2) & (np.abs(X - neck(X, Y) - 1.0) < 3.2), BELLY)
    m.paint(lambda X, Y, Z: (Y > 34) & (Y < 66) & (Z < 2) & (np.abs(X - neck(X, Y) - 1.0) < 3.2) & (np.sin(Y * 1.7) > 0.55), pal("#A86C10"))
    h = Frame(m, (17, 75, -9), (0.66, -0.30, -0.70))
    h.ell((0, 0, 0), (11, 7.2, 9.4), GREEN, 2.5)
    h.ell((9, -2, 0), (7.6, 5.0, 6.8), GREEN, 2.5)
    h.paint(lambda f, u, s: (u > 4.2) & (np.abs(s) < 3.2 - 0.2 * f) & (f < 6), DARK)
    h.paint(lambda f, u, s: (f > 3) & (u < -3.6), BELLY)
    h.paint(lambda f, u, s: (f > 4) & (np.abs(u + 3.2 - 0.02 * s * s) < 0.6), INK_)
    for sd in (-1, 1):
        h.paint(lambda f, u, s, sd=sd: (f > 14.8) & (np.hypot(u - 0.4, s - 2.2 * sd) < 0.9), INK_)
        h.cone((22, -4.6, 0), (27, -5.6, 3.2 * sd), 0.9, 0.6, RED, 0)
    h.cone((14, -3.2, 0), (22, -4.6, 0), 1.0, 0.9, RED, 0)
    h.eyes(5.4, 1.6, 6.9, 3.4, GOLD, INK_, pupil=1.1, look=(0.6, 0.05, 0.75), rim=False)
    return deep(solid(m, pal, 13000))


def pig():
    """A fat pink pig: a big round snout, floppy ears, a curl of a tail."""
    pal = Pal()
    PINK, ROSE, DEEP, INK_, WHITE = pal("#E0688C"), pal("#F498A8"), pal("#A83058"), pal(INK), pal("#E0D4D4")
    m = Model("pig")
    m.tube([(-24, 28, 0), (-8, 29, 0), (12, 29, 0), (22, 31, 0)], [17, 20, 19.5, 16], PINK, 4)
    for x, z in ((12, -10), (25, 9), (-16, -10), (-30, 9)):
        leg(m, [(x, 20, z), (x + 1, 8, z), (x, 0, z)], [7.4, 5.2, 4.4], PINK, hoof=DEEP)
    m.tube([(-40, 32, 0), (-46, 36, -2), (-50, 31, -4), (-45, 27, -4), (-43, 33, -5), (-50, 39, -4), (-56, 38, -2)], [2.4, 2.2, 2.0, 1.8, 1.6, 1.3, 1.0], ROSE, 0.2)
    h = Frame(m, (33, 41, -9), (0.60, -0.06, -0.80))
    h.ell((0, 0, 0), (13.5, 13.5, 14.5), PINK, 3)
    h.cone((10, -3, 0), (18, -4, 0), 7.6, 7.0, ROSE, 1.0)
    h.paint(lambda f, u, s: (f > 22.5) & (np.hypot((np.abs(s) - 2.9) / 1.6, (u + 4) / 2.5) < 1), INK_)
    h.paint(lambda f, u, s: (f > 7) & (np.abs(u + 11.6 - 0.05 * s * s) < 0.8) & (np.abs(s) < 6.5), DEEP)
    for sd in (-1, 1):
        h.tube([(-1, 11, 8 * sd), (3, 17, 12 * sd), (9, 14, 15 * sd), (11, 8, 15.5 * sd)], [4.2, 5.4, 4.2, 1.2], PINK, 1.0)
        h.paint(lambda f, u, s, sd=sd: (f > 5.5) & (u > 7) & (np.abs(s - 14 * sd) < 3.0), DEEP)
        h.paint(lambda f, u, s, sd=sd: (f > 5) & (np.hypot(u + 3.5, s - 10.8 * sd) < 2.9), DEEP)
    h.eyes(10.0, 5.0, 6.7, 4.0, WHITE, INK_, pupil=1.9, look=(0.85, 0.05, 0.5), rim=False)
    return deep(solid(m, pal, 12000))


def rooster():
    """A proud cockerel: scarlet comb and wattles, a golden cape, a fountain of green and blue tail plumes."""
    pal = Pal()
    RUST, GOLD, AMBER, RED, TEAL, BLUE, LEG, INK_, WHITE = (pal("#A83410"), pal("#F0A010"), pal("#D06808"), pal("#E01018"), pal("#08805C"), pal("#1C48C0"),
                                                         pal("#F0B010"), pal(INK), pal("#E0D8C8"))
    m = Model("rooster")
    m.tube([(-20, 34, 0), (-4, 28, 0), (12, 31, 0), (20, 42, 0)], [10, 15, 14.5, 9.5], RUST, 3)
    for k in range(7):  # tail: plumes arching up and over
        a, z = math.radians(98 + 13 * k), 4.5 * math.sin(k * 2.3)
        L = 46 - 2.2 * abs(k - 2)
        q = np.array([-23, 37, z])
        d = np.array([math.cos(a), math.sin(a), 0])
        m.tube([q, q + d * L * 0.5, q + d * L * 0.82 + np.array([-7, -1, 0]), q + d * L * 0.86 + np.array([-17, -11, 0]), q + d * L * 0.74 + np.array([-23, -24, 0])], [3.4, 4.4, 4.2, 3.2, 0.9],
               (TEAL, BLUE, TEAL, AMBER, TEAL, BLUE, TEAL)[k], 0.2)
    m.tube([(15, 32, 0), (22, 46, -1), (26, 58, -3)], [13.5, 10.5, 7], GOLD, 1.5)  # the cape, hackle by hackle
    m.paint(lambda X, Y, Z: (X > 4) & (Y > 26) & (Y < 57) & (np.sin((X - 0.45 * Y) * 1.25 + Z * 0.55) > 0.45) & (Y + 0.7 * X > 47), AMBER)
    for k in range(6):  # wing
        m.tube([(8 - 2 * k, 35 - 1.4 * k, -13.0), (-6 - 2.2 * k, 30 - 2.4 * k, -16.2), (-22 - 1.6 * k, 29 - 2.6 * k, -12.5)], [3.6, 3.6, 0.9], (GOLD, AMBER, RUST, TEAL, BLUE, TEAL)[k], 0.2)
    for x, z in ((3, -6), (-3, 6)):
        m.cone((x, 18, z), (x, 10, z), 6, 3, RUST, 1.5)
        m.cone((x, 11, z), (x + 1, -2, z), 2.1, 1.9, LEG, 0)
        for dx, dz in ((10, -4), (11, 1), (9, 5), (-6, 0)):
            m.cone((x + 1, -2, z), (x + 1 + dx, -4, z + dz), 1.9, 1.0, LEG, 0)
    h = Frame(m, (29, 65, -5), (0.72, -0.03, -0.69))
    h.ell((0, 0, 0), (8.6, 8.4, 7.8), GOLD, 2)
    h.paint(lambda f, u, s: (f > 0) & (np.hypot(u - 0.5, np.abs(s) - 5) < 5.4), RED)
    for k, (f, u, r) in enumerate(((9, 11, 2.0), (4, 16, 2.2), (-3, 17, 2.4), (-10, 14, 2.2), (-14, 8, 2.0))):
        h.cone((f * 0.7, 6, 0), (f, u + 1.5, 0), 3.0, r * 0.8, RED, 0.2)
    h.cone((7, -0.5, 0), (16.5, -3, 0), 3.6, 0.9, LEG, 0)
    for sd in (-1, 1):
        h.tube([(7, -5, 2.4 * sd), (7.5, -10, 2.8 * sd), (6.5, -14, 2.6 * sd)], [2.2, 3.2, 1.8], RED, 0.5)
    h.eyes(4.6, 2.2, 5.2, 2.9, WHITE, INK_, pupil=1.15, look=(0.6, 0.05, 0.78), rim=False)
    return deep(solid(m, pal, 13000))


def dog():
    """A shiba, tail curled over its back, looking at you with its tongue out: a red collar with a golden bell."""
    pal = Pal()
    FUR, CREAM, INK_, RED, GOLD, PINK = pal("#D06814"), pal("#D8C8AC"), pal(INK), pal("#D81420"), pal("#FFC420"), pal("#F06080")
    m = Model("dog")
    # belly and chest belong to the body's own colour: the legs keep their fur
    coat = lambda X, Y, Z: np.where((Y < 27 - 5 * ((X + 3) / 20) ** 2) | (((X - 29) / 11) ** 2 + ((Y - 33) / 12) ** 2 + (Z / 8.5) ** 2 < 1), CREAM, FUR).astype(np.int16)
    m.tube([(-24, 34, 0), (-8, 34, 0), (10, 35, 0), (19, 40, 0)], [11.5, 12, 13.5, 11], coat, 3)
    leg(m, [(16, 30, -7), (18, 16, -7), (17, 4, -7)], [7, 4.8, 4.2], FUR, paw=CREAM)
    leg(m, [(18, 30, 7), (24, 17, 7), (25, 5, 7)], [7, 4.6, 4.0], FUR, paw=CREAM)
    leg(m, [(-24, 30, -7), (-20, 18, -8), (-29, 11, -8), (-27, 4, -8)], [8.5, 5.4, 4.0, 4.0], FUR, paw=CREAM)
    leg(m, [(-26, 30, 7), (-28, 18, 7), (-37, 11, 7), (-36, 4, 7)], [8.5, 5.2, 4.0, 3.8], FUR, paw=CREAM)
    m.tube([(-32, 40, 0), (-41, 49, -2), (-38, 60, -4), (-27, 61, -5), (-22, 53, -5), (-28, 48, -5)], [5.0, 6.0, 6.4, 6.0, 5.2, 3.0], FUR, 0.3)
    m.paint(lambda X, Y, Z: (X < -18) & (Y > 45) & (np.hypot(X + 30, Y - 53) < 6.8), CREAM)
    m.tube([(17, 40, 0), (24, 48, -2), (29, 55, -4)], [11, 9.6, 9], coat, 2.5)
    h = Frame(m, (33, 60, -7), (0.62, -0.04, -0.78))
    h.ell((0, 0, 0), (12, 11.5, 13), FUR, 3)
    for sd in (-1, 1):
        h.ell((4, -4.5, 6.4 * sd), (8, 7.0, 7.0), CREAM, 1.5)
        h.cone((-2, 8, 8.4 * sd), (-2.5, 18.5, 10.5 * sd), 5.2, 1.2, FUR, 1.2)
        h.paint(lambda f, u, s, sd=sd: (f > -1.2) & (u > 9) & (np.abs(s - (7.6 + 0.16 * u) * sd) < 0.30 * (19 - u)), CREAM)
        h.paint(lambda f, u, s, sd=sd: (f > 5) & (np.hypot((u - 8.0) / 1.3, (s - 4.6 * sd) / 2.1) < 1), CREAM)
    h.cone((9, -4.5, 0), (16, -5, 0), 6.0, 4.4, CREAM, 1.5)
    h.ell((20.0, -2.6, 0), (2.6, 2.4, 3.2), INK_, 0)
    h.paint(lambda f, u, s: (f > 11) & (np.abs(np.hypot(np.abs(s) - 2.7, u + 6.6) - 2.7) < 0.62) & (u < -6.6), INK_)
    h.ell((16.5, -11, 0), (2.0, 4.0, 2.7), PINK, 0)
    h.eyes(9.0, 2.6, 5.9, 3.2, CREAM, INK_, pupil=1.15, look=(0.82, 0.05, 0.55), rim=False)
    ax = unit((0.55, 0.80, -0.25))
    e1 = unit(np.cross(ax, (0, 0, 1)))
    e2, c = np.cross(ax, e1), np.array([24.5, 47, -2])
    m.tube([c + 10.8 * (math.cos(a) * e1 + math.sin(a) * e2) for a in np.linspace(0, 2 * math.pi, 22)], [2.1, 2.1], RED, 0, 2)
    m.sphere((31, 38, -10), 3.8, GOLD, 0)
    return deep(solid(m, pal, 13000))


def octopus():
    """A red octopus: a great round head, two big black eyes, eight arms curling out with rows of pale suckers."""
    pal = Pal()
    RED, DARK, SUCKER, INK_, WHITE = pal("#D82C14"), pal("#981408"), pal("#F8A878"), pal(INK), pal("#F0E4D4")
    m = Model("octopus")
    m.ell((0, 28, 2), (20, 23, 18), RED, 4)
    m.ell((0, 7, 0), (15, 11, 13), RED, 4)
    for x, y, r in ((-10, 42, 3.0), (3, 46, 2.4), (12, 38, 3.2), (-2, 37, 1.8), (-15, 32, 2.0)):
        m.paint(lambda X, Y, Z, x=x, y=y, r=r: (Z < 0) & (np.hypot(X - x, Y - y) < r), DARK)
    arms = [(1, 0.12, 48, 1.0, -4), (1, -0.42, 46, -1.0, -10), (1, -0.95, 42, 1.0, -9), (1, -0.15, 40, -1.0, 9)]
    for sd in (-1, 1):
        for _, tilt, L, curl, z in arms:
            pts, a, q = [], tilt, np.array([9.0 * sd, 2.0, z * 0.6])
            for k in range(9):  # out, then the end rolls up (or down)
                pts.append(q.copy())
                a += curl * (0.04 if k < 3 else 0.62)
                q = q + np.array([sd * math.cos(a), math.sin(a), 0.12 * np.sign(z) * (k < 3)]) * L / 7.2 * (1 if k < 4 else 0.72)
            m.tube(pts, [6.6, 5.6, 4.8, 4.0, 3.2, 2.4, 1.3], RED, 0.5, 4)
            for k in np.arange(1.0, 7.4, 0.55):  # suckers on the side toward the viewer
                i = int(k)
                c = pts[i] + (pts[i + 1] - pts[i]) * (k - i)
                r = float(np.interp(k / 8, np.linspace(0, 1, 7), [6.6, 5.6, 4.8, 4.0, 3.2, 2.4, 1.3]))
                d = unit(pts[i + 1] - pts[i])
                m.sphere(c + np.array([d[1], -d[0], 0]) * sd * r * 0.35 * (1 if curl > 0 else -1) * -1 + np.array([0, 0, -r * 0.80]), r * 0.40, SUCKER, 0)
    h = Frame(m, (0, 16, -4), (0, -0.05, -1))
    h.eyes(10.2, 1.0, 8.2, 5.0, WHITE, INK_, pupil=0.92, look=(1, 0.0, 0.0), rim=False, clear="both")
    h.paint(lambda f, u, s: (f > 4) & (np.abs(np.hypot(s, u + 6.4) - 4.2) < 0.75) & (u < -7.6), INK_)
    for sd in (-1, 1):
        h.paint(lambda f, u, s, sd=sd: (f > 2) & (np.hypot((u + 6.0) / 1.7, (s - 12 * sd) / 2.6) < 1), SUCKER)
    return deep(solid(m, pal, 19000))


def sea_turtle():
    """A sea turtle swimming up, seen from above: a domed shell of dark plates in golden seams, spotted flippers, its head turned."""
    pal = Pal()
    SKIN, SPOT, PLATE, INNER, SEAM, INK_, WHITE = pal("#3C9C48"), pal("#0C5028"), pal("#0C5C40"), pal("#189060"), pal("#F0B020"), pal(INK), pal("#E8E4D0")
    m = Model("sea_turtle")
    m.ell((0, 0, 3), (25, 31, 7), SKIN, 0)
    m.ell((0, 0, 0), (24, 30, 14), PLATE, 0)
    plates = [(0, 19), (0, 6), (0, -7.5), (0, -20)] + [(sd * x, y) for sd in (-1, 1) for x, y in ((13.5, 13), (15, -1), (13, -15))]

    def two(X, Y):
        d = np.sort(np.stack([np.hypot(X - a, (Y - b) * 0.95) for a, b in plates]), axis=0)
        return d[0], d[1]
    shell = lambda X, Y, Z: (Z < 1) & ((X / 24) ** 2 + (Y / 30) ** 2 + (Z / 14) ** 2 < 1.1)
    m.paint(lambda X, Y, Z: shell(X, Y, Z) & (two(X, Y)[0] < 3.6), INNER)
    m.paint(lambda X, Y, Z: shell(X, Y, Z) & (two(X, Y)[1] - two(X, Y)[0] < 1.9), SEAM)
    m.paint(lambda X, Y, Z: shell(X, Y, Z) & ((X / 24) ** 2 + (Y / 30) ** 2 > 0.80), SEAM)
    m.paint(lambda X, Y, Z: shell(X, Y, Z) & ((X / 24) ** 2 + (Y / 30) ** 2 > 0.80) & (np.sin(np.arctan2(Y, X) * 22) > 0.2), PLATE)
    for sd in (-1, 1):  # flippers: long ones ahead, sweeping back, short ones behind
        for z in (-1.4, 1.4):
            m.tube([(17 * sd, 20, z), (32 * sd, 25, z - 3), (47 * sd, 17, z - 4), (56 * sd, 1, z - 2)], [6.5, 7.0, 5.6, 1.2], SKIN, 1.5)
            m.tube([(14 * sd, -24, z), (22 * sd, -34, z), (26 * sd, -45, z)], [5.0, 5.6, 1.6], SKIN, 1.5)
    m.cone((0, -28, 2), (0, -38, 2), 3.4, 0.8, SKIN, 1)
    m.tube([(0, 28, 0), (1, 36, -2)], [8, 7.6], SKIN, 2)
    cell = lambda X, Y: np.hypot((X + 0.5 * 6.2 * (np.floor(Y / 5.6) % 2)) % 6.2 - 3.1, Y % 5.6 - 2.8)
    limbs = lambda X, Y: (X / 25) ** 2 + (Y / 31) ** 2 > 1.08
    m.paint(lambda X, Y, Z: limbs(X, Y) & (Y < 34) & (cell(X, Y) < 2.0), SPOT)
    h = Frame(m, (3, 44, -5), (0.50, 0.10, -0.86))
    h.ell((0, 0, 0), (12, 9, 9.6), SKIN, 2)
    h.ell((7.5, -2.5, 0), (6.5, 5.4, 6.8), SKIN, 2)
    h.paint(lambda f, u, s: (u > 5.0) & (np.hypot(f + 1, s) < 5.5) & (np.hypot((f + 1) % 5.2 - 2.6, s % 5.2 - 2.6) < 1.9), SPOT)
    h.paint(lambda f, u, s: (f > 5) & (np.abs(u + 3.6 - 0.03 * s * s) < 0.65), INK_)
    h.eyes(6.8, 2.2, 6.2, 3.7, WHITE, INK_, pupil=1.1, look=(0.8, 0.1, 0.55), rim=False)
    return deep(solid(m, pal, 18000))


def phoenix():
    """A firebird rising: broad wings of layered flame feathers, a golden breast, long tail plumes ending in jewels."""
    pal = Pal()
    CRIMSON, FLAME, GOLD, YELLOW, INK_, JEWEL, BEAK = pal("#C80C10"), pal("#F05008"), pal("#F8A008"), pal("#FFD840"), pal(INK), pal("#1890F0"), pal("#F0B818")
    m = Model("phoenix")
    for sd in (-1, 1):
        bone = [np.array([q[0] * sd, q[1], q[2]], float) for q in ((6, 10, 0), (17, 24, -3), (31, 32, -4), (46, 34, -2), (59, 40, 2))]

        def on(t):
            k = min(3, int(t * 4))
            return bone[k] + (bone[k + 1] - bone[k]) * (t * 4 - k)
        for count, short, long, thick, out, color in ((13, 20, 34, 3.1, 0.0, CRIMSON), (11, 13, 21, 2.9, -3.0, FLAME), (9, 7, 11, 2.6, -5.4, GOLD)):
            for k in range(count):
                t = k / (count - 1)
                L = short + (long - short) * t
                a = math.radians(-96 + 128 * t ** 1.15)  # from straight down beside the body to out and up at the wing's end
                d, base = np.array([math.cos(a) * sd, math.sin(a), 0]), on(t) + np.array([0, 0, out])
                bend = np.array([0, 0.13 * L, 0]) * t
                m.tube([base, base + d * L * 0.4 + np.array([0, 0, -0.08 * L]), base + d * L * 0.76 + bend * 0.4 + np.array([0, 0, -0.05 * L]), base + d * L + bend],
                       [thick * 0.8, thick * 1.1, thick, 0.8], color, 0.3)
        m.tube(bone, [4.8, 4.4, 3.8, 3.0, 1.8], YELLOW, 0.8)
    for k in range(5):  # tail
        s = k - 2
        q = [(1.6 * s, -14, 2), (5 * s, -32, 3), (8 * s + 4 * math.sin(k * 1.7 + 1), -52, 2), (17 * s, -72 + 3.2 * s * s, 0)]
        m.tube(q, [3.6, 3.2, 2.7, 2.2], FLAME if k % 2 else CRIMSON, 0.4)
        x, y, z = q[-1]
        m.ell((x, y - 4, z), (5.4, 7.0, 3.2), GOLD, 0.5)
        m.paint(lambda X, Y, Z, x=x, y=y: (np.hypot((X - x) / 3.1, (Y - y + 4) / 4.3) < 1) & (Y < -50), JEWEL)
        m.paint(lambda X, Y, Z, x=x, y=y: (np.hypot((X - x) / 1.4, (Y - y + 4) / 2.1) < 1) & (Y < -50), CRIMSON)
    m.tube([(0, -15, 0), (0, -3, -2), (0, 10, -3)], [7, 11, 10], GOLD, 2.5)
    row = lambda Y: np.floor(Y / 4.4)
    m.paint(lambda X, Y, Z: (np.abs(X) < 11) & (Y < 16) & (Y > -20) & (Z < -3) & (np.hypot((X / 4.6 + 0.5 * (row(Y) % 2)) % 1 - 0.5, Y / 4.4 - row(Y) - 0.95) > 0.62) & (np.hypot((X / 4.6 + 0.5 * (row(Y) % 2)) % 1 - 0.5, Y / 4.4 - row(Y) - 0.95) < 0.86), FLAME)
    m.tube([(0, 14, -3), (-2, 25, -5), (1, 35, -6)], [8, 5.8, 5.2], GOLD, 2)
    h = Frame(m, (2, 41, -8), (0.72, -0.02, -0.69))
    h.ell((0, 0, 0), (8, 7.2, 6.8), GOLD, 2)
    h.cone((6, -0.6, 0), (16, -3.4, 0), 3.2, 0.8, BEAK, 0)
    for k in range(4):
        h.tube([(-1 - 1.6 * k, 5, 0), (-3 - 4 * k, 13 - 0.8 * k, 0), (-7 - 5 * k, 18 - 2.6 * k, 0)], [1.8, 1.6, 0.9], CRIMSON, 0.2)
        h.ell((-7 - 5 * k, 18.5 - 2.6 * k, 0), (2.4, 2.4, 2.4), YELLOW, 0)
    h.eyes(3.6, 1.7, 4.6, 2.7, YELLOW, INK_, pupil=1.15, look=(0.55, 0.05, 0.8), rim=False)
    return deep(solid(m, pal, 24000))


def train(step, radius=100.0, seed=4):
    """A peacock's spread train, painted feather by feather as seen from the front, a cell of `step` to a pixel: rows (x, y, r, g, b,
    is it an eye), x and y from the middle of the fan. Outside its feathers there is nothing, so its edge is lacy."""
    from PIL import Image, ImageDraw
    more = 5  # (painted this much larger, then scaled down)
    n = int(2.3 * radius / step)
    k = more / step
    im = Image.new("RGBA", (n * more, n * more), (0, 0, 0, 0))
    eyes = Image.new("L", im.size, 0)
    draw, mark, dice = ImageDraw.Draw(im), ImageDraw.Draw(eyes), np.random.default_rng(seed)
    at = lambda x, y: (n * more / 2 + x * k, n * more * 0.72 - y * k)
    way = lambda a, r: (r * math.cos(a), r * math.sin(a))

    def stroke(a, r0, b, r1, color, width):
        draw.line([at(*way(a, r0)), at(*way(b, r1))], fill=color, width=max(1, round(width * k)))

    def spot(a, r, long, broad, color, to=draw, notch=0.0):
        """An egg lying along the feather; `notch`: how deep its outer end is cut in (a heart)."""
        x, y = way(a, r)
        d, s = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        pts = []
        for q in np.linspace(0, 2 * math.pi, 30, endpoint=False):
            along = math.cos(q) * long * (1 - notch * max(0, math.cos(q)) ** 6 * 1.6)
            p = np.array([x, y]) + d * along + s * math.sin(q) * broad * (1 + 0.12 * math.cos(q))
            pts.append(at(*p))
        to.polygon(pts, fill=color)

    low, high = math.radians(-13), math.radians(193)
    greens = ["#1C5A1C", "#34701C", "#0E4828", "#587418", "#7A6014", "#0C3C24"]
    for a in np.arange(low, high, 0.012):  # the dark ground between the feathers
        stroke(a, 4, a, radius * (0.80 + 0.05 * dice.random()), "#0C3420", 2.2)

    def feather(a, r, eye):
        """Its shaft, the barbs off it, slanting outward, and its eye."""
        first = max(10.0, r - 34)
        for q in np.arange(first, r - 0.5 * eye, 1.25):
            reach = 5.6 * (0.55 + 0.45 * math.sin(math.pi * (q - first) / (r - first + 1e-6)))
            for sd in (-1, 1):
                stroke(a, q, a + sd * reach / (q + 6) * (0.8 + 0.4 * dice.random()), q + 6.5, greens[dice.integers(len(greens))], 0.55)
        stroke(a, 8, a, r, "#B8A050", 0.55)
        if not eye:
            return
        for q in np.linspace(-2.2, 2.2, 15):  # loose barbs round the eye
            x0, x1 = a + 0.6 * eye * math.sin(q) / r, a + 2.1 * eye * math.sin(q) / r
            stroke(x0, r + 0.6 * eye * math.cos(q), x1, r + 1.9 * eye * math.cos(q), ["#6C7C18", "#3C7420", "#94741C"][dice.integers(3)], 0.5)
        for size, color, notch, out in ((1.44, "#1C5420", 0, 0), (1.24, "#D09820", 0, 0), (1.04, "#8C4410", 0, 0), (0.74, "#10A8C0", 0, -0.06), (0.47, "#1C1C98", 0.42, -0.10)):
            spot(a, r + out * eye, 1.16 * size * eye, size * eye, color, notch=notch)
        spot(a, r, 1.4 * eye, 1.24 * eye, 255, mark)

    for a in np.linspace(low, high, 47):  # behind and outermost: feathers with no eye, forked like a fish's tail
        r = radius * (0.955 + 0.03 * dice.random())
        feather(a, r - 7, 0)
        for sd in (-1, 1):
            for q in np.linspace(0, 1, 6):
                stroke(a, r - 9 + 2 * q, a + sd * (0.012 + 0.030 * q), r + 1.5 + 2.5 * q, greens[dice.integers(1, 5)], 0.6)
    rows = ((0.885, 26, 4.5), (0.780, 23, 4.35), (0.675, 20, 4.1), (0.575, 17, 3.8), (0.480, 14, 3.45), (0.390, 11, 3.1))
    for j, (r, count, eye) in enumerate(rows):  # the longest first: the shorter lie over them
        half = (high - low) / count / 2
        for a in np.linspace(low + half, high - half, count) + (half * 0.5 if j % 2 else -half * 0.5):
            feather(a + 0.008 * dice.normal(), radius * r + 0.8 * dice.normal(), eye)
    for r in np.arange(32, 6, -3.1):  # over the back: small gold-green scales
        for a in np.arange(low - 0.1, high + 0.1, 4.2 / r):
            q = a + (2.1 / r if int(r / 3.1) % 2 else 0)
            spot(q, r, 3.0, 2.5, "#0C4824")
            spot(q, r - 0.3, 2.3, 1.9, "#289048" if dice.random() < 0.6 else "#A89020")
    small = np.asarray(im.resize((n, n), Image.BOX), float)
    is_eye = np.asarray(eyes.resize((n, n), Image.BOX)) > 127
    v, u = np.nonzero(small[..., 3] > 110)
    return np.column_stack([(u + 0.5 - n / 2) * step, (n * 0.72 - v - 0.5) * step, small[v, u, :3] * 1.0, is_eye[v, u]])


def peacock():
    """A real peacock's display: about a hundred plumes in a lacy fan with layered eyes, curved round toward the viewer; before it the bird
    itself, small against it: a slim blue neck, a white-marked face, a fan of a crown, drooping rust wings, thin legs."""
    from PIL import Image
    step = 0.86
    pal = Pal()
    BLUE, SKY, NAVY, TEAL, BELLY, INK_, WHITE, BEAK, RUST, DARK, LEG = (pal("#0A3CD0"), pal("#1C80F0"), pal("#081C78"), pal("#0890A0"), pal("#0A3C48"), pal(INK),
                                                                       pal("#E8E4DC"), pal("#A89880"), pal("#B0581C"), pal("#5C2C10"), pal("#8C7C64"))
    m = Model("peacock")

    def plumage(X, Y, Z):
        """Blue with a sheen down the side the light is on, green where it turns away, small dark-edged feathers on the breast."""
        middle, half = np.interp(Y, [-26, -5, 6, 18, 30, 40, 50], [0, 0, 0, -2.5, -1.5, 1, 3]), np.interp(Y, [-26, -10, 0, 8, 18, 30, 40], [10, 14, 13, 10, 7, 5, 4.4])
        across = (X - middle) / half
        u, v = X * 0.8 + Y * 0.6, Y * 0.8 - X * 0.6
        fleck = np.sin(u * 2.1 + 1.3 * np.sin(v * 0.9)) * np.sin(v * 1.9 + 1.1 * np.sin(u * 0.8))
        out = np.where(np.abs(across + 0.30) < 0.26 + 0.18 * fleck, SKY, BLUE)
        out = np.where(np.abs(across) > 0.80 + 0.14 * fleck, TEAL, out)
        out = np.where((Y < 12) & (fleck < -0.42), NAVY, out)
        return np.where(Y < -13 + 5 * fleck, np.where(fleck > 0.35, TEAL, BELLY), out)
    m.tube([(0, -14, 2), (0, -5, -1), (0, 6, -4)], [10, 12.5, 9.5], plumage, 3)
    m.tube([(0, 6, -4), (-3.2, 17, -9), (-2.6, 29, -11), (0.4, 40, -12), (2.0, 46, -13)], [9, 5.9, 4.2, 3.7, 3.9], plumage, 2.5)
    for sd in (-1, 1):
        for k in range(6):  # the wings let down: long rust feathers
            a = math.radians(-100 + 13 * k)
            q = np.array([(12.5 + 0.6 * k) * sd, -1 - 0.6 * k, 0.5 * k])
            d = np.array([math.cos(a) * sd, math.sin(a), 0])
            m.tube([q, q + d * 13, q + d * (25 - 0.8 * k)], [2.3, 2.5, 1.0], RUST if k % 2 == 0 else DARK, 0.2)
        m.tube([(5 * sd, -24, 0), (5.6 * sd, -32, 1), (5.2 * sd, -41, -1)], [2.4, 1.4, 1.3], LEG, 0.5)
        for dx in (-4.5, 0, 4.5):
            m.cone((5.2 * sd, -41, -1), (5.2 * sd + dx, -42.6, -7), 1.2, 0.8, LEG, 0)
    h = Frame(m, (3.4, 50, -14), (0.86, -0.06, -0.51))
    h.ell((0, 0, 0), (6.2, 5.3, 4.7), BLUE, 2)
    h.cone((4.5, -0.8, 0), (12.5, -2.8, 0), 2.1, 0.7, BEAK, 0)
    h.paint(lambda f, u, s: (f > -5) & (f < 5.4) & (np.abs(s) > 1.6) & (np.abs(u - 2.5) < 0.6), WHITE)  # above and below the eye
    h.paint(lambda f, u, s: (f > -4) & (f < 4.2) & (np.abs(s) > 1.6) & (np.hypot((f - 0.2) / 3.9, (u + 2.3) / 1.1) < 1), WHITE)
    h.paint(lambda f, u, s: (f > -5) & (f < 6.0) & (np.abs(s) > 1.2) & (np.abs(u - 0.4) < 0.95), INK_)  # the dark stripe it sits in
    h.paint(lambda f, u, s: (np.abs(s) > 2.5) & (np.hypot(f - 2.2, u - 1.0) < 0.62), WHITE)
    for k in range(7):  # crown: bare shafts, a small fan at the end of each
        a = math.radians(140 - 16 * k)
        c, d = np.array([2.2, 53, -13.5]), np.array([math.cos(a), math.sin(a), 0])
        for q in np.arange(3, 11, 0.9):
            m.sphere(c + d * q, 0.55, LEG, 0)
        m.ell(c + d * 12.6, (2.1, 2.1, 1.2), SKY, 0)
    lo = np.min([p.lo for p in m.parts], axis=0) - 3
    I, J, K, col, tone = m.sample(step)
    body = lo + np.stack([I, J, K], axis=1) * step

    fan = train(step)
    # the bird's shadow on its fan: a dark edge all round it and behind its crown, or the two run together in the glow
    shade, r2 = np.ones(len(fan)), np.full(len(fan), np.inf)
    outline = np.unique(np.round(body[:, :2] / 2.5), axis=0) * 2.5
    for x, y in outline:
        r2 = np.minimum(r2, (fan[:, 0] - x) ** 2 + (fan[:, 1] - 8 - y) ** 2)
    shade = np.clip((np.sqrt(r2) - 1.5) / 5, 0.28, 1)
    crown = np.hypot(fan[:, 0] - 2.2, fan[:, 1] - 8 - 55)
    shade = np.minimum(shade, np.clip((crown - 12) / 8, 0.22, 1))
    fan[:, 2:5] *= shade[:, None]
    paint = Image.fromarray(fan[:, 2:5].astype(np.uint8)[None]).quantize(56, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)
    first, colours = len(pal.hex), np.array(paint.getpalette()[:56 * 3]).reshape(-1, 3)
    pal.hex.extend("#%02X%02X%02X" % tuple(c) for c in colours)
    r = np.hypot(fan[:, 0], fan[:, 1]) / 100
    at = np.column_stack([fan[:, 0], fan[:, 1] - 8, 13 - 17 * r ** 2 - 1.2 * fan[:, 5]])  # (curving round toward the viewer, its eyes proud)
    cells = np.concatenate([np.round((at - lo) / step).astype(int), np.round((body - lo) / step).astype(int)])
    cells -= cells.min(axis=0)
    return pal.hex, *cells.T, np.concatenate([first + np.asarray(paint)[0], col]), np.concatenate([np.ones(len(fan), int), np.minimum(tone, 1)])



# ------------------------------------------------------------------------------------------------ the scene before the first (song_demo.py)
def kitsune():
    """The nine-tailed fox, sitting, its tails fanned out behind it: red marks on the face, a golden bell on a red cord."""
    pal = Pal()
    FUR, DEEP, DARK, CREAM, INK_, RED, GOLD, SOCK = (pal("#E86008"), pal("#C03C04"), pal("#5C1404"), pal("#E8D0A4"), pal(INK), pal("#D01020"), pal("#FFC420"),
                                                     pal("#50180C"))
    m = Model("kitsune")
    root = np.array([0.0, 26.0])
    for k in range(9):  # (every other one further back; each has a dark rim, or nine tails of one colour are one blob)
        a = math.radians(-92 + 23 * k)
        way, side = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        bend = 11 * (1 if a > 0.01 else -1 if a < -0.01 else 0.6)
        z, long = 18 + 9 * (k % 2), 112 if k % 2 == 0 else 100
        path = [root + way * long * q + side * bend * w for q, w in ((0.05, 0), (0.3, -0.7), (0.55, -0.4), (0.8, 0.7), (1.0, 2.2))]
        radii = [2.5, 6.0, 12.0, 13.5, 1.0]
        fine = np.array(path)
        fine = np.array([[np.interp(t, range(5), fine[:, 0]), np.interp(t, range(5), fine[:, 1]), np.interp(t, range(5), radii)] for t in np.linspace(0, 4, 41)])

        def ink(X, Y, Z, way=way, side=side, long=long, fine=fine):
            along, off, near = X * way[0] + (Y - root[1]) * way[1], X * side[0] + (Y - root[1]) * side[1], np.full(np.shape(X), 9.0)
            for x, y, r in fine:
                near = np.minimum(near, np.hypot(X - x, Y - y) / r)
            jag = 4.5 * np.abs((off / 4.5) % 2 - 1)
            c = np.where(along + jag > 0.74 * long, CREAM, np.where(along + jag > 0.66 * long, DEEP, np.where(along > 0.42 * long, FUR, DEEP)))
            return np.where((near > 0.80) & (along + jag < 0.74 * long), DARK, c)
        m.tube([(x, y, z - 3 * q) for q, (x, y) in enumerate(path)], radii, ink, 0)
    m.ell((0, 24, 3), (15, 21, 13), FUR, 3)                     # body, chest
    m.ell((0, 36, -3), (12, 16, 11), FUR, 3)
    m.ell((0, 37, -9), (9.5, 15, 8), CREAM, 1.0)
    for sd in (-1, 1):
        m.ell((14.5 * sd, 11, -1), (9, 12, 12), FUR, 1.0)       # haunch, hind foot
        m.ell((16 * sd, 2.5, -13), (5, 3.2, 7), SOCK, 0.5)
        m.tube([(7 * sd, 32, -10), (6.8 * sd, 17, -16), (6.4 * sd, 4, -17)], [5.6, 4.6, 4.0], FUR, 0.3)
        m.ell((6.4 * sd, 2.6, -19), (4.6, 3.0, 5.8), SOCK, 0.5)
    m.paint(lambda X, Y, Z: (Y < 14) & (np.abs(np.abs(X) - 6.4) < 5) & (Z < -11.5), SOCK)
    m.paint(lambda X, Y, Z: (Y < 24) & (np.abs(np.abs(X) - 11.6) < 0.9) & (Z < -3), DARK)  # between haunch and foreleg
    m.paint(lambda X, Y, Z: (np.abs(X) < 1.0) & (Y < 22) & (Z < 0), DARK)
    m.tube([(13.0 * math.sin(a), 51 + 1.5 * math.cos(a), -5 - 12 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 20)], [2.6, 2.6], RED, 0, 2)
    m.sphere((0, 45.5, -19), 5.0, GOLD, 0)
    # the tails lie in shadow round the body and the head, and those stand out
    m.paint(lambda X, Y, Z: (Z > 9) & ((np.hypot(X / 23, (Y - 73) / 22) < 1) | (np.hypot(X / 30, (Y - 24) / 34) < 1)), DARK)
    h = Frame(m, (0, 71, -9), (-0.14, -0.05, -1))
    h.ell((0, 0, 0), (15, 15, 19.5), FUR, 2.5)
    for sd in (-1, 1):
        h.ell((4, -6.5, 11 * sd), (10, 7.5, 9.5), CREAM, 1.0)   # cheeks, with tufts
        h.cone((0, -6, 16 * sd), (-2, -11, 26 * sd), 5.4, 0.8, CREAM, 1.0)
        h.cone((-1, 9, 12 * sd), (-2, 36, 19 * sd), 8.8, 1.0, FUR, 0.6)
        h.paint(lambda f, u, s, sd=sd: (f > 1.5) & (u > 14) & (np.abs(s - (8.6 + 0.29 * u) * sd) < 0.24 * (33 - u)), RED, 60)
        h.paint(lambda f, u, s, sd=sd: (u > 28) & (f > -5) & (s * sd > 5) & (s * sd < 25), SOCK, 60)
        for q in (0, 1):                                        # red marks on the cheeks
            h.paint(lambda f, u, s, sd=sd, q=q: (f > 0) & (np.abs(u + 6.4 + 4.0 * q - 0.35 * (np.abs(s) - 13)) < 1.1) & (s * sd > 12.0 + q) & (s * sd < 21), RED, 40)
        h.paint(lambda f, u, s, sd=sd: (f > 3) & (np.hypot((u - 12.6 - 0.3 * (s * sd - 7)) / 1.8, (s - 7.6 * sd) / 3.6) < 1), CREAM, 40)
    h.cone((11, -6, 0), (24, -7, 0), 7.4, 3.6, CREAM, 1.5)
    h.paint(lambda f, u, s: (f > 11.5) & (u > -3.6) & (np.abs(s) < 4.6), FUR, 40)
    h.ell((26.5, -5.0, 0), (2.8, 2.6, 3.4), INK_, 0)
    h.paint(lambda f, u, s: (f > 13) & (np.abs(np.hypot(np.abs(s) - 3.2, u + 9.0) - 3.2) < 0.7) & (u < -9.0), INK_, 40)
    h.paint(lambda f, u, s: (f > 8) & (np.hypot((u - 10.5) / 4.6, s / 1.9) < 1), RED, 40)
    h.eyes(11.2, 2.4, 8.6, 5.0, GOLD, INK_, pupil=0.42, look=(0.97, 0.0, 0.22), rim=False)
    for sd in (-1, 1):  # (slanted lids: a fox, not an owl)
        h.paint(lambda f, u, s, sd=sd: (f > 9) & (np.abs(u - 6.2 - 0.42 * (s * sd - 8.6)) < 1.5) & (np.abs(s * sd - 9.0) < 6.6), INK_, 40)
        h.paint(lambda f, u, s, sd=sd: (f > 9) & (u - 7.6 - 0.42 * (s * sd - 8.6) > 0) & (u < 11) & (np.abs(s * sd - 9.0) < 5.4) & (np.hypot(u - 2.4, s * sd - 8.6) < 6.5), FUR, 40)
    return deep(solid(m, pal, 27000))


def blossom():
    """One cherry blossom: five notched petals, cupped, deep pink at the heart, golden stamens."""
    pal = Pal()
    PALE, PINK, ROSE, EDGE, GOLD = pal("#F088B0"), pal("#E04C88"), pal("#A81050"), pal("#FFC0D8"), pal("#FFC828")
    m = Model("blossom")
    R = 40.0
    for k in range(5):
        a = 2 * math.pi * k / 5
        out, side = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        outline = smooth([(0, 2.5), (0.30, 9.5), (0.62, 13.8), (0.86, 11.6), (1.0, 6.4), (0.90, 0), (1.0, -6.4), (0.86, -11.6), (0.62, -13.8), (0.30, -9.5), (0, -2.5)], 5)
        edge = poly([(R * q, w) for q, w in outline])

        def local(X, Y, Z, out=out, side=side):
            l, w = X * out[0] + Y * out[1], X * side[0] + Y * side[1]
            return l, w, Z + 9.0 * (l / R) ** 2 - 0.022 * w * w - 1.2 * (k % 2)

        def sdf(X, Y, Z, local=local, edge=edge):
            l, w, z = local(X, Y, Z)
            return np.maximum(edge(l, w), np.abs(z) - 1.3) * 0.8

        def ink(X, Y, Z, local=local, edge=edge):
            l, w, z = local(X, Y, Z)
            vein = np.abs((np.arctan2(w, l + 6) * 12) % 1 - 0.5) < 0.13
            c = np.where(l < 0.34 * R + 3 * np.cos(w), ROSE, np.where((l < 0.62 * R) | vein, PINK, PALE))
            return np.where(edge(l, w) > -1.5, EDGE, c)
        m.parts.append(sculpt.Part(np.array([-R - 4, -R - 4, -16.0]), np.array([R + 4, R + 4, 16.0]), sdf, ink, 0.0))
    for k in range(15):
        a, r = 2 * math.pi * k / 15, 10.5 if k % 2 else 14.0
        end = (r * math.sin(a), r * math.cos(a), -11.0)
        m.cone((0, 0, -1), end, 0.7, 0.6, EDGE, 0)
        m.sphere(end, 1.7, GOLD, 0)
    m.sphere((0, 0, -2), 3.6, GOLD, 0)
    return deep(solid(m, pal, 12500))


def foxfire():
    """A will-o'-the-wisp: a blue flame, bright at the heart, its tip curling away."""
    pal = Pal()
    OUTER, MID, INNER, CORE = pal("#1038D0"), pal("#1480F0"), pal("#38C8F8"), pal("#D8F4FF")
    m = Model("foxfire")
    outlines = [([(0, -22), (15, -17), (20, -3), (17, 10), (19, 22), (11, 18), (9, 30), (13, 47), (0, 36), (-9, 21), (-13, 28), (-18, 14), (-20, 0), (-15, -16)], 8, OUTER, 0),
                ([(0, -19), (11, -14), (14, -3), (9, 8), (4, 18), (6, 30), (-3, 20), (-9, 8), (-13, -4), (-10, -15)], 9, MID, -3),
                ([(0, -16), (7, -12), (9, -4), (4, 6), (1, 13), (-5, 6), (-8, -3), (-7, -11)], 9, INNER, -6)]
    for pts, thick, color, z in outlines:
        pillow(m, smooth(pts, 6), thick, color, 0, z)
    m.ell((0, -8, -12), (4, 5.5, 5), CORE, 0)
    for x, y, r in ((25, 20, 2.4), (-25, 24, 2.0), (22, -24, 1.8), (-9, 48, 2.2)):
        m.sphere((x, y, 0), r, INNER, 0)
    return deep(solid(m, pal, 7000))


FIGURES = {f.__name__: f for f in (star, heart, music_notes, wireframe, paper_plane, mt_fuji, wave, bonsai, skytree, snake, pig, rooster, dog, octopus, sea_turtle, phoenix, peacock,
                                   kitsune, blossom, foxfire)}
