"""Showcase firework shells in 3D: Japan and Tokyo, weather, creatures and nature, and geometry.

Solid shapes are sculpted with cine/sculpt.py's distance fields; lattices, wings, arcs and wireframes are drawn as
lines, filled triangles and dotted surfaces (sculpt.Points). Every star is lit or shaded by which way its surface
faces. Black marks (butterfly veins, koi eyes) are gaps. Writes cine/shapes/<name>.json and preview sheets
(cine/shapes/preview_shapes_*.png).

Run: python cine/shapes3d.py [name ...]
"""
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt  # noqa: E402
from sculpt import GAP, Model, Points  # noqa: E402
import zodiac3d  # noqa: E402  (preview drawing)

OUT = os.path.join(HERE, "shapes")


class Pal:
    """Colour names to palette indices, built as a shape uses them."""

    def __init__(self):
        self.hex = []

    def __call__(self, h):
        if h not in self.hex:
            self.hex.append(h)
        return self.hex.index(h)


def solid(m, pal, target):
    I, J, K, col, tone, _ = m.build(target)
    return pal.hex, I, J, K, col, tone


def points_at(draw, target, step=1.0):
    """Redraws with a grid step that gives about `target` stars."""
    for _ in range(5):
        pal = Pal()
        p = Points(step)
        draw(p, pal)
        n = len(p.cells)
        if abs(n - target) < target * 0.08:
            break
        step *= math.sqrt(n / target)
    I, J, K, col, tone = p.arrays()
    return pal.hex, I, J, K, col, tone


def rot_x(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c])


def rot_y(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c])


# ------------------------------------------------------------------------------------------------ Japan & Tokyo
def torii():
    pal = Pal()
    RED, GOLD, DARK = pal("#E8402E"), pal("#F8C850"), pal("#6A5048")
    m = Model("torii")
    for s in (-1, 1):
        m.cone((30 * s, 2, 0), (27.5 * s, 58, 0), 3.4, 2.8, RED, 0.5)
        m.ell((30 * s, 2.5, 0), (4.6, 2.5, 4.6), DARK, 0.5)
    m.tube([(-42, 46, 0), (42, 46, 0)], [2.0, 2.0], RED, 0.2)  # nuki
    m.tube([(-44, 56, 0), (0, 55.5, 0), (44, 56, 0)], [2.4, 2.4], RED, 0.2)  # shimaki
    m.tube([(-52, 63, 0), (-30, 60, 0), (0, 59.2, 0), (30, 60, 0), (52, 63, 0)], [2.6, 2.6], RED, 0.4)  # kasagi
    m.paint(lambda X, Y, Z: Y > 61.2 - 0.0, GOLD)
    m.cone((0, 47, 0), (0, 55, 0), 1.8, 1.8, RED, 0.2)
    m.ell((0, 51, -2), (4, 3, 0.6), GOLD, 0)  # name plaque
    return solid(m, pal, 11000)


def tokyo_tower():
    def draw(p, pal):
        ORANGE, WHITE, WARM = pal("#F05A28"), pal("#F4F1EA"), pal("#F8E0A0")

        def w(y):
            return 22 * (1 - y / 128) ** 1.7 + 2.6

        def col(y):
            return ORANGE if int(y // 12) % 2 == 0 else WHITE

        levels = [y for y in np.arange(0, 122, 6.0)]
        corners = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
        for (a, b) in corners:
            for y0, y1 in zip(levels[:-1], levels[1:]):
                p.line((a * w(y0), y0, b * w(y0)), (a * w(y1), y1, b * w(y1)), col(y0))
        for i in range(4):
            (a0, b0), (a1, b1) = corners[i], corners[(i + 1) % 4]
            for y0, y1 in zip(levels[:-1], levels[1:]):
                P0 = lambda y: np.array((a0 * w(y), y, b0 * w(y)))
                P1 = lambda y: np.array((a1 * w(y), y, b1 * w(y)))
                c = col(y0)
                p.line(P0(y0), P1(y0), c)
                p.line(P0(y0), P1(y1), c)
                p.line(P1(y0), P0(y1), c)
        for yd, hh, extra in ((48, 6, 3.2), (88, 4, 2.0)):  # observation decks, lit windows
            for y in np.arange(yd, yd + hh, p.step):
                ww = w(yd) + extra
                for t in np.arange(-ww, ww, p.step):
                    for (x, z, nrm) in ((t, ww, (0, 0, 1)), (t, -ww, (0, 0, -1)), (ww, t, (1, 0, 0)), (-ww, t, (-1, 0, 0))):
                        p.put((x, y, z), WARM if int((y - yd) / 1.2) % 2 == 0 else WHITE, nrm)
        p.line((0, 118, 0), (0, 142, 0), ORANGE, width=0.8)
        p.line((0, 130, 0), (0, 142, 0), WHITE, width=0.6)
    return points_at(draw, 11000, 0.7)


def crane():
    def draw(p, pal):
        RED, PINK, GOLD = pal("#E84050"), pal("#F4A0B0"), pal("#F8D060")
        F, K, T = np.array([9, 2, 0]), np.array([-9, 2, 0]), np.array([0, 9, 0])
        for s in (-1, 1):
            L = np.array([0, -3, 6 * s])
            p.tri(F, T, L, RED, GOLD)
            p.tri(K, T, L, PINK, GOLD)
            # wings: a big outer panel and an inner fold, raised up and out
            root_f, root_b = (9, 7, 0), (-11, 7, 0)
            tip_f, tip_b = (4, 26, 38 * s), (-16, 22, 34 * s)
            p.tri(root_f, root_b, tip_b, RED, GOLD)
            p.tri(root_f, tip_b, tip_f, RED, GOLD)
            p.tri(root_f, root_b, (-2, 12, 16 * s), PINK, GOLD)  # the inner fold
        p.tri((7, 2, 0), (9, 5, 0), (25, 25, 0), RED, GOLD)  # neck
        p.tri((25, 25, 0), (23, 24, 0), (31, 20, 0), RED, GOLD)  # head
        p.tri((-7, 2, 0), (-9, 5, 0), (-27, 22, 0), PINK, GOLD)  # tail
    return points_at(draw, 9000, 0.35)


# ------------------------------------------------------------------------------------------------ weather
def sun():
    pal = Pal()
    CORE, MID, RAY, RIM = pal("#FFE070"), pal("#F8B040"), pal("#F48A30"), pal("#FFF0B0")
    m = Model("sun")
    m.sphere((0, 0, 0), 17, CORE, 0)
    m.paint(lambda X, Y, Z: np.sqrt(X * X + Y * Y) > 12, MID)
    m.tube([(20 * math.cos(a), 20 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 33)], [1.0, 1.0], RIM, 0, steps=2)
    for k in range(16):
        a = k * 2 * math.pi / 16
        L = 42 if k % 2 == 0 else 32
        m.cone((22 * math.cos(a), 22 * math.sin(a), 0), (L * math.cos(a), L * math.sin(a), 0), 3.2 if k % 2 == 0 else 2.4,
               0.3, RAY, 0.3)
    return solid(m, pal, 10000)


def rainbow():
    def draw(p, pal):
        bands = ["#F04848", "#F89040", "#F8D848", "#70D860", "#50B8F0", "#6070E8", "#A868E0"]
        cols = [pal(h) for h in bands]
        CLOUD = pal("#F4F1EA")
        for i, c in enumerate(cols):
            r0 = 58 - i * 3.2
            for r in np.arange(r0 - 3.0, r0, p.step):
                n = int(math.pi * r / (p.step * 0.8))
                for k in range(n + 1):
                    a = math.pi * k / n
                    for z in (-1.0, 1.0):
                        p.put((r * math.cos(a), r * math.sin(a), z), c, (0, 0.6, -0.8))
        for x in (-48.5, 48.5):  # clouds at the feet
            for (dx, dy, rr) in ((-6, 0, 5), (0, 3, 6.5), (6, 0, 5), (0, -2, 5)):
                p.ball((x + dx, dy, 0), rr, CLOUD)
    return points_at(draw, 11000, 0.7)


def umbrella():
    def draw(p, pal):
        A, B, RIB, HANDLE = pal("#F06890"), pal("#FBE6C4"), pal("#F8D060"), pal("#B87040")
        R = 40
        for th in np.arange(0.0, math.radians(58), p.step / R):
            n = max(1, int(2 * math.pi * R * math.sin(th) / (p.step * 0.9)))
            for k in range(n):
                ph = 2 * math.pi * k / n
                panel = int(ph / (2 * math.pi / 8))
                # scalloped edge between ribs
                edge = math.radians(58) - 0.08 * abs(math.sin(ph * 4))
                if th > edge:
                    continue
                v = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])
                near_rib = abs(((ph + math.pi / 8) % (math.pi / 4)) - math.pi / 8) < p.step / (R * max(math.sin(th), 0.05))
                p.put(v * R - np.array([0, R - 20, 0]), RIB if near_rib else (A if panel % 2 == 0 else B), v)
        p.ball((0, 21.5, 0), 1.6, RIB)
        p.line((0, 20, 0), (0, -26, 0), HANDLE, width=0.8)
        for a in np.linspace(0, math.pi, 12):  # the hook of the handle
            p.ball((5 - 5 * math.cos(a), -26 - 5 * math.sin(a), 0), 1.0, HANDLE)
    return points_at(draw, 10000, 0.7)


def storm():
    pal = Pal()
    CLOUD, BELLY, BOLT, RAIN = pal("#E8E8F0"), pal("#A8A8C0"), pal("#FFE050"), pal("#78B8F0")
    m = Model("storm")
    rnd = random.Random(7)
    for (x, y, z, r) in ((-18, 0, 0, 12), (-4, 6, 2, 15), (12, 3, -1, 13), (24, -2, 1, 9), (-28, -3, 0, 8),
                         (2, -4, 6, 11), (6, -3, -7, 10)):
        m.sphere((x, y, z), r, CLOUD, 4)
    m.paint(lambda X, Y, Z: Y < -6, BELLY)
    m.tube([(3, -10, 0), (-6, -24, 2), (5, -26, 0), (-4, -46, -1)], [2.2, 1.0], BOLT, 0, steps=2)
    for _ in range(22):
        x, z = rnd.uniform(-30, 30), rnd.uniform(-8, 8)
        if abs(x) < 8:
            continue
        y = rnd.uniform(-20, -10)
        m.cone((x, y, z), (x - 1.5, y - 9, z), 0.6, 0.3, RAIN, 0)
    return solid(m, pal, 11000)


# ------------------------------------------------------------------------------------------------ creatures & nature
def koi():
    """A kohaku koi seen from above, swimming in a curve: its back faces the viewer (both faces are patterned)."""
    pal = Pal()
    WHITE, RED, FIN, GOLD = pal("#F4F1EA"), pal("#E84838"), pal("#FBE6C4"), pal("#F8D060")
    m = Model("koi")
    path = [(42, 0, 0), (28, 4, 0), (12, 6, 0), (-4, 3, 0), (-18, -2, 0), (-30, -4, 0)]
    m.tube(path, [5.0, 8.0, 8.5, 6.5, 4.0, 2.0], WHITE, 2.5)
    for s in (-1, 1):
        m.ell((24, 4 + 9.5 * s, 0), (6.5, 4.5, 0.9), FIN, 1)  # pectoral fins
        m.ell((-37, -4 + 5 * s, 0), (8.5, 4.2, 0.9), FIN, 1.5)  # tail lobes
        m.ell((8, 6 + 9.5 * s, 0), (3.5, 2.5, 0.8), FIN, 0.8)  # pelvic fins
    for z in (-1, 1):
        for (c, r) in (((36, 1.5, 4.5 * z), 3.8), ((22, 5, 7 * z), 5.5), ((6, 5.5, 7 * z), 6.0), ((-10, 0.5, 5 * z), 4.2)):
            m.paint(lambda X, Y, Z, c=c, r=r: (X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2 < r * r, RED)
    for s in (-1, 1):
        m.tube([(45, 2 * s, 0), (49, 4 * s, 0), (51, 7 * s, 0)], [0.6, 0.3], GOLD, 0)  # barbels
        m.paint(sculpt_mask((38, 0.6 + 4.6 * s, 0), 1.3), GAP)
    return solid(m, pal, 12000)


def sculpt_mask(c, r):
    return lambda X, Y, Z: (X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2 <= r * r


def butterfly():
    """A monarch seen from above, wings spread toward the viewer in a shallow V. Its black border and veins are
    gaps, so the orange panels read as stained glass."""
    def draw(p, pal):
        ORANGE, AMBER, WHITE, BODY = pal("#F08A30"), pal("#F8B850"), pal("#F4F1EA"), pal("#8A5838")
        lift = math.tan(math.radians(22))

        def wing(cx, cy, rx, ry, rot, nveins, fore):
            c, s_ = math.cos(rot), math.sin(rot)
            for u in np.arange(-rx, rx, p.step):
                for v in np.arange(-ry, ry, p.step):
                    e = (u / rx) ** 2 + (v / ry) ** 2
                    if e > 1:
                        continue
                    X, Y = cx + u * c - v * s_, cy + u * s_ + v * c
                    if X < 1.5:
                        continue
                    d = math.hypot(X, Y)
                    ang = math.atan2(Y, X)
                    off = abs(((ang * nveins / math.pi) + 0.5) % 1 - 0.5) * math.pi / nveins * d
                    if e > 0.8:
                        spot = 0.85 < e < 0.95 and int((ang + 4) * 9) % 2 == 0
                        if not spot:
                            continue
                        col = WHITE
                    elif off < 0.55 and d > 5:
                        continue  # vein
                    else:
                        col = AMBER if d < 9 else ORANGE
                    for sgn in (-1, 1):
                        nrm = np.array((-sgn * lift, 0.0, 1.0))
                        p.put((sgn * X, Y, X * lift), col, nrm, two_sided=True, over=fore)

        wing(18, 9, 19, 12.5, math.radians(22), 7, True)  # forewings, drawn first and on top
        wing(13, -10, 13, 11, math.radians(-25), 5, False)  # hindwings
        for y in np.arange(-16, 14, p.step * 2):
            p.ball((0, y, 0), 1.6 + 0.8 * math.sin((y + 16) / 30 * math.pi), BODY)
        p.ball((0, 16, 0), 2.6, BODY)
        for sgn in (-1, 1):
            p.line((sgn * 1, 17.5, 0), (sgn * 7, 30, 1), BODY)
            p.ball((sgn * 7, 30, 1), 1.1, ORANGE)
    return points_at(draw, 10000, 0.5)


def sakura():
    pal = Pal()
    BARK, PETAL, PALE, CENTRE = pal("#8A5838"), pal("#F7B0C8"), pal("#FBE0EA"), pal("#E84860")
    m = Model("sakura")
    rnd = random.Random(3)
    main = [(-50, -20, 0), (-30, -8, 3), (-10, -4, -2), (10, 4, 2), (30, 8, 0), (48, 18, -3)]
    m.tube(main, [4.0, 3.2, 2.6, 2.0, 1.4, 0.8], BARK, 1.5)
    twigs = [[(-24, -7, 2), (-20, 6, 6), (-14, 16, 4)], [(0, 0, 0), (4, 14, -6), (12, 22, -4)],
             [(20, 6, 1), (24, -6, 6), (30, -12, 8)], [(-38, -14, -1), (-42, -2, -6), (-36, 6, -8)]]
    for tw in twigs:
        m.tube(tw, [1.4, 0.6], BARK, 0.8)
    spots = []
    for path in [main] + twigs:
        for i in range(len(path) - 1):
            a, b = np.array(path[i], float), np.array(path[i + 1], float)
            for t in (0.3, 0.75):
                spots.append(a + (b - a) * t + np.array([rnd.uniform(-3, 3), rnd.uniform(1, 5), rnd.uniform(-3, 3)]))
    for c in spots:  # five-petal blossoms, each facing its own way
        yaw, tilt = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.8, 0.8)
        for k in range(5):
            a = k * 2 * math.pi / 5 + rnd.uniform(-0.1, 0.1)
            d = rot_y(rot_x(np.array([math.cos(a), math.sin(a), 0.0]), tilt), yaw)
            m.ell(c + d * 2.6, (1.9, 1.9, 1.9), PETAL if k % 2 else PALE, 0.6)
        m.sphere(c, 0.9, CENTRE, 0.2)
    return solid(m, pal, 12000)


def jellyfish():
    def draw(p, pal):
        BELL, RIM, ARM, TENT = pal("#E890D8"), pal("#F4C0F0"), pal("#F07FB8"), pal("#78D0F0")
        R = 26
        for th in np.arange(0.0, math.radians(80), p.step / R):
            n = max(1, int(2 * math.pi * R * math.sin(th) / (p.step * 1.3)))
            for k in range(n):
                ph = 2 * math.pi * k / n
                v = np.array([math.sin(th) * math.cos(ph), math.cos(th) * 0.75, math.sin(th) * math.sin(ph)])
                stripe = abs(((ph * 8 / (2 * math.pi)) % 1) - 0.5) < 0.12
                p.put(v * R, RIM if stripe else BELL, v)
        for k in range(48):  # frilled rim
            ph = 2 * math.pi * k / 48
            y = R * math.cos(math.radians(80)) * 0.75 - 1.5 * (k % 2)
            p.ball((R * math.sin(math.radians(80)) * math.cos(ph), y, R * math.sin(math.radians(80)) * math.sin(ph)), 1.0, RIM)
        for k in range(4):  # oral arms: wavy ribbons
            ph = k * math.pi / 2 + 0.4
            pts = [(6 * math.cos(ph) + 3 * math.sin(t * 0.25), 2 - t, 6 * math.sin(ph) + 3 * math.cos(t * 0.25)) for t in np.arange(0, 44, 0.6)]
            for q in pts:
                p.ball(q, 1.3, ARM)
        for k in range(16):  # long thin tentacles
            ph = 2 * math.pi * k / 16
            r0 = R * math.sin(math.radians(78))
            prev = None
            for t in np.arange(0, 70, p.step):
                q = ((r0 - t * 0.08) * math.cos(ph) + 2.5 * math.sin(t * 0.12 + k), 3 - t,
                     (r0 - t * 0.08) * math.sin(ph) + 2.5 * math.cos(t * 0.1 + k))
                p.put(q, TENT)
    return points_at(draw, 11000, 0.6)


# ------------------------------------------------------------------------------------------------ geometric
def planet():
    def draw(p, pal):
        bands = [pal(h) for h in ("#F8D890", "#E8A860", "#F4C888", "#D88850", "#FBE6C4")]
        RING, RING2 = pal("#FBE6C4"), pal("#D8B880")
        R = 22
        m = int(4 * math.pi * R * R / (p.step * p.step))
        g = math.pi * (3 - math.sqrt(5))
        for i in range(m):
            y = 1 - 2 * (i + 0.5) / m
            rr = math.sqrt(1 - y * y)
            v = np.array([rr * math.cos(g * i), y, rr * math.sin(g * i)])
            band = bands[int((y + 1) * 5 + 0.3 * math.sin(v[0] * 6)) % len(bands)]
            p.put(v * R, band, v)
        tilt = math.radians(24)
        for r in np.arange(30, 50, p.step):
            if 40 < r < 41.8:  # the Cassini-like gap
                continue
            n = int(2 * math.pi * r / (p.step * 1.1))
            for k in range(n):
                a = 2 * math.pi * k / n
                q = rot_x(np.array([r * math.cos(a), 0, r * math.sin(a)]), tilt)
                p.put(q, RING if int(r / 3) % 2 == 0 else RING2, rot_x(np.array([0, 1, 0]), tilt))
    return points_at(draw, 12000, 0.8)


def helix():
    def draw(p, pal):
        A, B, A2, B2 = pal("#50B8F0"), pal("#F08A30"), pal("#A8E0FF"), pal("#F8D060")
        r, H, turns = 14, 110, 3
        for t in np.arange(0, 1, p.step / (2 * math.pi * r * turns)):
            a = t * turns * 2 * math.pi
            y = t * H - H / 2
            for off, c in ((0, A), (math.pi, B)):
                q = np.array([r * math.cos(a + off), y, r * math.sin(a + off)])
                p.ball(q, 1.6, c) if int(t * 4000) % 3 == 0 else p.put(q, c)
        for k in range(int(turns * 10)):
            t = (k + 0.5) / (turns * 10)
            a = t * turns * 2 * math.pi
            y = t * H - H / 2
            qa = np.array([r * math.cos(a), y, r * math.sin(a)])
            qb = np.array([r * math.cos(a + math.pi), y, r * math.sin(a + math.pi)])
            mid = (qa + qb) / 2
            p.line(qa, mid, A2, width=0.7)
            p.line(mid, qb, B2, width=0.7)
    return points_at(draw, 9000, 0.6)


def galaxy():
    FACE = math.radians(-62)  # tip the disc up so it faces the viewer at an angle

    def draw(p, pal):
        CORE, GOLD, BLUE, WHITE, PINK = pal("#FFF0C8"), pal("#F8C860"), pal("#78B8F8"), pal("#E8F0FF"), pal("#F07FB8")
        rnd = random.Random(11)
        for _ in range(int(2600 / p.step)):  # the bulge
            v = np.array([rnd.gauss(0, 6), rnd.gauss(0, 3.5), rnd.gauss(0, 6)])
            p.put(rot_x(v, FACE), CORE if np.linalg.norm(v) < 6 else GOLD)
        for arm in range(2):
            for _ in range(int(6000 / p.step)):
                th = rnd.uniform(0.2, 3.2 * math.pi)
                r = 6 * math.exp(0.18 * th)
                if r > 52:
                    continue
                a = th + arm * math.pi
                q = np.array([r * math.cos(a) + rnd.gauss(0, 2 + r * 0.06), rnd.gauss(0, 1.2),
                              r * math.sin(a) + rnd.gauss(0, 2 + r * 0.06)])
                c = GOLD if r < 14 else (PINK if rnd.random() < 0.05 else (WHITE if rnd.random() < 0.3 else BLUE))
                p.put(rot_x(q, FACE), c)
    return points_at(draw, 10000, 0.7)


def wireframe():
    def draw(p, pal):
        EDGE, NODE, CUBE = pal("#60D8F0"), pal("#E060C8"), pal("#F8D060")
        ph = (1 + math.sqrt(5)) / 2
        verts = []
        for a in (-1, 1):
            for b in (-1, 1):
                verts += [(0, a, b * ph), (a, b * ph, 0), (b * ph, 0, a)]
        verts = [np.array(v) / math.sqrt(1 + ph * ph) * 40 for v in verts]
        for i in range(12):
            for j in range(i + 1, 12):
                if abs(np.linalg.norm(verts[i] - verts[j]) - 40 / math.sqrt(1 + ph * ph) * 2) < 1:
                    p.line(verts[i], verts[j], EDGE, width=0.6)
        for v in verts:
            p.ball(v, 2.2, NODE)
        cube = [rot_y(rot_x(np.array([x, y, z]) * 14, 0.6), 0.5) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for i in range(8):
            for j in range(i + 1, 8):
                if abs(np.linalg.norm(cube[i] - cube[j]) - 28) < 0.5:
                    p.line(cube[i], cube[j], CUBE, width=0.5)
    return points_at(draw, 9000, 0.6)


# ------------------------------------------------------------------------------------------------ the second set
# Fronts face -z: the side the camera sees when a shell is not turned.

def implicit(m, f, lo, hi, color, blend=0.5):
    """A part from an implicit function f(X, Y, Z) <= 0 inside (not a true distance; fine for sampling)."""
    m.parts.append(sculpt.Part(np.array(lo, float), np.array(hi, float), f, color, blend))


def phoenix():
    """A phoenix rising: wings spread wide and raised, a crest of plumes, and five long tail plumes with eye spots."""
    pal = Pal()
    CRIM, ORANGE, GOLD, PALE, EYE = pal("#E83828"), pal("#F47A28"), pal("#F8C048"), pal("#FCE8A8"), pal("#6A38C8")
    m = Model("phoenix")
    m.ell((0, 0, 0), (7, 11, 6), GOLD, 2)
    m.tube([(0, 8, 0), (3, 16, 0), (7, 22, 0)], [4.5, 3.0, 2.4], GOLD, 1.5)
    m.sphere((8, 25, 0), 4.2, ORANGE, 1.5)
    m.cone((11, 25, 0), (17, 23, 0), 1.6, 0.3, PALE, 0.4)  # beak
    for k in range(5):  # crest
        a = math.radians(100 + k * 16)
        m.cone((7, 28, 0), (7 + 13 * math.cos(a), 28 + 13 * math.sin(a), 0), 0.9, 0.3, CRIM, 0.3)
        m.sphere((7 + 13.5 * math.cos(a), 28 + 13.5 * math.sin(a), 0), 1.1, GOLD, 0.2)
    for sd in (-1, 1):  # wings: an arm, then feathers fanning upward and out
        shoulder = np.array([4.0 * sd, 6, 0])
        elbow = np.array([22.0 * sd, 18, 2])
        wrist = np.array([40.0 * sd, 30, 3])
        m.tube([shoulder, elbow, wrist], [3.5, 2.6, 1.6], GOLD, 1.5)
        for k in range(11):
            t = k / 10
            base = shoulder + (elbow - shoulder) * min(1, t * 2) + (wrist - elbow) * max(0, t * 2 - 1)
            a = math.radians(115 - 95 * t) if sd > 0 else math.radians(65 + 95 * t)
            L = 16 + 22 * t
            tip = base + np.array([math.cos(a) * L, math.sin(a) * L * 0.9 + 4, 0.5])
            m.cone(base, tip, 2.0, 0.5, ORANGE if k % 2 else CRIM, 0.8)
    m.paint(lambda X, Y, Z: (np.abs(X) > 34), CRIM)  # wing tips glow red
    m.paint(lambda X, Y, Z: (np.abs(X) > 14) & (np.abs(X) < 24) & (Y > 26), PALE)
    for k in range(5):  # tail plumes
        sx = (k - 2) * 7
        pts = [(sx * 0.2, -9, 0), (sx * 0.6, -26, 1), (sx * 1.2 - 6, -42, 0), (sx * 1.6 + 4, -58, -1),
               (sx * 1.9 + 9, -70, 0)]
        m.tube(pts, [2.4, 1.8, 1.4, 1.0], ORANGE if k % 2 else CRIM, 0.8)
        e = pts[-1]
        m.ell((e[0], e[1] - 3, e[2]), (3.2, 4.2, 1.2), GOLD, 0.5)
        m.ell((e[0], e[1] - 3, e[2] - 0.9), (1.5, 2.0, 0.6), EYE, 0.2)
    m.paint(sculpt_mask((10, 26.5, -3.2), 1.1), GAP)
    m.paint(sculpt_mask((10, 26.5, 3.2), 1.1), GAP)
    return solid(m, pal, 16000)


def whale():
    """A humpback breaching upward with long white flippers, throat grooves and a spray of water from its blowhole."""
    pal = Pal()
    BLUE, BELLY, FLIP, SPRAY, DEEP = pal("#3A62C8"), pal("#E8F0FF"), pal("#C8D8F8"), pal("#9FE0FF"), pal("#2A4090")
    m = Model("whale")
    path = [(48, 0, 0), (34, 2, 0), (14, 3, 0), (-8, 1, 0), (-28, -2, 0), (-42, -1, 0)]
    m.tube(path, [7, 11, 12, 9, 5, 2.4], BLUE, 3)
    for sd in (-1, 1):
        m.cone((26, -5, 9 * sd), (6, -16, 30 * sd), 3.5, 1.5, FLIP, 1.5)  # pectoral flippers
        m.ell((-50, 0, 9 * sd), (8, 1.4, 8), BLUE, 2)  # flukes
    m.cone((-6, 11, 0), (-12, 15, 0), 2.5, 0.6, BLUE, 1.2)  # dorsal hump
    m.paint(lambda X, Y, Z: (Y < -3.5) & (X > 0) & (np.abs(Z) < 11), BELLY)
    m.paint(lambda X, Y, Z: (Y < -4) & (X > 10) & (np.abs(Z) < 9) & (np.sin(Z * 1.6) > 0.55), DEEP)  # throat grooves
    m.paint(lambda X, Y, Z: (Y > 6) & (np.sin(X * 0.45 + Z * 0.3) > 0.92), FLIP)  # barnacle flecks
    m.paint(sculpt_mask((42, 1.5, -5.4), 1.0), GAP)
    m.paint(sculpt_mask((42, 1.5, 5.4), 1.0), GAP)
    rnd = random.Random(5)
    for _ in range(40):  # spray: droplets rising and spreading from the blowhole
        t = rnd.random()
        a = rnd.uniform(0, 2 * math.pi)
        c = (30 + math.cos(a) * 8 * t, 12 + 30 * t - 10 * t * t, math.sin(a) * 8 * t)
        m.sphere(c, 1.3 - 0.6 * t, SPRAY if rnd.random() < 0.7 else BELLY, 0.2)
    return solid(m, pal, 15000)


def wave():
    """A great curling wave: a deep-blue wall that rises and curls over, foam claws along its crest, spray above."""
    def draw(p, pal):
        DEEP, MID, LIGHT, FOAM = pal("#2848A8"), pal("#3878D0"), pal("#78B8F0"), pal("#F4F8FF")
        # the wave's profile: a band around a curve that rises and curls back on itself
        cx = [(-70, -22), (-40, -18), (-12, -8), (8, 12), (18, 32), (14, 46), (2, 50), (-8, 44), (-8, 34), (0, 30)]
        pts = []
        for i in range(len(cx) - 1):
            a, b = np.array(cx[i], float), np.array(cx[i + 1], float)
            n = int(np.linalg.norm(b - a) / 0.5) + 1
            for k in range(n):
                pts.append(a + (b - a) * k / n)
        pts = np.array(pts)
        L = len(pts)
        thick = np.interp(np.arange(L), [0, L * 0.3, L * 0.6, L * 0.85, L - 1], [14, 12, 8, 4.5, 1.5])
        step = p.step
        xs = np.arange(-80, 30, step)
        ys = np.arange(-36, 60, step)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        dmin = np.full(X.shape, 1e9)
        imin = np.zeros(X.shape, int)
        for i in range(0, L, 2):
            d = np.hypot(X - pts[i, 0], Y - pts[i, 1]) - thick[i]
            better = d < dmin
            dmin[better] = d[better]
            imin[better] = i
        inside = (dmin <= 0) & (Y > -34)
        edge = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
        W = 18
        for (i, j) in zip(*np.nonzero(inside)):
            x, y = X[i, j], Y[i, j]
            t = imin[i, j] / L
            near_top = dmin[i, j] > -2.2 and t > 0.45
            col = FOAM if near_top else (LIGHT if t > 0.55 else (MID if t > 0.3 or y > -10 else DEEP))
            for z in (-W, W):
                p.put((x, y, z), col, (0, 0, -1 if z < 0 else 1), two_sided=True)
            if edge[i, j]:
                for z in np.arange(-W, W, step * 1.3):
                    p.put((x, y, z), FOAM if near_top else col)
        rnd = random.Random(9)
        for k in range(26):  # foam claws reaching out from the curl
            i = int(L * rnd.uniform(0.55, 0.97))
            base = pts[i]
            out = np.array([rnd.uniform(-1, 1), rnd.uniform(-0.2, 1)])
            out /= np.linalg.norm(out)
            z = rnd.uniform(-W, W)
            tip = base + out * (thick[i] + rnd.uniform(4, 9))
            p.line((base[0], base[1], z), (tip[0], tip[1], z), FOAM, width=0.6)
        for _ in range(500):  # spray
            i = int(L * rnd.uniform(0.5, 0.95))
            q = pts[i] + np.array([rnd.gauss(0, 6), abs(rnd.gauss(0, 7)) + thick[i]])
            p.put((q[0], q[1], rnd.uniform(-W, W)), FOAM)
    return points_at(draw, 13000, 0.7)


def maneki_neko():
    """A beckoning lucky cat: one paw raised, a red collar with a gold bell, a gold koban coin, calico patches."""
    pal = Pal()
    WHITE, RED, GOLD, PINK, CAL, BLACK = (pal("#F6F2EA"), pal("#E03838"), pal("#F8C840"), pal("#F4A0B0"),
                                          pal("#F08A30"), pal("#7A6A68"))
    m = Model("maneki_neko")
    m.ell((0, 16, 0), (15, 17, 13), WHITE, 3)  # body
    m.sphere((0, 41, 0), 14, WHITE, 3)  # head
    m.ell((0, 36.5, -9), (8, 5, 5), WHITE, 2)  # muzzle
    for sd in (-1, 1):
        m.cone((9 * sd, 50, 0), (12 * sd, 61, -1), 4.5, 0.8, WHITE, 1.5)  # ears
        m.ell((11.5 * sd, 57, -2.5), (1.5, 3.5, 0.8), PINK, 0.3)
        m.ell((9 * sd, 2, -6), (5.5, 3.5, 6), WHITE, 1.5)  # feet
    m.tube([(-11, 24, -6), (-17, 34, -8), (-17, 46, -7)], [4.5, 4.0, 4.2], WHITE, 1.5)  # raised paw
    m.sphere((-17, 48, -7), 5, WHITE, 1)
    m.tube([(11, 24, -6), (12, 14, -12)], [4.5, 4.0], WHITE, 1.5)  # the paw holding the coin
    m.ell((9, 12, -15), (6.5, 9, 1.5), GOLD, 0.6)  # koban
    m.tube([(-12, 6, 8), (-20, 10, 10), (-22, 20, 6)], [3, 2], WHITE, 1)  # tail
    ring = [(14 * math.cos(a), 29 + 1.5 * math.sin(a * 2), 12 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
    m.tube(ring, [2, 2], RED, 0.5, steps=2)
    m.sphere((0, 26, -12.5), 3.2, GOLD, 0.3)
    m.paint(lambda X, Y, Z: ((X - 6) ** 2 + (Y - 46) ** 2 < 30) & (Z > -6), CAL)  # calico patches
    m.paint(lambda X, Y, Z: ((X + 8) ** 2 + (Y - 14) ** 2 < 40) & (Z > 2), CAL)
    m.paint(lambda X, Y, Z: ((X - 9) ** 2 + (Y - 52) ** 2 < 14), BLACK)
    m.paint(lambda X, Y, Z: (np.abs(X + 17) < 4) & (Y > 50) & (Z < -9), PINK)  # paw pads
    m.paint(sculpt_mask((0, 38.5, -13.5), 1.6), PINK)  # nose
    for sd in (-1, 1):  # closed happy eyes: little arcs cut out
        m.paint(lambda X, Y, Z, sd=sd: (np.abs(np.hypot(X - 5.5 * sd, Y - 41.5) - 2.6) < 0.6) & (Y > 41.5) & (Z < -8), GAP)
        for dy in (-1, 1):
            m.tube([(6 * sd, 37 + dy, -12), (13 * sd, 37.5 + dy * 2, -13), (19 * sd, 38 + dy * 3, -12)], [0.5, 0.35], BLACK, 0)
    return solid(m, pal, 15000)


def lanterns():
    """A swag of red paper chochin lanterns on a curving cord, glowing, with gold caps and tassels."""
    pal = Pal()
    RED, GLOW, GOLD, CORD, WARM = pal("#E83830"), pal("#F87048"), pal("#F8C048"), pal("#B87040"), pal("#FFD890")
    m = Model("lanterns")
    xs = [-48, -24, 0, 24, 48]
    sag = lambda x: 18 - 0.006 * x * x
    m.tube([(x, sag(x) + 14, 0) for x in range(-60, 61, 10)], [0.7, 0.7], CORD, 0.3)
    for k, x in enumerate(xs):
        y = sag(x)
        h = 10 if k % 2 else 12
        m.ell((x, y, 0), (7.5, h, 7.5), RED, 1)
        m.ell((x, y + h - 0.5, 0), (4.5, 1.6, 4.5), GOLD, 0.5)
        m.ell((x, y - h + 0.5, 0), (4.5, 1.6, 4.5), GOLD, 0.5)
        m.cone((x, y + h + 1, 0), (x, sag(x) + 14, 0), 0.5, 0.5, CORD, 0.2)
        m.cone((x, y - h - 1, 0), (x, y - h - 8, 0), 1.2, 0.4, GOLD, 0.3)  # tassel
        m.paint(lambda X, Y, Z, y=y: np.sin((Y - y) * 1.9) > 0.8, GLOW)  # paper ribs
        m.paint(lambda X, Y, Z, x=x, y=y: (np.abs(X - x) < 3) & (np.abs(Y - y) < 4) & (Z < -5), WARM)  # glow spot
    return solid(m, pal, 12000)


def ferris_wheel():
    """The Odaiba-style Ferris wheel: two rims and spokes, rainbow lights round the rim, gondolas, an A-frame."""
    def draw(p, pal):
        rainbow = [pal(h) for h in ("#F04848", "#F89040", "#F8D848", "#70D860", "#50B8F0", "#6070E8", "#C068E0")]
        STEEL, HUB, GOND = pal("#D8E0F0"), pal("#F4F1EA"), pal("#F8E0A0")
        R = 50
        for z in (-5, 5):
            n = int(2 * math.pi * R / (p.step * 0.8))
            for k in range(n):
                a = 2 * math.pi * k / n
                p.put((R * math.cos(a), R * math.sin(a), z), rainbow[int(k / n * 7 * 2) % 7])
            p.ball((0, 0, z), 3, HUB)
            for k in range(36):
                a = 2 * math.pi * k / 36
                p.line((0, 0, z), (R * math.cos(a), R * math.sin(a), z), STEEL)
        for k in range(36):
            a = 2 * math.pi * k / 36
            q = np.array([(R + 3) * math.cos(a), (R + 3) * math.sin(a), 0])
            p.line((R * math.cos(a), R * math.sin(a), -5), (R * math.cos(a), R * math.sin(a), 5), STEEL)
            p.ball(q + np.array([0, -2.5, 0]), 1.8, GOND if k % 6 else rainbow[(k // 6) % 7])
        for sd in (-1, 1):
            p.line((0, 0, 0), (34 * sd, -66, -14), STEEL, width=0.8)
            p.line((0, 0, 0), (34 * sd, -66, 14), STEEL, width=0.8)
        p.line((-34, -66, -14), (34, -66, -14), STEEL)
        p.line((-34, -66, 14), (34, -66, 14), STEEL)
    return points_at(draw, 11000, 0.7)


def knot():
    """A (3, 5) torus knot drawn as a shaded tube whose colour flows along its length."""
    def draw(p, pal):
        cols = [pal(h) for h in ("#40D8F0", "#5890F0", "#A068E0", "#E060C8", "#F07FA0", "#F8B050", "#F8D860")]
        P, Q, R, r0, tr = 3, 5, 30, 13, 3.2
        n = int(2 * math.pi * (R + r0) * 5 / p.step)
        def c(t):
            return np.array([(R + r0 * math.cos(Q * t)) * math.cos(P * t), r0 * math.sin(Q * t),
                             (R + r0 * math.cos(Q * t)) * math.sin(P * t)])
        for k in range(n):
            t = 2 * math.pi * k / n
            a, b = c(t), c(t + 1e-3)
            tan = (b - a) / np.linalg.norm(b - a)
            u = np.cross(tan, [0, 1, 0]); u /= max(np.linalg.norm(u), 1e-6)
            v = np.cross(tan, u)
            col = cols[int((k / n) * len(cols) * 2) % len(cols)]
            m_ = max(6, int(2 * math.pi * tr / p.step))
            for j in range(m_):
                th = 2 * math.pi * j / m_
                nrm = u * math.cos(th) + v * math.sin(th)
                p.put(a + nrm * tr, col, nrm)
    return points_at(draw, 13000, 0.8)


def kiku():
    """A 3D chrysanthemum (the flower fireworks are named after): rows of curved petals opening toward the camera."""
    pal = Pal()
    rows = [("#F8D048", 10, 0.0), ("#F8B048", 17, 0.35), ("#F48848", 25, 0.7), ("#F06890", 33, 1.0),
            ("#F4A0C8", 40, 1.25)]
    CENTRE = pal("#E89028")
    m = Model("kiku")
    m.sphere((0, 0, 0), 7, CENTRE, 1)
    for ri, (hexc, L, lean) in enumerate(rows):
        col = pal(hexc)
        n = 14 + ri * 5
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (ri % 2)) / n
            d = np.array([math.cos(a), math.sin(a), 0.0])
            base = d * 4 + np.array([0, 0, -2])
            tip = d * L * math.sin(0.5 + lean) + np.array([0, 0, -L * math.cos(0.5 + lean) * 0.8 + 4])
            mid = (base + tip) / 2 + np.array([0, 0, -3])
            m.tube([base, mid, tip], [1.0 + ri * 0.15, 1.5 + ri * 0.2, 0.5], col, 0.4, steps=4)
    return solid(m, pal, 15000)


def dragonfly():
    """A dragonfly: four long veined glass wings, a jewelled segmented body and huge green eyes."""
    def draw(p, pal):
        BODY, BODY2, EYE, VEIN, PANE = pal("#30B8D0"), pal("#2878C8"), pal("#58D868"), pal("#C8F0FF"), pal("#78C8F0")
        for k in range(10):  # abdomen segments
            x = -6 - k * 5.2
            p.ball((x, 0, 0), 2.2 - k * 0.1, BODY if k % 2 == 0 else BODY2)
            p.ball((x - 2.6, 0, 0), 1.7 - k * 0.08, BODY2)
        p.ball((2, 0, 0), 4.2, BODY)  # thorax
        for sd in (-1, 1):
            p.ball((9, 3.2 * sd, -0.5), 3.4, EYE)
        for (x0, span, chord, sweep) in ((4, 44, 6.5, 6), (-2, 40, 7.5, -4)):
            for sd in (-1, 1):
                for u in np.arange(0, span, p.step):
                    w = chord * math.sin(math.pi * min(1, (u + 3) / (span + 3))) ** 0.6
                    xc = x0 + sweep * (u / span) ** 2
                    for v in np.arange(-w, w, p.step):
                        on_vein = (abs(v) > w - p.step * 1.2) or (abs(v - w * 0.3) < p.step * 0.6) or \
                                  (int(u / 3.2) != int((u + p.step) / 3.2))
                        # seen from above: wings spread up and down the picture, in front of the body
                        q = (xc + v, sd * (u + 3), -1.0 - 0.06 * u)
                        if on_vein:
                            p.put(q, VEIN, (0, 0, -1), two_sided=True)
                        elif (int(u / p.step) + int(v / p.step)) % 3 == 0:
                            p.put(q, PANE, (0, 0, -1), two_sided=True)
    return points_at(draw, 11000, 0.6)


def snowflake():
    """A six-armed dendrite snowflake with side branches and hexagonal plates, ice-blue to white."""
    def draw(p, pal):
        ICE, WHITE, BLUE = pal("#A8E0FF"), pal("#F4F8FF"), pal("#68A8F0")
        p.ball((0, 0, 0), 3.2, WHITE)
        for k in range(6):
            a = math.radians(90 + 60 * k)
            d = np.array([math.cos(a), math.sin(a), 0.0])
            nrm = np.array([-d[1], d[0], 0.0])
            p.line((0, 0, 0), d * 52, WHITE, width=1.0)
            for j, (r, L) in enumerate(((14, 10), (24, 14), (34, 12), (43, 8))):
                for sd in (-1, 1):
                    side = d * math.cos(math.radians(60)) + nrm * sd * math.sin(math.radians(60))
                    p.line(d * r, d * r + side * L, ICE, width=0.6)
                    for q in (0.5, 0.85):
                        p.line(d * r + side * L * q, d * r + side * L * q + d * L * 0.3, BLUE)
            for (r, hs) in ((7, 5), (52, 3.5)):  # hexagonal plates
                c = d * r
                hexp = [c + hs * np.array([math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i)), 0]) for i in range(7)]
                for i in range(6):
                    p.line(hexp[i], hexp[i + 1], ICE, width=0.4)
    return points_at(draw, 9000, 0.6)


def sensu():
    """An open folding fan: lacquered ribs, pleated paper in a red-to-gold gradient with a white wave band."""
    def draw(p, pal):
        RIB, RED, ORANGE, GOLD, WHITE = pal("#7A4A28"), pal("#E03840"), pal("#F07838"), pal("#F8C048"), pal("#F4F1EA")
        R0, R1 = 14, 55
        n = 16
        for k in range(n + 1):
            a = math.radians(15 + 150 * k / n)
            p.line((0, 0, 0), (R1 * math.cos(a), R1 * math.sin(a), 0), RIB, width=0.5)
        for r in np.arange(R0, R1, p.step):
            m_ = int(math.radians(150) * r / (p.step * 0.8))
            for j in range(m_):
                a = math.radians(15) + math.radians(150) * j / m_
                f = (a - math.radians(15)) / math.radians(150) * n
                pleat = (f % 1) < 0.5
                nrm = np.array([0.0, 0.4 if pleat else -0.4, -1.0])
                band = abs(r - (34 + 4 * math.sin(a * 9))) < 2.5
                col = WHITE if band else (GOLD if r > 48 else (ORANGE if r > 30 else RED))
                p.put((r * math.cos(a), r * math.sin(a), 1.5 if pleat else -1.5), col, nrm)
        p.ball((0, 0, 0), 2, GOLD)
    return points_at(draw, 11000, 0.6)


def heart():
    """A full 3D heart pierced by a golden arrow."""
    pal = Pal()
    RED, PINK, GOLD, WHITE = pal("#E83858"), pal("#F890B0"), pal("#F8C848"), pal("#F4F1EA")
    m = Model("heart")
    S = 22.0

    def f(X, Y, Z):
        x, y, z = X / S, Z / S * 1.3, Y / S
        return ((x * x + 2.25 * y * y + z * z - 1) ** 3 - x * x * z ** 3 - 0.1125 * y * y * z ** 3) * S
    implicit(m, f, (-1.3 * S, -1.2 * S, -1.0 * S), (1.3 * S, 1.4 * S, 1.0 * S), RED)
    m.paint(lambda X, Y, Z: (X < -4) & (Y > 6) & (Z < -6), PINK)  # highlight
    a, b = np.array([-48, -22, 4.0]), np.array([46, 22, -4.0])
    m.cone(a, b, 1.2, 1.2, GOLD, 0.2)
    d = (b - a) / np.linalg.norm(b - a)
    m.cone(b, b + d * 9, 3.2, 0.2, GOLD, 0.2)
    for k in range(3):
        q = a + d * (2 + 3 * k)
        for sd in (-1, 1):
            m.cone(q, q + np.array([-4, 4.5 * sd, 0]), 0.9, 0.3, WHITE, 0.2)
    return solid(m, pal, 14000)


SHAPES = {f.__name__: f for f in (torii, tokyo_tower, crane, sun, rainbow, umbrella, storm, koi, butterfly, sakura,
                                  jellyfish, planet, helix, galaxy, wireframe, phoenix, whale, wave, maneki_neko,
                                  lanterns, ferris_wheel, knot, kiku, dragonfly, snowflake, sensu, heart)}


def main():
    names = sys.argv[1:] or list(SHAPES)
    tiles = []
    for name in names:
        hexes, I, J, K, col, tone = SHAPES[name]()
        data = sculpt.save(os.path.join(OUT, name + ".json"), hexes, I, J, K, col, tone)
        print(f"{name}: {len(data['points'])} stars, grid {data['w']}x{data['h']}x{data['d']}")
        tiles.append((name, [zodiac3d.view(data, yw, pt, 300) for yw, pt in ((0, 0), (35, 18), (75, 10))]))
    from PIL import Image, ImageDraw
    first = 0 if not sys.argv[1:] else int(os.environ.get("SHEET0", "0"))
    for sheet in range(0, len(tiles), 8):
        part = tiles[sheet:sheet + 8]
        im = Image.new("RGB", (900, 300 * len(part)), (0, 0, 0))
        dr = ImageDraw.Draw(im)
        for r, (name, views) in enumerate(part):
            for c, v in enumerate(views):
                im.paste(v, (c * 300, r * 300))
            dr.text((6, r * 300 + 4), name, fill=(255, 255, 0))
        im.save(os.path.join(OUT, f"preview_shapes_{first + sheet // 8}.png"))


if __name__ == "__main__":
    main()
