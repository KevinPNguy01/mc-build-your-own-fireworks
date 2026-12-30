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


INK = "#100C10"  # a mark that is black in the film: a gap shows the far side's stars glowing through it


def sheet(m, at, along, across, inside, color, thick=0.7, bend=None, blend=1.0, reach=60):
    """A thin fin or fluke: a flat piece through `at`, spanned by two directions. inside(a, b): how far a point (along,
    across) lies outside its outline (below 0: in it); bend(a, b): how far the piece curves out of its plane there.
    color: one, or fn(a, b) -> colours."""
    at, u, v = np.array(at, float), np.array(along, float), np.array(across, float)
    u /= np.linalg.norm(u)
    v -= u * (v @ u)
    v /= np.linalg.norm(v)
    w = np.cross(u, v)

    def local(X, Y, Z):
        x, y, z = X - at[0], Y - at[1], Z - at[2]
        return x * u[0] + y * u[1] + z * u[2], x * v[0] + y * v[1] + z * v[2], x * w[0] + y * w[1] + z * w[2]

    def sdf(X, Y, Z):
        a, b, c = local(X, Y, Z)
        d = np.abs(c - (bend(a, b) if bend else 0)) - thick
        near = d < 9
        d[near] = np.maximum(d[near], inside(a[near], b[near]))
        return d

    def colours(X, Y, Z):  # (only near the piece: the rest of its box is thrown away)
        a, b, c = local(X, Y, Z)
        near, out = np.abs(c - (bend(a, b) if bend else 0)) < thick + 9, np.zeros(X.shape, np.int16)
        out[near] = color(a[near], b[near])
        return out

    paint = colours if callable(color) else color
    m.parts.append(sculpt.Part(at - reach, at + reach, sdf, paint, blend))


def fan(length, half, notch=0.0, ripple=0.0, waves=6, root=0.0):
    """Outline of a fan-shaped fin round the `along` direction: half its opening angle (radians), a notch in the middle of its
    edge (part of the length) and a rippled edge."""
    def inside(a, b):
        r, th = np.hypot(a, b), np.arctan2(b, a)
        edge = length * (1 - notch * np.exp(-(th / (0.35 * half)) ** 2) + ripple * np.cos(th / half * math.pi * waves))
        return np.maximum(r - edge, (np.abs(th) - half) * np.maximum(r, 1)) - root
    return inside


def face_eye(m, x, y, r, z, iris, ink, white, pupil=0.55, rim=None, glint=(-0.32, 0.36), rim_wide=0.22):
    """An eye on a face that looks at the viewer (toward -z): iris, black pupil and a glint, painted on what is there."""
    ring = lambda k: (lambda X, Y, Z: ((X - x) ** 2 + (Y - y) ** 2 < (k * r) ** 2) & (Z < z))
    if rim is not None:
        m.paint(ring(1 + rim_wide), rim)
    m.paint(ring(1.0), iris)
    m.paint(ring(pupil), ink)
    gx, gy = x + glint[0] * r * pupil * 1.3, y + glint[1] * r * pupil * 1.3
    m.paint(lambda X, Y, Z: ((X - gx) ** 2 + (Y - gy) ** 2 < (0.24 * r) ** 2) & (Z < z), white)


def side_eye(m, x, y, r, z, iris, ink, white, pupil=0.62, rim=None):
    """The same on both sides of a head that looks along +x; z: where the head's side starts."""
    for sd in (-1, 1):
        ring = lambda k, cx=x, cy=y, sd=sd: (lambda X, Y, Z: ((X - cx) ** 2 + (Y - cy) ** 2 < (k * r) ** 2) & (Z * sd > z))
        if rim is not None:
            m.paint(ring(1.28), rim)
        m.paint(ring(1.0), iris)
        m.paint(ring(pupil, x + 0.12 * r), ink)
        m.paint(ring(0.24, x + 0.32 * r, y + 0.30 * r), white)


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
    """Tokyo Tower: four splayed lattice legs joined by tall arches at the base, which merge into one tapering
    lattice body; two lit observation decks and the antenna. Orange and white bands."""
    def draw(p, pal):
        ORANGE, WHITE, WARM = pal("#F05A28"), pal("#F4F1EA"), pal("#F8E0A0")

        def w(y):  # half-width of the outer corners
            return 21 * (1 - y / 128) ** 1.9 + 2.6

        ARCH = 30.0  # height of the arch between two legs

        def opening(y):  # half-width of the arch opening, as a share of the face (0 above the arches)
            if y >= ARCH:
                return 0.0
            return 0.78 * math.sqrt(1 - (y / ARCH) ** 2)

        def col(y):
            return ORANGE if int(y // 12) % 2 == 0 else WHITE

        step = 4.0
        levels = list(np.arange(0, 122, step))
        corners = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
        for (a, b) in corners:  # the outer corner of each leg
            for y0, y1 in zip(levels[:-1], levels[1:]):
                p.line((a * w(y0), y0, b * w(y0)), (a * w(y1), y1, b * w(y1)), col(y0), width=0.35)
        for i in range(4):
            (a0, b0), (a1, b1) = corners[i], corners[(i + 1) % 4]

            def F(s, y):  # a point on this face: s = -1 at one corner, +1 at the next
                P0 = np.array((a0 * w(y), y, b0 * w(y)))
                P1 = np.array((a1 * w(y), y, b1 * w(y)))
                return P0 + (P1 - P0) * (s + 1) / 2

            for y0, y1 in zip(levels[:-1], levels[1:]):
                c = col(y0)
                o0, o1 = opening(y0), opening(y1)
                if o0 <= 0:  # the body: full cross-bracing
                    p.line(F(-1, y0), F(1, y0), c)
                    p.line(F(-1, y0), F(1, y1), c)
                    p.line(F(1, y0), F(-1, y1), c)
                    continue
                for sd in (-1, 1):  # the two legs on this face, braced between the corner and the arch
                    e0, e1 = sd * o0, sd * o1
                    p.line(F(sd, y0), F(e0, y0), c)
                    p.line(F(sd, y0), F(e1, y1), c)
                    p.line(F(e0, y0), F(sd, y1), c)
                    p.line(F(e0, y0), F(e1, y1), c, width=0.35)  # the arch's edge
            for y in np.arange(ARCH - 1.5, ARCH + 1.5, 0.75):  # the crown of the arch
                o = opening(min(y, ARCH - 0.01))
                p.line(F(-max(o, 0.08), y), F(max(o, 0.08), y), c)
        for (a, b) in corners:  # each leg is a square column: its inner corner and inner faces
            for y0, y1 in zip(levels[:-1], levels[1:]):
                k0, k1 = opening(y0), opening(y1)
                if k1 < 0.35:
                    break
                inner0 = (a * w(y0) * k0, y0, b * w(y0) * k0)
                p.line(inner0, (a * w(y1) * k1, y1, b * w(y1) * k1), col(y0))
                p.line(inner0, (a * w(y0) * k0, y0, b * w(y0)), col(y0))
                p.line(inner0, (a * w(y0), y0, b * w(y0) * k0), col(y0))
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
        bands = [pal(h) for h in ("#D89830", "#B85810", "#E0A850", "#983C08", "#E8C888")]
        RING, RING2 = pal("#E0B060"), pal("#A06C28")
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
    """A humpback in a high arc: broad head with a long mouth line, grooved white throat, wing-like flippers, the tail
    curled up so that its flukes show, and a double spout."""
    pal = Pal()
    BLUE, BACK, BELLY, GROOVE, SPRAY, INK_ = pal("#2F62D8"), pal("#1E3FA0"), pal("#C2D2EE"), pal("#4C74C8"), pal("#8FDcFF"), pal(INK)
    m = Model("whale")
    m.tube([(43, -1, 0), (33, 1, 0), (16, 3, 0), (-4, 3, 0), (-24, 3, 0), (-39, 9, 0), (-48, 19, 0)],
           [7.5, 13, 15.5, 14, 9, 4.6, 2.6], BLUE, 3)
    m.ell((40, -4, 0), (10, 7.5, 10), BLUE, 4)  # the jaw, fuller than the snout
    m.cone((-14, 14, 0), (-22, 19.5, 0), 3.0, 0.7, BACK, 2)  # dorsal fin
    d, e = np.array([-0.62, 0.78, 0]), np.array([0.78, 0.62, 0])  # the tail's end points up and back; its flukes, turned to be seen
    for sd in (-1, 1):
        out = e * 0.86 * sd + np.array([0, 0, -0.5 * sd])

        def fluke(a, b):  # a: out along the lobe, b: back from its leading edge
            lead, back = 0.030 * a * a, 0.6 + 14.0 * np.clip(1 - a / 25, 0, 1) ** 0.7 + 0.030 * a * a
            return np.maximum(np.maximum(lead - b, b - back) * 0.8, np.maximum(-1.5 - a, a - 25))
        sheet(m, np.array([-47.5, 18, 0]), out, d, fluke, lambda a, b: np.where(b < 1.6 + 0.030 * a * a, BACK, BLUE), 1.25, blend=1.5, reach=34)
    for sd in (-1, 1):  # long flippers, swept back and down, white below and along the edge
        def wing(a, b):
            wide = 5.2 * np.sqrt(np.clip(1 - (a / 33) ** 2, 0, 1)) + 0.4
            return np.maximum(np.abs(b - 0.010 * a * a) - wide, np.maximum(-3 - a, a - 33))
        sheet(m, (19, -6, 12 * sd), (-0.50, -0.62, 0.50 * sd), (-0.8, 0.5, 0), wing,
              lambda a, b: np.where((b - 0.010 * a * a < -2.6) | (a > 27), BELLY, BLUE), 1.3, blend=1.5, reach=40)
    mouth = lambda X: -2.6 - 0.010 * (X - 47) ** 2 + 0.055 * np.maximum(0, 30 - X) ** 1.6  # drops from the snout, up again at the corner
    m.paint(lambda X, Y, Z: (Y > 11.5 + 0.02 * X) & (X > -30) & ((X < 14) | (Y < 14.8)), BACK)
    m.paint(lambda X, Y, Z: (Y < mouth(np.maximum(X, 21)) - 0.09 * np.maximum(0, 21 - X)) & (X > -12) & (np.abs(Z) < 15.5), BELLY)
    m.paint(lambda X, Y, Z: (Y < mouth(np.maximum(X, 21)) - 1.6 - 0.09 * np.maximum(0, 21 - X)) & (X > -10) & (np.abs(Z) < 15)
            & (np.sin(np.arctan2(Z, -(Y - 3)) * 17) > 0.45), GROOVE)  # throat grooves, along the body
    m.paint(lambda X, Y, Z: (np.abs(Y - mouth(X)) < 1.0) & (X > 21) & (np.abs(Z) < 16), INK_)
    side_eye(m, 24.5, 3.2, 4.0, 6, BELLY, INK_, BELLY, pupil=0.76)
    m.paint(lambda X, Y, Z: (Z > 2) & (X > 15) & (X < 34) & (Y > -4) & (Y < 11), GAP)  # nothing to glow through its pupil
    for k, (x, y) in enumerate(((47, 4.2), (43.5, 6.6), (39.5, 8.6), (35, 10.2), (44, 2.6))):  # knobs on the snout
        for sd in (-1, 1):
            m.sphere((x, y, 3.4 * sd), 1.0, BLUE, 0.4)
    for sd in (-1, 1):  # the spout: two plumes that curl over
        for k in range(7):
            f = k / 6
            for a in np.linspace(0, 1, 9):
                x = 27 + sd * (1.0 + (5 + 9 * f) * a ** 1.3)
                y = 16.5 + (19 - 5 * f) * a * (1.75 - a) - 6 * f * a ** 3
                m.sphere((x, y, (f - 0.5) * 9 * a), 0.95, SPRAY if k % 3 else BELLY, 0)
    return solid(m, pal, 19000)


def sailboat():
    """A sailing yacht running before the wind: white hull with a red stripe, a cambered mainsail, a ballooning
    rainbow-striped spinnaker ahead of the mast, a red pennant at the masthead and spray at the bow."""
    def draw(p, pal):
        WHITE, RED, NAVY, TEAK, GREY, PANEL, SPRAY = (pal("#F6F4EE"), pal("#E8403A"), pal("#2C3E8C"), pal("#C8905A"),
                                                     pal("#B8BCC8"), pal("#C8D4EC"), pal("#9FE0FF"))
        BANDS = [pal(h) for h in ("#E8403A", "#F89838", "#F8D848", "#58C868", "#3C8CF0", "#8A5CE0")]
        st = p.step

        def beam(x):  # half-beam of the hull, pointed at the bow (+x)
            f = max(0.0, 1 - ((x - 2) / 32) ** 2)
            return 10 * math.sqrt(f) * min(1.0, (34 - x) / 12 + 0.25)

        for x in np.arange(-30, 34, st):  # hull: both sides, stripe, dark bottom
            b, d = beam(x), 7 * math.sqrt(max(0.0, 1 - ((x - 2) / 33) ** 2)) + 0.5
            for y in np.arange(-d, 0.01, st * 0.8):
                f = -y / d
                z = b * math.sqrt(max(0.0, 1 - f * f))
                c = RED if -2.8 < y < -1.6 else (NAVY if y < -4.6 else WHITE)
                for sd in (-1, 1):
                    p.put((x, y, sd * z), c, (0, -f, sd))
            for z in np.arange(-b, b + 1e-6, st):  # deck
                p.put((x, 0.2, z), TEAK, (0, 1, 0))
        for y in np.arange(-6, 0.01, st):  # transom
            for z in np.arange(-beam(-30), beam(-30) + 1e-6, st):
                p.put((-30, y, z), WHITE, (-1, 0, 0))
        for x in np.arange(-14, 2, st):  # cabin top
            for z in np.arange(-5, 5.01, st):
                p.put((x, 3.4, z), WHITE, (0, 1, 0))
        p.line((4, 0, 0), (4, 66, 0), GREY, width=0.7)  # mast
        p.line((4, 9, 0), (-26, 9, 0), GREY, width=0.5)  # boom
        for y in np.arange(9.5, 64, st):  # mainsail, cambered to leeward
            xl = -25 + 29 * (y - 9) / 55
            for x in np.arange(xl, 4, st):
                u = (4 - x) / max(4 - xl, 1e-6)
                z = -4.5 * math.sin(math.pi * u) * (1 - (y - 9) / 70)
                seam = (y % 9) < st * 0.9
                p.put((x, y, z), PANEL if seam else WHITE, (0, 0, 1), two_sided=True)
        # spinnaker: a three-cornered sail from the masthead (head) to the bowsprit (tack) and a clew trimmed aft to
        # leeward, billowing forward of the bow and out to the side; rainbow panels with white seams and edge tape
        H, T, K = np.array([5.0, 63.0, 0.0]), np.array([40.0, 2.0, 0.0]), np.array([14.0, 9.0, -14.0])
        ns, nt = int(70 / (st * 0.7)), int(45 / (st * 0.7))
        for i in range(ns + 1):
            sv = i / ns  # 0 at the head, 1 at the foot
            luff, leech = H + (T - H) * sv, H + (K - H) * sv
            for j in range(nt + 1):
                tv = j / nt  # 0 at the luff, 1 at the leech
                bell = math.sin(math.pi * min(1.0, sv * 1.08)) ** 0.8
                q = luff + (leech - luff) * tv
                q = q + np.array([13.0 * bell * math.sin(math.pi * (0.2 + 0.8 * tv)) * (1 - 0.6 * tv),
                                  -3.0 * bell * tv, -9.0 * bell * math.sin(math.pi * tv)])
                band = min(5, int(sv * 6))
                seam = abs(sv * 6 - round(sv * 6)) < 0.07 and 0 < round(sv * 6) < 6
                edge = tv < 0.025 or tv > 0.975 or sv > 0.985
                p.put(q, WHITE if (seam or edge) else BANDS[band], (1, 0, -0.4), two_sided=True)
        p.line((4, 0, 0), (40, 2, 0), GREY, width=0.5)  # bowsprit
        for a, b in (((5, 63, 0), (4, 64, 0)), ((14, 9, -14), (-20, 1, -6)), ((-26, 9, 0), (-24, 1, 0))):
            p.line(a, b, GREY, width=0.25)  # halyard and sheets
        for k in range(8):  # masthead pennant
            t = k / 7
            p.line((4, 66 - 2.5 * t, 0), (-9 + 4 * t, 65 - 1.3 * t, math.sin(t * 3) * 0.8), RED, width=0.4)
        rnd = random.Random(3)
        for _ in range(70):  # bow spray and wake
            if rnd.random() < 0.55:
                q = (32 + rnd.uniform(0, 9), -4 + rnd.uniform(0, 6) * rnd.random(), rnd.uniform(-9, 9))
            else:
                x = rnd.uniform(-48, -30)
                q = (x, -5 + rnd.uniform(-0.5, 1.0), rnd.choice((-1, 1)) * (4 + (-30 - x) * 0.35 + rnd.uniform(-1, 1)))
            p.ball(q, rnd.uniform(0.5, 1.0), SPRAY if rnd.random() < 0.7 else WHITE)
    return points_at(draw, 15000, 0.6)


def dolphins():
    """Two dolphins leaping in crossing arcs over the sea, grey-blue with pale bellies, with splashes where they left
    and will meet the water."""
    pal = Pal()
    BODY, BELLY, DEEP, SPRAY, FOAM = pal("#5A8CD8"), pal("#E8F2FF"), pal("#3A60B0"), pal("#9FE0FF"), pal("#F4F8FF")
    m = Model("dolphins")

    def dolphin(cx, cy, cz, R, mirror):
        angles = np.radians(np.linspace(22, 158, 9))
        pts = [(cx + mirror * R * math.cos(a), cy + R * math.sin(a), cz) for a in angles]
        m.tube(pts, [0.9, 1.7, 4.0, 5.8, 6.3, 5.6, 4.2, 2.6, 1.2], BODY, 1.5)
        for i, (a, q) in enumerate(zip(angles, pts)):
            u = np.array([mirror * math.cos(a), math.sin(a), 0.0])  # outward from the arc's centre
            tang = np.array([mirror * math.sin(a), -math.cos(a), 0.0])  # toward the head
            q = np.array(q)
            if i == 4:
                m.cone(q + u * 4, q + u * 11 - tang * 5, 3.0, 0.5, DEEP, 1.0)  # dorsal fin, swept back
            if i == 3:
                for sd in (-1, 1):
                    m.cone(q - u * 3, q - u * 7 - tang * 3 + np.array([0, 0, 6 * sd]), 1.8, 0.5, BODY, 0.8)
            if i == 2:
                m.paint(sculpt_mask(q + u * 1.5 + np.array([0, 0, 3.4]), 0.8), GAP)  # eyes
                m.paint(sculpt_mask(q + u * 1.5 - np.array([0, 0, 3.4]), 0.8), GAP)
        tail = np.array(pts[-1])
        for sd in (-1, 1):
            m.ell(tail + np.array([0, -1.5, 4.5 * sd]), (3.2, 1.1, 4.8), DEEP, 1.0)  # flukes
        m.paint(lambda X, Y, Z: (np.hypot(X - cx, Y - cy) < R - 3.6) & (np.abs(Z - cz) < 6), BELLY)
        for x0 in (cx + mirror * R * math.cos(math.radians(16)), cx + mirror * R * math.cos(math.radians(164))):
            for k in range(12):  # splash rings where it leaves and meets the water
                a = 2 * math.pi * k / 12
                m.sphere((x0 + 5 * math.cos(a), cy + 3 + 2.5 * abs(math.sin(a * 2)), cz + 5 * math.sin(a)), 1.1,
                         SPRAY if k % 2 else FOAM, 0.2)

    dolphin(-12, 0, 0, 30, 1)
    dolphin(24, -11, 9, 23, 1)
    for x in np.arange(-50, 54, 3.2):  # a line of sea beneath them
        m.sphere((x, -9 + 1.2 * math.sin(x * 0.35), 6 + 2 * math.cos(x * 0.2)), 0.9, SPRAY, 0.2)
    return solid(m, pal, 15000)


def in_poly(X, Y, poly):
    """Even-odd test: which grid points (X, Y) lie inside the polygon."""
    inside = np.zeros(X.shape, bool)
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if y1 == y2:
            continue
        cross = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
        inside ^= cross
    return inside


def dist_to_path(X, Y, path):
    """Distance from each grid point to a polyline."""
    d = np.full(X.shape, 1e9)
    for (x1, y1), (x2, y2) in zip(path[:-1], path[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(X - x1 - t * dx, Y - y1 - t * dy))
    return d


def slab(p, poly, colour, W=3.0, lo=(-100, -100), hi=(100, 100)):
    """A flat shape in the x-y plane, W thick: both faces and the rim. colour(X, Y) -> palette index (or GAP)
    for every grid point."""
    xs = np.arange(lo[0], hi[0], p.step)
    ys = np.arange(lo[1], hi[1], p.step)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    inside = in_poly(X, Y, poly)
    C = colour(X, Y)
    rim = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    for (i, j) in zip(*np.nonzero(inside)):
        x, y, c = X[i, j], Y[i, j], int(C[i, j])
        if c == GAP:
            continue
        for z in (-W, W):
            p.put((x, y, z), c, (0, 0, -1 if z < 0 else 1), two_sided=True)
        if rim[i, j]:
            for z in np.arange(-W + p.step, W, p.step):
                p.put((x, y, z), c)
    return X, Y, inside


def wave():
    """A great wave in the woodblock style, seen side on: a deep-blue wall rising from the left, its crest curling
    over into a hollow barrel, white foam claws along the lip, spray above, and the sea line below."""
    def draw(p, pal):
        DEEP, MID, LIGHT, FOAM = pal("#2244A8"), pal("#3A78D8"), pal("#80BCF4"), pal("#F4F8FF")
        poly = [(-80, 0), (34, 0), (39, 6), (41, 13), (39, 19), (33, 22), (26, 26), (21, 32), (20, 39), (23, 46),
                (30, 50), (38, 50), (43, 45), (44, 39), (40, 35), (47, 35), (54, 42), (55, 52), (49, 61), (38, 67),
                (24, 69), (10, 64), (-4, 53), (-18, 40), (-32, 28), (-46, 17), (-60, 8), (-80, 3)]
        crest = [(40, 35), (47, 35), (54, 42), (55, 52), (49, 61), (38, 67), (24, 69), (10, 64), (-4, 53)]
        back = [(24, 69), (10, 64), (-4, 53), (-18, 40), (-32, 28), (-46, 17), (-60, 8), (-80, 3)]

        def colour(X, Y):
            dc = dist_to_path(X, Y, crest)
            db = dist_to_path(X, Y, back)
            c = np.where(Y < 14, DEEP, MID)
            c = np.where((db % 8 < 1.3) & (db > 3), LIGHT, c)  # streaks following the back of the wave
            return np.where(dc < 2.6, FOAM, c)

        slab(p, poly, colour, W=2.5, lo=(-82, -2), hi=(58, 72))
        rnd = random.Random(9)
        lip = np.array(crest[:7], float)
        for k in range(34):  # foam claws curling out and down from the lip
            i = rnd.uniform(0, len(lip) - 1.001)
            j = int(i)
            base = lip[j] + (lip[j + 1] - lip[j]) * (i - j)
            out = base - np.array([32.0, 41.0])
            out /= np.linalg.norm(out)
            L = rnd.uniform(4, 8)
            z = rnd.uniform(-2.5, 2.5)
            bend = np.array([out[1], -out[0]])
            q0 = base
            for s in range(1, 4):
                q1 = base + out * L * s / 3 + bend * (L * 0.25) * (s / 3) ** 2
                p.line((q0[0], q0[1], z), (q1[0], q1[1], z), FOAM, width=0.5 if s < 3 else 0.3)
                q0 = q1
        for _ in range(160):  # spray thrown off the crest
            i = rnd.uniform(0, len(lip) - 1.001)
            j = int(i)
            base = lip[j] + (lip[j + 1] - lip[j]) * (i - j)
            out = base - np.array([32.0, 41.0])
            out /= np.linalg.norm(out)
            q = base + out * abs(rnd.gauss(4, 5))
            p.put((q[0], q[1], rnd.uniform(-3, 3)), FOAM)
        for x in np.arange(-80, 70, p.step):  # the sea below, with a small foaming swell in front
            y = 1.2 * math.sin(x * 0.18)
            p.put((x, y - 1.5, -3.5), MID, (0, 0.5, -1))
            if math.sin(x * 0.18) > 0.85:
                p.put((x, y, -3.5), FOAM)
    return points_at(draw, 12000, 0.6)


def maneki_neko():
    """A beckoning lucky cat, facing the viewer: one paw up and folded over, round black eyes, a w-shaped mouth, a red collar
    with a bell, a gold coin and calico patches."""
    pal = Pal()
    WHITE, RED, GOLD, PINK, CAL, INK_, GREY = (pal("#D4CCBE"), pal("#CC1C16"), pal("#F4B828"), pal("#F07890"),
                                                 pal("#EC7A1C"), pal(INK), pal("#6A5450"))
    m = Model("maneki_neko")
    m.ell((0, 15, 0), (16, 17, 13), WHITE, 3)  # body
    m.ell((0, 43, 0), (18, 14.5, 14), WHITE, 2)  # head
    m.ell((0, 38, -9.5), (8, 5, 5.5), WHITE, 2.5)  # muzzle
    for sd in (-1, 1):
        for k in np.linspace(0, 1, 7):  # ears: broad triangles
            m.cone(((5.5 + 9.5 * k) * sd, 52 - 4.0 * k, -1), (12.8 * sd, 66, -1), 2.6, 1.0, WHITE, 0.8)
        m.ell((9.5 * sd, 1.5, -8), (6.5, 4, 7), WHITE, 1.2)  # feet
    m.tube([(-12, 22, -3), (-23, 25, -5), (-26.5, 36, -6), (-26, 47, -6)], [5.0, 5.0, 4.6, 4.8], WHITE, 1.2)  # the raised arm
    m.ell((-26, 51.5, -8.5), (6.2, 5.6, 6.6), WHITE, 1.5)  # its paw, folded toward you
    m.tube([(12, 23, -6), (17, 16, -11), (11, 11, -16)], [4.8, 4.6, 4.6], WHITE, 1.2)  # the arm that holds the coin
    m.ell((1.5, 11, -15.5), (7.2, 10.5, 1.8), GOLD, 0)  # koban
    m.tube([(13, 5, 9), (23, 7, 9), (27, 16, 7), (24, 24, 6)], [3.6, 3.2, 3.0, 2.6], WHITE, 1)  # tail
    m.paint(lambda X, Y, Z: (X > 21) & (Y > 18) & (Y < 40), CAL)  # its tip
    ring = [(14.6 * math.cos(a), 29.5, 11.8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
    m.tube(ring, [2.3, 2.3], RED, 0, steps=2)
    m.sphere((0, 27, -13.6), 3.9, GOLD, 0)
    m.paint(lambda X, Y, Z: (Z < -14) & (np.abs(X) < 3.4) & (np.abs(Y - 27.4) < 0.5), INK_)  # the bell's slit
    m.paint(lambda X, Y, Z: (Z < -14) & (np.abs(X) < 0.6) & (Y < 27) & (Y > 23), INK_)
    coin = lambda X, Y, Z: (Z < -15) & (((X - 1.5) / 7.4) ** 2 + ((Y - 11) / 10.7) ** 2 < 1)
    m.paint(lambda X, Y, Z: coin(X, Y, Z) & (((X - 1.5) / 7.2) ** 2 + ((Y - 11) / 10.5) ** 2 > 0.70), CAL)  # its rim
    m.paint(lambda X, Y, Z: coin(X, Y, Z) & (np.abs(X - 1.5) < 2.8) & (np.abs((Y - 11 + 6.6) % 4.4 - 2.2) < 0.7) & (np.abs(Y - 11) < 6.6), INK_)
    head = lambda Y: Y > 32.5
    m.paint(lambda X, Y, Z: head(Y) & (X > 5.5) & (Y > 47.5 - 0.35 * (X - 5.5)) & (Y < 70), CAL)  # calico: over one ear
    m.paint(lambda X, Y, Z: head(Y) & (X < -7.5) & (X > -19.5) & (Y > 51 + 0.35 * (X + 7.5)) & (Y < 70), GREY)  # ... and the other
    for sd in (-1, 1):
        m.paint(lambda X, Y, Z, sd=sd: (Z < -1.5) & (Y > 53.0) & (np.abs(X - 11.7 * sd) < 0.36 * (63 - Y)), PINK)  # inside of the ears
        face_eye(m, 7.4 * sd, 44.2, 3.5, -5, INK_, INK_, WHITE, pupil=0.9, glint=(-0.35, 0.42))
        m.paint(lambda X, Y, Z, sd=sd: (Z < -5) & (((X - 12.4 * sd) / 2.6) ** 2 + ((Y - 38.4) / 1.6) ** 2 < 1), PINK)  # cheeks
        m.paint(lambda X, Y, Z, sd=sd: (Z < -9) & (np.abs(np.hypot(X - 2.3 * sd, Y - 37.4) - 2.3) < 0.55) & (Y < 37.4), INK_)  # mouth
        for dy in (0, 2.4):  # whiskers on the cheeks
            m.paint(lambda X, Y, Z, sd=sd, dy=dy: (Z < 2) & (X * sd > 13.6) & (X * sd < 19) & (np.abs(Y - 41.4 + dy * 1.3 + 0.12 * (dy - 1.2) * (X * sd - 13)) < 0.45), INK_)
        for dx in (-2.2, 2.2):  # toes
            m.paint(lambda X, Y, Z, sd=sd, dx=dx: (Z < -12) & (np.abs(X - 9.5 * sd - dx) < 0.5) & (Y < 4) & (Y > -2), INK_)
    m.paint(lambda X, Y, Z: (Z < -13) & (np.abs(X) < 1.9 - 0.75 * (41 - Y)) & (Y < 41.2) & (Y > 38.8), PINK)  # nose
    m.paint(lambda X, Y, Z: (Z > 3) & (np.abs(X) < 15) & (Y > 35) & (Y < 53), GAP)  # nothing to glow through its eyes
    m.paint(lambda X, Y, Z: (Z < -12) & (((X + 26) / 2.6) ** 2 + ((Y - 49.6) / 2.1) ** 2 < 1), PINK)  # pads
    for dx in (-3.6, 0, 3.6):
        m.paint(lambda X, Y, Z, dx=dx: (Z < -9) & ((X + 26 - dx) ** 2 + (Y - 53.6 + 0.10 * dx * dx) ** 2 < 1.5), PINK)
    return solid(m, pal, 19000)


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


# ------------------------------------------------------------------------------------------------ round 2 shapes
def mt_fuji():
    """Mount Fuji: a concave cone, snow cap with a ragged edge, blue-violet flanks, a red rising sun behind."""
    def draw(p, pal):
        SNOW, ICE, BLUE, DEEP, SUN = pal("#F6F8FF"), pal("#B8C8F0"), pal("#5C70D0"), pal("#3E4CA8"), pal("#F04838")
        H, R = 42.0, 72.0
        for y in np.arange(0, H, p.step):
            r = (R - 8) * (1 - y / H) ** 1.7 + 8
            n = max(8, int(2 * math.pi * r / (p.step * 0.9)))
            slope = 1.7 * (R - 8) / H * (1 - y / H) ** 0.7
            for k in range(n):
                ph = 2 * math.pi * k / n
                nrm = np.array([math.cos(ph), 1 / max(slope, 0.3), math.sin(ph)])
                snow_line = H * 0.58 + 4.5 * math.sin(ph * 7) + 2.5 * math.sin(ph * 17 + 1)
                c = SNOW if y > snow_line else (ICE if y > snow_line - 2 else (BLUE if y > 10 else DEEP))
                p.put((r * math.cos(ph), y, r * math.sin(ph)), c, nrm)
        for r in np.arange(0, 8, p.step):  # the crater rim
            n = max(6, int(2 * math.pi * max(r, 0.5) / p.step))
            for k in range(n):
                ph = 2 * math.pi * k / n
                p.put((r * math.cos(ph), H - 0.8, r * math.sin(ph)), SNOW, (0, 1, 0))
        for r in np.arange(0, 16, p.step):  # the sun behind, upper right
            n = max(6, int(2 * math.pi * max(r, 0.5) / (p.step * 0.9)))
            for k in range(n):
                ph = 2 * math.pi * k / n
                p.put((-42 + r * math.cos(ph), 52 + r * math.sin(ph), 30), SUN, (0, 0, -1), two_sided=True)
    return points_at(draw, 11000, 0.8)


def pagoda():
    """A five-storey pagoda: red posts and white walls, five flared slate roofs with gold edges, a gold spire."""
    def draw(p, pal):
        RED, WHITE, ROOF, GOLD = pal("#E03C30"), pal("#F4EEE0"), pal("#8CA4D0"), pal("#F8C848")
        y = 0.0
        for k in range(5):
            b = 10.5 - 1.0 * k
            h = 8.0 - 0.5 * k
            for yy in np.arange(y, y + h, p.step):  # the storey: four walls with red corner posts
                for t in np.arange(-b, b + 1e-6, p.step):
                    post = abs(abs(t) - b) < 1.6 or abs(t) < 0.9
                    c = RED if post or (yy - y) > h - 1.6 else WHITE
                    for (x, z, nrm) in ((t, -b, (0, 0, -1)), (t, b, (0, 0, 1)), (-b, t, (-1, 0, 0)), (b, t, (1, 0, 0))):
                        p.put((x, yy, z), c, nrm)
            y += h
            R = 19.5 - 1.4 * k
            for x in np.arange(-R, R + 1e-6, p.step):  # the roof: low pyramid, corners swept up
                for z in np.arange(-R, R + 1e-6, p.step):
                    m = max(abs(x), abs(z)) / R
                    lift = 3.2 * (abs(x) / R * abs(z) / R) ** 4
                    yy = y + 3.6 * (1 - m) + lift
                    edge = m > 0.93
                    nrm = (np.sign(x) * (abs(x) >= abs(z)), 1.0, np.sign(z) * (abs(z) > abs(x)))
                    p.put((x, yy, z), GOLD if edge else ROOF, nrm)
            y += 3.6
        p.line((0, y, 0), (0, y + 24, 0), GOLD, width=0.6)  # sorin
        for k in range(9):
            p.ball((0, y + 3 + k * 1.9, 0), 1.6 - k * 0.07, GOLD)
        p.ball((0, y + 24.5, 0), 1.4, WHITE)
    return points_at(draw, 12000, 0.7)


def skytree():
    """Tokyo Skytree: a lattice tower, triangular at the foot and round at the top, two ring decks, a tall mast;
    pale blue below fading to its purple 'Miyabi' lighting."""
    def draw(p, pal):
        cols = [pal(h) for h in ("#B8E0FF", "#A8C8FF", "#B0A8F8", "#C090F0", "#D080E8")]
        DECK, MAST = pal("#F4F8FF"), pal("#E8E0FF")
        H = 128.0

        def rad(y):
            return 15 * (1 - y / H) ** 0.85 + 2.5

        N = 12
        for y in np.arange(0, H, 4.0):
            c = cols[min(4, int(y / H * 5))]
            r0, r1 = rad(y), rad(y + 4)
            for k in range(N):
                a0 = 2 * math.pi * k / N
                a1 = 2 * math.pi * (k + 1) / N
                tri0 = 1 + 0.18 * math.cos(3 * a0) * (1 - y / H)  # triangular at the foot, round higher up
                tri1 = 1 + 0.18 * math.cos(3 * a1) * (1 - y / H)
                P = lambda a, r, t, yy: np.array((r * t * math.cos(a), yy, r * t * math.sin(a)))
                p.line(P(a0, r0, tri0, y), P(a0, r1, tri0, y + 4), c)
                p.line(P(a0, r0, tri0, y), P(a1, r1, tri1, y + 4), c)
                p.line(P(a1, r0, tri1, y), P(a0, r1, tri0, y + 4), c)
        for (yd, hh, extra) in ((H * 0.54, 6, 5.5), (H * 0.76, 3.5, 3.5)):
            for yy in np.arange(yd, yd + hh, p.step):
                r = rad(yd) + extra
                n = int(2 * math.pi * r / (p.step * 0.9))
                for k in range(n):
                    a = 2 * math.pi * k / n
                    c = DECK if int((yy - yd) / 1.1) % 2 == 0 else cols[1]
                    p.put((r * math.cos(a), yy, r * math.sin(a)), c, (math.cos(a), 0, math.sin(a)))
        p.line((0, H, 0), (0, H + 38, 0), MAST, width=0.9)
        p.line((0, H + 20, 0), (0, H + 38, 0), cols[4], width=0.6)
    return points_at(draw, 11000, 0.7)


def shinkansen():
    """A bullet train of two cars: a long duck-bill nose with headlights, green roof, a pink stripe, white sides, a
    band of windows and the gap between the cars."""
    pal = Pal()
    WHITE, GREEN, PINK, GLASS, LAMP, GREY = (pal("#F6F4EE"), pal("#28C080"), pal("#F870B0"), pal("#78A8E8"),
                                              pal("#FFF4C0"), pal("#B8C0D0"))
    m = Model("shinkansen")
    R = 7.5
    m.tube([(-70, 0, 0), (-40, 0, 0)], [R, R], WHITE, 0)  # the second car
    m.tube([(-36, 0, 0), (4, 0, 0)], [R, R], WHITE, 0)  # the lead car
    for k in range(25):  # the long nose: flat underneath, its top sloping down to a duck bill
        t = k / 24
        ry = R * (1 - t) ** 1.25 + 1.0 * t
        m.ell((4 + 50 * t, -R + ry, 0), (2.6, ry, R * (1 - 0.62 * t ** 1.4)), WHITE, 1.5)
    m.ell((14, 3.2, 0), (8, 2.2, 4.0), GLASS, 1.0)  # cockpit
    m.cone((-40.5, 0, 0), (-35.5, 0, 0), 4.0, 4.0, GREY, 0)  # gangway between the cars
    m.paint(lambda X, Y, Z: (Y > 2.0) & (X < 12), GREEN)  # roof
    m.paint(lambda X, Y, Z: (Y > -4.6 + 6.6 * np.clip(1 - (X - 4) / 36, 0, 1)) & (X >= 12) & (X < 40) & (np.abs(Z) > 2.0), GREEN)
    m.paint(lambda X, Y, Z: (np.abs(Y - 1.0 + 6.5 * np.clip((X - 4) / 44, 0, 1)) < 0.9) & (X < 48), PINK)  # the stripe
    m.paint(lambda X, Y, Z: (np.abs(Y + 0.8) < 0.8) & (X < 4) & ((X + 70) % 4.0 < 2.4) & (np.abs(X + 38) > 3), GLASS)
    for sd in (-1, 1):
        m.sphere((44, -5.4, 2.6 * sd), 1.0, LAMP, 0.2)  # headlights
    m.cone((-56, 7.2, 0), (-52, 10, 0), 0.5, 0.4, GREY, 0.2)  # pantograph
    m.cone((-52, 10, 0), (-48, 10, 0), 0.4, 0.4, GREY, 0.2)
    return solid(m, pal, 12000)


def daruma():
    """A daruma doll: a round red body, a pale face with two like eyes, heavy brows and whiskers, gold trim and the sign for
    good fortune on its belly."""
    pal = Pal()
    RED, SKIN, WHITE, GOLD, INK_ = pal("#C81410"), pal("#E8B48A"), pal("#F2EEE6"), pal("#F4B828"), pal(INK)
    m = Model("daruma")
    m.ell((0, 0, 0), (21.5, 22, 20), RED, 0)
    m.ell((0, -8, 0), (22, 16, 20.5), RED, 4)  # heavier below
    front = lambda Z: Z < -4
    face = lambda X, Y: np.sqrt((X / 14.6) ** 2 + ((Y - 7.2) / 9.6) ** 2)
    m.paint(lambda X, Y, Z: front(Z) & (face(X, Y) < 1.12), GOLD)  # the hood's edge
    m.paint(lambda X, Y, Z: front(Z) & (face(X, Y) < 1.0), SKIN)
    for sd in (-1, 1):
        face_eye(m, 5.7 * sd, 7.4, 3.9, -4, WHITE, INK_, WHITE, pupil=0.64, rim=INK_, rim_wide=0.20, glint=(-0.26, 0.30))
        # brows: thick, from over the nose up and out, down at the ends
        m.paint(lambda X, Y, Z, sd=sd: front(Z) & (X * sd > 1.2) & (X * sd < 11.6) & (np.abs(Y - (14.6 - 0.10 * (X * sd - 6.2) ** 2)) < 1.25 - 0.05 * np.abs(X * sd - 5)), INK_)
        # whiskers: two strokes sweeping out from under the nose
        for low, wide in ((0.0, 0.85), (2.3, 0.65)):
            m.paint(lambda X, Y, Z, sd=sd, low=low, wide=wide: front(Z) & (X * sd > 1.6) & (X * sd < 11.0 - low)
                    & (np.abs(Y - (1.4 - low - 0.045 * (X * sd - 3) ** 2 + 0.0045 * (X * sd) ** 3)) < wide), INK_)
        # gold sweeps down its sides
        for k in (0, 1):
            m.paint(lambda X, Y, Z, sd=sd, k=k: (Z < 6) & (Y < -1) & (np.abs(np.hypot(X - 24 * sd, (Y + 3) * 0.9) - 9.6 + 3.2 * k) < 0.62), GOLD)
    m.paint(lambda X, Y, Z: front(Z) & (X ** 2 + ((Y - 4.4) * 1.2) ** 2 < 2.0), RED)  # nose
    m.paint(lambda X, Y, Z: front(Z) & ((X / 2.4) ** 2 + ((Y + 1.0) / 0.75) ** 2 < 1), RED)  # mouth
    sign = lettering("\u798f", 64)

    def written(X, Y, Z):
        i, j = ((X + 8.2) / 16.4 * 64).astype(int), ((-4.4 - Y) / 15.6 * 64).astype(int)
        ok = front(Z) & (i >= 0) & (i < 64) & (j >= 0) & (j < 64)
        return ok & sign[np.clip(j, 0, 63), np.clip(i, 0, 63)]
    m.paint(written, GOLD)
    m.paint(lambda X, Y, Z: (Z > 4) & (np.abs(X) < 17) & (Y > -4) & (Y < 18), GAP)  # nothing to glow through the black of its face
    return solid(m, pal, 27000)


def lettering(text, size):
    """A sign as a square of true and false, filled edge to edge, from Windows' own bold Japanese font."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("YuGothB.ttc", size * 4)
    im = Image.new("L", (size * 6, size * 6))
    ImageDraw.Draw(im).text((size, size), text, font=font, fill=255)
    return np.array(im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)) > 110


def goldfish():
    """A summer-festival goldfish: a round scaled body, black-pupilled eyes, a tall dorsal fin and a wide veil of a tail,
    its fins fading to white with fine rays."""
    pal = Pal()
    RED, DEEP, ORANGE, PALE, WHITE, INK_, GOLD = (pal("#D83010"), pal("#8E1604"), pal("#F07818"), pal("#F0B070"), pal("#E4D8C8"),
                                                   pal(INK), pal("#FFB040"))
    m = Model("goldfish")
    m.ell((0, 0, 0), (17, 13, 9), RED, 2)
    m.ell((9, 0.5, 0), (10.5, 9, 7.6), RED, 3)  # head
    m.ell((18.3, 0.2, 0), (2.6, 2.4, 2.6), ORANGE, 1.6)  # mouth
    m.cone((-11, 0.5, 0), (-20, 1.5, 0), 7.5, 3.4, RED, 3)  # toward the tail

    def rays(length, n, half):  # a fin's colours: fading outward, with rays
        def pick(a, b):
            f, th = np.hypot(a, b) / length, np.arctan2(b, a) / half
            base = np.where(f < 0.40, RED, np.where(f < 0.64, ORANGE, np.where(f < 0.84, PALE, WHITE)))
            return np.where((np.abs(np.sin(th * n * math.pi / 2)) < 0.20) & (f > 0.22) & (f < 0.90), np.where(f < 0.5, DEEP, np.where(f < 0.72, RED, ORANGE)), base)
        return pick
    for sd, up, L in ((-1, 0.54, 37), (1, -0.50, 41)):  # the tail: a big upper and a bigger lower lobe, in folds
        sheet(m, (-17, 1.5, 0), (-math.cos(up), math.sin(up), 0.16 * sd), (math.sin(up), math.cos(up), 0),
              fan(L, 0.50, ripple=0.035, waves=5), rays(L, 7, 0.50), 1.0,
              bend=lambda a, b: 1.6 * np.sin(b * 0.42) * np.clip(a / 30, 0, 1), blend=1.0, reach=50)
    # dorsal fin: tall in front, falling back
    sheet(m, (4, 9, 0), (-0.40, 0.92, 0), (-0.92, -0.40, 0), fan(17, 0.80, ripple=0.03, waves=6), rays(17, 9, 0.80), 0.75, reach=24)
    for sd in (-1, 1):
        sheet(m, (5.5, -4.5, 7.2 * sd), (-0.80, -0.42, 0.55 * sd), (0.4, -0.9, 0), fan(12, 0.55, ripple=0.03), rays(12, 5, 0.55), 0.7, reach=16)  # pectoral
        sheet(m, (-1, -11, 2.8 * sd), (-0.62, -0.78, 0.2 * sd), (0.78, -0.62, 0), fan(12, 0.42, ripple=0.03), rays(12, 5, 0.42), 0.7, reach=16)  # belly fins
    sheet(m, (-12, -7, 0), (-0.72, -0.70, 0), (0.70, -0.72, 0), fan(11, 0.42), rays(11, 5, 0.42), 0.7, reach=16)
    body = lambda X, Y, Z: (X > -17) & ((X / 18.5) ** 2 + (Y / 13.6) ** 2 + (Z / 9.6) ** 2 < 1.12)
    m.paint(lambda X, Y, Z: body(X, Y, Z) & (Y < -4.5 + 0.10 * X), ORANGE)
    m.paint(lambda X, Y, Z: body(X, Y, Z) & (Y < -8.2 + 0.08 * X), PALE)

    def scales(X, Y, Z):  # rows of overlapping arcs behind the gill
        row = np.floor((X + 40) / 4.0)
        yy = (Y + 40) / 4.0 + 0.5 * (row % 2)
        fx, fy = (X + 40) / 4.0 - row, yy - np.floor(yy) - 0.5
        return body(X, Y, Z) & (X < 3.0) & (np.abs(np.hypot(fx - 1.0, fy * 1.25) - 0.72) < 0.15)
    m.paint(lambda X, Y, Z: scales(X, Y, Z) & (Y >= -4.5 + 0.10 * X), GOLD)
    m.paint(lambda X, Y, Z: scales(X, Y, Z) & (Y < -4.5 + 0.10 * X) & (Y > -8.2 + 0.08 * X), RED)
    m.paint(lambda X, Y, Z: (np.abs(np.hypot(X - 11.5, Y - 0.5) - 7.6) < 0.8) & (X < 9.5) & (np.abs(Z) > 3), DEEP)  # gill cover
    m.paint(lambda X, Y, Z: (X > 17.5) & (np.abs(Y + 0.2) < 0.55), INK_)  # the mouth's opening
    for sd in (-1, 1):
        m.sphere((11.8, 3.2, 5.6 * sd), 3.1, WHITE, 0.4)
    side_eye(m, 11.8, 3.2, 3.1, 5.5, WHITE, INK_, WHITE, pupil=0.74)
    m.paint(lambda X, Y, Z: (Z > 1.5) & (X > 6) & (X < 17) & (Y > -2) & (Y < 9), GAP)  # nothing to glow through its pupil
    return solid(m, pal, 18000)


def uchiwa():
    """A round festival fan: a red sun over blue waves on paper, bamboo ribs, a gold rim and a handle."""
    def draw(p, pal):
        PAPER, RED, BLUE, LIGHT, RIB, GOLD = (pal("#F6F0E0"), pal("#E83838"), pal("#3A6CD8"), pal("#80B8F0"),
                                              pal("#C89058"), pal("#F8C848"))
        R = 30

        def colour(X, Y):
            c = np.full(X.shape, PAPER)
            c = np.where(np.hypot(X - 8, Y - 10) < 10, RED, c)
            wave = Y < -2 + 3 * np.sin(X * 0.25)
            c = np.where(wave, BLUE, c)
            c = np.where(wave & (np.abs(Y + 2 - 3 * np.sin(X * 0.25)) < 1.2), LIGHT, c)
            c = np.where(np.hypot(X, Y) > R - 2, GOLD, c)
            return c
        poly = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
        slab(p, poly, colour, W=0.8, lo=(-32, -32), hi=(32, 32))
        for k in range(15):  # ribs
            a = math.radians(200 + k * 10)
            p.line((0, -R + 2, -1.6), (-(R - 2) * math.cos(a) * 0.0 + (R - 2) * math.cos(math.radians(270 - 70 + k * 10)),
                                        (R - 2) * math.sin(math.radians(270 - 70 + k * 10)), -1.6), RIB)
        p.line((0, -R, 0), (0, -R - 26, 0), RIB, width=1.6)
        p.ball((0, -R - 27, 0), 2, GOLD)
    return points_at(draw, 10000, 0.6)


def owl():
    """An owl perched on a branch, facing the viewer: a heart-shaped face, big amber eyes with black pupils, a slanting brow
    up into the ear tufts, a speckled breast and barred wings."""
    pal = Pal()
    BROWN, TAN, CREAM, AMBER, DARK, INK_ = pal("#A05C28"), pal("#CC8E48"), pal("#DCC08C"), pal("#FFB400"), pal("#5C3418"), pal(INK)
    m = Model("owl")
    m.ell((0, 0, 0), (14, 19, 12), BROWN, 3)  # body
    m.ell((0, 22, 0), (15.5, 13, 12.5), BROWN, 3)  # head
    for sd in (-1, 1):
        m.cone((9 * sd, 31, -2), (14.5 * sd, 41, -1), 3.6, 0.7, BROWN, 1.5)  # ear tufts
        m.ell((13 * sd, 0, 1), (4.4, 16, 9), DARK, 1.5)  # wings
        for k in range(3):
            m.cone(((3.0 + 2.4 * k) * sd, -17.5, -7), ((3.0 + 2.6 * k) * sd, -22, -9.5), 1.3, 0.8, AMBER, 0.2)  # talons
    front = lambda Z: Z < -3
    m.paint(lambda X, Y, Z: (Z < -4) & (Y < 9) & (Y > -19) & ((X / 9.8) ** 2 + ((Y + 4) / 15.5) ** 2 < 1), CREAM)  # breast

    def flecks(X, Y, Z):  # rows of small v's
        row = np.floor((Y + 40) / 4.0)
        fx = ((X + 40) / 4.4 + 0.5 * (row % 2)) % 1 - 0.5
        return (Z < -4) & (Y < 7) & ((X / 9.2) ** 2 + ((Y + 4) / 14.8) ** 2 < 1) & (np.abs((Y + 40) / 4.0 - row - 0.35 - 1.1 * np.abs(fx)) < 0.17) & (np.abs(fx) < 0.36)
    m.paint(flecks, BROWN)
    m.paint(lambda X, Y, Z: (np.abs(X) > 11.0) & (np.abs(X) < 18) & (Y < 13) & (Y > -17) & (np.sin(Y * 1.15 + np.abs(X) * 0.5) > 0.55), TAN)  # wing bars
    disc = lambda X, Y: np.minimum(np.hypot(X - 6.6, Y - 21.5), np.hypot(X + 6.6, Y - 21.5))
    m.paint(lambda X, Y, Z: front(Z) & (disc(X, Y) < 9.2), DARK)  # the face's dark edge
    m.paint(lambda X, Y, Z: front(Z) & (disc(X, Y) < 8.1), CREAM)
    for sd in (-1, 1):
        m.sphere((6.6 * sd, 21.8, -8.2), 5.0, AMBER, 0.4)
        face_eye(m, 6.6 * sd, 21.8, 4.9, -5, AMBER, INK_, pal("#FFF8E8"), pupil=0.60, rim=INK_, rim_wide=0.17)
        # brow: a dark wedge from the beak up into the tuft
        m.paint(lambda X, Y, Z, sd=sd: front(Z) & (X * sd > 0) & (X * sd < 15) & (np.abs(Y - (25.2 + 0.62 * X * sd)) < 0.6 + 0.10 * X * sd), DARK)
    m.cone((0, 20.5, -11.5), (0, 14.8, -14.2), 2.3, 0.7, TAN, 0)  # beak
    m.paint(lambda X, Y, Z: (Z > 3) & (np.abs(X) < 13) & (Y > 13) & (Y < 30), GAP)  # nothing to glow through its pupils
    m.paint(lambda X, Y, Z: (Z < -10.5) & (np.abs(X) < 0.55 * (22.5 - Y)) & (np.abs(X) < 2.4) & (Y < 21) & (Y > 13), TAN)
    m.tube([(-31, -23, -5), (-10, -22.5, -6), (12, -23.5, -6), (31, -21, -4)], [2.8, 2.4], DARK, 0.5)  # branch
    m.cone((20, -22.5, -5), (28, -13, -6), 1.5, 0.8, DARK, 0.5)
    m.ell((29.5, -10.5, -6), (2.4, 4.2, 1.2), pal("#5CB83C"), 0)  # a leaf
    return solid(m, pal, 18000)


def octopus():
    """An octopus: a round head and eight curling arms with pale suckers underneath."""
    pal = Pal()
    RED, ORANGE, PALE = pal("#F05848"), pal("#F88858"), pal("#FCD0B8")
    m = Model("octopus")
    m.ell((0, 18, 0), (14, 17, 13), RED, 2)
    for sd in (-1, 1):
        m.sphere((6 * sd, 10, -10.5), 3.0, PALE, 0.3)
        m.paint(sculpt_mask((6 * sd, 10, -13.4), 1.4), GAP)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        d = np.array([math.cos(a), 0, math.sin(a)])
        pts = [d * 7 + np.array([0, 4, 0])]
        r = 7.0
        for s in range(1, 8):  # each arm reaches out and curls up at its tip
            r += 5.5
            y = 4 - s * 3 + max(0, s - 5) ** 2 * 2.6
            twist = a + 0.22 * s * (1 if k % 2 else -1)
            pts.append(np.array([math.cos(twist) * r, y, math.sin(twist) * r]))
        m.tube(pts, [3.4, 2.8, 2.2, 1.6, 1.1, 0.7, 0.5, 0.3], ORANGE if k % 2 else RED, 1.5)
    m.paint(lambda X, Y, Z: (Y < 2) & (np.sin(X * 1.5) * np.sin(Z * 1.5) > 0.55), PALE)  # suckers
    return solid(m, pal, 14000)


def sea_turtle():
    """A sea turtle swimming, seen from above: a domed shell of green plates outlined in gold, four flippers."""
    pal = Pal()
    SHELL, PLATE, GOLD, SKIN, SPOT = pal("#2E9858"), pal("#58C070"), pal("#F8D060"), pal("#A8D888"), pal("#E8F0C0")
    m = Model("sea_turtle")
    m.ell((0, 0, 0), (22, 17, 7), SHELL, 1)
    m.sphere((27, 0, 0), 6, SKIN, 2)  # head
    m.cone((20, 0, 0), (24, 0, 0), 4, 4, SKIN, 2)
    for sd in (-1, 1):
        m.tube([(10, 12 * sd, 0), (16, 26 * sd, -1), (8, 38 * sd, -2)], [4, 3, 1], SKIN, 1.5)  # front flippers
        m.tube([(-14, 11 * sd, 0), (-22, 19 * sd, -1), (-28, 22 * sd, -1)], [3, 2.2, 0.8], SKIN, 1.2)  # back
        m.paint(sculpt_mask((30.5, 3 * sd, -3), 1.1), GAP)
    # plates: a hexagon-ish pattern of lighter scutes with gold seams
    def plates(X, Y, Z):
        u = X / 7.5
        v = Y / 6.5 + 0.5 * (np.floor(u) % 2)
        fu, fv = u - np.floor(u), v - np.floor(v)
        return (np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < 0.12) & (np.abs(Z) > 2) & (np.hypot(X / 22, Y / 17) < 0.98)
    m.paint(lambda X, Y, Z: (np.hypot(X / 22, Y / 17) < 0.95) & (np.abs(Z) > 3), PLATE)
    m.paint(plates, GOLD)
    m.paint(lambda X, Y, Z: (X > 18) & (np.sin(X * 2) * np.sin(Y * 2) > 0.7), SPOT)
    return solid(m, pal, 13000)


def seahorse():
    """A seahorse: a horse-like head with a long snout and crown, a ridged curved belly and a tightly curled tail."""
    pal = Pal()
    GOLD, ORANGE, PALE, FIN = pal("#F8B840"), pal("#F07A30"), pal("#FCE0A0"), pal("#F8E8C0")
    m = Model("seahorse")
    spine = [(6, 44, 0), (2, 36, 0), (-2, 26, 0), (0, 14, 0), (4, 4, 0), (4, -6, 0), (-2, -14, 0), (-10, -16, 0),
             (-14, -10, 0), (-10, -5, 0), (-6, -8, 0)]
    m.tube(spine, [5, 6.5, 8, 8.5, 7, 5, 3.5, 2.6, 2.0, 1.4, 1.0], GOLD, 1.5)
    m.cone((8, 44, 0), (22, 41, 0), 2.6, 1.3, GOLD, 1)  # snout
    m.sphere((4, 46, 0), 5.5, GOLD, 1.5)  # head
    for k in range(4):  # coronet
        m.cone((2 + k, 50, 0), (1 + k * 1.5, 55 + k % 2 * 2, 0), 1.0, 0.4, ORANGE, 0.3)
    m.ell((-7, 22, 0), (4, 8, 0.8), FIN, 1)  # dorsal fin
    m.paint(lambda X, Y, Z: (np.sin(Y * 1.4) > 0.75), ORANGE)  # body rings
    m.paint(lambda X, Y, Z: (X > 5) & (Y < 30) & (Y > 2), PALE)  # belly
    for sd in (-1, 1):
        m.paint(sculpt_mask((7, 47, 4.6 * sd), 1.1), GAP)
    return solid(m, pal, 11000)


def rose():
    """A rose in bloom: spiralling petals opening outward around a tight bud, a stem with leaves."""
    pal = Pal()
    RED, DEEP, PINK, GREEN, LEAF = pal("#F03850"), pal("#C82840"), pal("#F87890"), pal("#48B858"), pal("#70D070")
    m = Model("rose")
    m.ell((0, 2, 0), (5, 7, 5), DEEP, 2)  # the bud
    for k in range(16):  # petals: cupped plates spiralling out, each row more open
        row = k / 15
        a = k * 2.4
        r = 4 + row * 15
        lean = 0.15 + row * 1.0
        c = np.array([math.cos(a) * r * 0.6, 2 + 6 * (1 - row) - 2 * row, math.sin(a) * r * 0.6])
        n = np.array([math.cos(a) * math.sin(lean), math.cos(lean), math.sin(a) * math.sin(lean)])
        m.ell(c + n * 2, (6 + row * 5, 6 + row * 5, 6 + row * 5), RED if k % 3 else PINK, 1.0)
        m.carve(c + n * 6.5, 6.2 + row * 5)
    m.paint(lambda X, Y, Z: (np.hypot(X, Z) < 5) & (Y > 4), DEEP)
    m.tube([(0, -6, 0), (2, -24, 0), (-1, -48, 0)], [1.4, 1.2, 1.0], GREEN, 0.5)  # stem
    for sd in (-1, 1):
        m.ell((7 * sd, -26 - sd * 6, 0), (7, 2.5, 1), LEAF, 1)
    return solid(m, pal, 12000)


def lotus():
    """A lotus: rows of pointed pink petals with white bases opening around a gold seed head, on a lily pad."""
    pal = Pal()
    PINK, WHITE, GOLD, GREEN, DARKG = pal("#F48CC0"), pal("#FBE8F2"), pal("#F8D048"), pal("#58C060"), pal("#3A9848")
    m = Model("lotus")
    m.cone((0, 0, 0), (0, 6, 0), 5, 4, GOLD, 1)
    m.paint(lambda X, Y, Z: (Y > 5) & (np.sin(X * 1.6) * np.sin(Z * 1.6) > 0.5), GREEN)
    for row, (n, L, open_) in enumerate(((7, 14, 0.5), (9, 20, 0.95), (11, 24, 1.35))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * row) / n
            d = np.array([math.cos(a), 0, math.sin(a)])
            base = d * (3 + row * 2)
            tip = base + d * L * math.sin(open_) + np.array([0, L * math.cos(open_) + 2, 0])
            mid = (base + tip) / 2 + d * 1.5
            m.tube([base, mid, tip], [1.6, 4.0 - row * 0.3, 0.4], PINK, 0.6)
    m.paint(lambda X, Y, Z: (np.hypot(X, Z) < 9) & (Y < 4) & (Y > -2), WHITE)  # petal bases, not the pad below
    m.ell((0, -4, 0), (30, 1.0, 30), GREEN, 1)  # pad
    m.paint(lambda X, Y, Z: (Y < -3) & (np.sin(np.arctan2(Z, X) * 9) > 0.85), DARKG)  # veins
    m.carve((29, -4, 0), 7)  # the notch
    return solid(m, pal, 13000)


def star():
    """A five-pointed star in the round: ten bevelled faces in gold, white-hot edges, with small sparkles."""
    def draw(p, pal):
        GOLD, BRIGHT, WHITE = pal("#F8C840"), pal("#FCE890"), pal("#FFFFFF")
        outer, inner, depth = 40.0, 17.0, 9.0
        pts = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5
            r = outer if k % 2 == 0 else inner
            pts.append(np.array([r * math.cos(a), r * math.sin(a), 0.0]))
        for front in (-1, 1):
            apex = np.array([0, 0, depth * front])
            for k in range(10):
                a, b = pts[k], pts[(k + 1) % 10]
                p.tri(apex, a, b, GOLD if k % 2 == 0 else BRIGHT)
        for k in range(10):
            p.line(pts[k], np.array([0, 0, -depth]), WHITE)
            p.line(pts[k], pts[(k + 1) % 10], WHITE, width=0.4)
        rnd = random.Random(3)
        for _ in range(14):  # sparkles: little four-pointed glints round the star
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(44, 56)
            c = np.array([r * math.cos(a), r * math.sin(a), rnd.uniform(-4, 4)])
            s = rnd.uniform(1.5, 3.5)
            p.line(c - [s, 0, 0], c + [s, 0, 0], WHITE)
            p.line(c - [0, s, 0], c + [0, s, 0], WHITE)
    return points_at(draw, 9000, 0.5)


def crescent_moon():
    """A crescent moon with soft craters, and a few twinkling stars beside it."""
    pal = Pal()
    MOON, SHADE, STAR = pal("#F8E8A0"), pal("#E8C878"), pal("#FFFFFF")
    m = Model("crescent_moon")
    m.ell((0, 0, 0), (30, 30, 9), MOON, 0)
    m.carve((17, 10, 0), 25.5)
    for (x, y, r) in ((-20, -8, 3.5), (-14, 14, 2.6), (-24, 6, 2.2), (-6, -22, 3.0)):
        m.paint(lambda X, Y, Z, x=x, y=y, r=r: (X - x) ** 2 + (Y - y) ** 2 < r * r, SHADE)
    for (x, y, s) in ((28, 22, 4.5), (34, -6, 3.2), (18, -30, 2.6)):  # four-pointed stars
        m.cone((x - s, y, 0), (x + s, y, 0), 0.9, 0.9, STAR, 0.4)
        m.cone((x, y - s, 0), (x, y + s, 0), 0.9, 0.9, STAR, 0.4)
    return solid(m, pal, 11000)


def atom():
    """An atom: three tilted electron orbits round a nucleus of red and blue balls, with glowing electrons."""
    def draw(p, pal):
        ORBIT, ELEC, RED, BLUE = pal("#68D8F8"), pal("#F4F8FF"), pal("#F05050"), pal("#5070F0")
        R, r = 44, 15
        for k in range(3):
            tilt = math.radians(60 * k)
            n = int(2 * math.pi * R / (p.step * 0.7))
            for j in range(n):
                t = 2 * math.pi * j / n
                v = np.array([R * math.cos(t), r * math.sin(t), 0])
                v = np.array([v[0] * math.cos(tilt) - v[1] * math.sin(tilt), v[0] * math.sin(tilt) + v[1] * math.cos(tilt), 0])
                v = rot_x(v, math.radians(35))
                p.put(v, ORBIT)
                if j in (n // 5, n * 3 // 5 + k * 7):
                    p.ball(v, 3.2, ELEC)
        rnd = random.Random(4)
        for k in range(14):
            v = np.array([rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)])
            v = v / np.linalg.norm(v) * 5 * rnd.random() ** 0.3
            p.ball(v, 3.0, RED if k % 2 else BLUE)
    return points_at(draw, 9000, 0.5)


def music_notes():
    """Two beamed eighth notes, gold, with a pink one beside them."""
    def draw(p, pal):
        GOLD, PINK, WHITE = pal("#F8C848"), pal("#F07FB8"), pal("#FCEFD0")

        def note(cx, cy, c, scale=1.0):  # an oval head tilted up
            for r in np.arange(0, 1.0001, p.step / (7 * scale)):
                n = max(6, int(2 * math.pi * 7 * scale * r / p.step))
                for k in range(n):
                    a = 2 * math.pi * k / n
                    x, y = 7 * scale * r * math.cos(a), 4.8 * scale * r * math.sin(a)
                    xr, yr = x * math.cos(0.45) - y * math.sin(0.45), x * math.sin(0.45) + y * math.cos(0.45)
                    for z in (-1.8, 1.8):
                        p.put((cx + xr, cy + yr, z), c, (0, 0, -1 if z < 0 else 1), two_sided=True)
        note(-18, -20, GOLD)
        note(12, -12, GOLD)
        p.line((-12.2, -17, 0), (-12.2, 30, 0), GOLD, width=1.1)
        p.line((17.8, -9, 0), (17.8, 38, 0), GOLD, width=1.1)
        for dy in np.arange(0, 6, p.step):  # the beam
            p.line((-12.2, 24 + dy, 0), (17.8, 32 + dy, 0), WHITE if dy < 1 else GOLD, width=0.9)
        note(40, 0, PINK, 0.8)  # a single note with its flag
        p.line((44.6, 2, 0), (44.6, 38, 0), PINK, width=0.9)
        for k in range(10):
            t = k / 9
            p.line((44.6, 38 - t * 4, 0), (52 - 2 * t, 26 - t * 14, 0), PINK, width=0.5)
    return points_at(draw, 9000, 0.5)


def hot_air_balloon():
    """A hot-air balloon: an envelope of rainbow gores, a woven basket below on ropes, a flame in the burner."""
    pal = Pal()
    gores = [pal(h) for h in ("#F04848", "#F89040", "#F8D848", "#58C868", "#4890F0", "#9068E0")]
    BASKET, ROPE, FLAME, WHITE = pal("#C88848"), pal("#E8D0A0"), pal("#FFD040"), pal("#F6F2EA")
    m = Model("hot_air_balloon")
    m.ell((0, 20, 0), (24, 27, 24), gores[0], 0)
    m.cone((0, 2, 0), (0, -14, 0), 17, 6, gores[0], 6)
    for k in range(12):
        m.paint(lambda X, Y, Z, k=k: ((np.arctan2(Z, X) + math.pi) / (2 * math.pi) * 12).astype(int) % 12 == k,
                gores[k % 6])
    m.paint(lambda X, Y, Z: (np.abs(Y - 20) < 1.5), WHITE)  # a band round the middle
    m.ell((0, -30, 0), (6, 4.5, 6), BASKET, 0.5)
    m.paint(lambda X, Y, Z: (Y < -26) & (np.sin(Y * 3) > 0.5), WHITE)
    for sd in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        m.cone((5 * sd[0], -27, 5 * sd[1]), (6 * sd[0], -15, 6 * sd[1]), 0.4, 0.4, ROPE, 0)
    m.cone((0, -24, 0), (0, -18, 0), 2.0, 0.3, FLAME, 0.5)
    return solid(m, pal, 13000)


def paper_plane():
    """A paper aeroplane gliding, with a dotted trail looping behind it."""
    def draw(p, pal):
        WHITE, CREAM, BLUE, TRAIL = pal("#F6F4EE"), pal("#E8E0CC"), pal("#5888E8"), pal("#B8D8FF")
        nose, tail_top = np.array([34.0, 6, 0]), np.array([-16.0, 10, 0])
        keel = np.array([-14.0, -4, 0])
        for sd in (-1, 1):
            wing = np.array([-18.0, 13, 20 * sd])
            p.tri(nose, tail_top, wing, WHITE, BLUE)
            p.tri(nose, tail_top, keel, CREAM, BLUE)
        for k in range(70):  # a loop-the-loop trail
            t = k / 69
            a = t * 2 * math.pi * 1.1
            x = -20 - t * 70 + 14 * math.sin(a)
            y = 6 - 14 * (1 - math.cos(a)) * 0.6 + 4 * t
            if k % 3 != 2:
                p.ball((x, y, 0), 0.8, TRAIL)
    return points_at(draw, 8000, 0.4)


def diamond():
    """A brilliant-cut diamond: a flat table, crown and pavilion facets in icy white, cyan and pale blue."""
    def draw(p, pal):
        cols = [pal(h) for h in ("#F4FAFF", "#A8E8FF", "#70C8F8", "#C8D8FF")]
        N, R, rt, ht, hp = 16, 34, 18, 10, 30
        girdle = [np.array([R * math.cos(2 * math.pi * k / N), 0, R * math.sin(2 * math.pi * k / N)]) for k in range(N)]
        table = [np.array([rt * math.cos(2 * math.pi * (k + 0.5) / N), ht, rt * math.sin(2 * math.pi * (k + 0.5) / N)])
                 for k in range(N)]
        culet = np.array([0, -hp, 0])
        top = np.array([0, ht, 0])
        for k in range(N):
            g0, g1, t0, t1 = girdle[k], girdle[(k + 1) % N], table[k - 1], table[k]
            p.tri(g0, g1, t1, cols[k % 4], cols[0])
            p.tri(g0, t1, t0, cols[(k + 1) % 4])
            p.tri(top, t0, t1, cols[3] if k % 2 else cols[0])
            p.tri(g0, g1, culet, cols[(k + 2) % 4], cols[0])
    return points_at(draw, 10000, 0.6)


def bonsai():
    """A bonsai pine: a twisting trunk and branches, pads of needle tufts (dark at the base, light at the tips) and a
    shallow blue glazed pot."""
    def draw(p, pal):
        TRUNK, BARK, DARK, GREEN, TIP, POT, RIM = (pal("#B07848"), pal("#8A5A38"), pal("#2E8A48"), pal("#48B860"),
                                                   pal("#A8E890"), pal("#4870C8"), pal("#F6F2EA"))

        def limb(pts, r0, r1, col):
            pts = [np.array(q, float) for q in pts]
            seg = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
            total = sum(np.linalg.norm(b_ - a_) for a_, b_ in seg)
            done = 0.0
            for a_, b_ in seg:
                L = np.linalg.norm(b_ - a_)
                for t in np.arange(0, L, p.step * 1.5):
                    f = (done + t) / total
                    p.ball(a_ + (b_ - a_) * t / L, r0 + (r1 - r0) * f, col if int((done + t) / 3) % 3 else BARK)
                done += L
        limb([(0, 0, 0), (-6, 10, 2), (4, 20, -1), (-2, 30, 1), (8, 38, 0)], 4.5, 1.4, TRUNK)
        limb([(-4, 14, 1), (-18, 18, 3), (-28, 17, 2)], 2.0, 0.7, TRUNK)
        limb([(3, 24, -1), (16, 27, 0), (26, 25, 1)], 1.8, 0.6, TRUNK)
        limb([(-1, 28, 1), (-10, 33, 2)], 1.4, 0.6, TRUNK)
        rnd = random.Random(11)
        for (c, rx, ry, rz) in (((-28, 19, 2), 11, 3.5, 8), ((26, 27, 1), 10, 3.2, 8), ((8, 41, 0), 13, 4, 10),
                                ((-10, 35, 2), 8, 3, 7)):
            c = np.array(c, float)
            n = int(rx * rz * 2.2)
            for _ in range(n):  # tufts of needles over the top and sides of each pad
                u, v = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
                if u * u + v * v > 1:
                    continue
                h = math.sqrt(max(0.0, 1 - u * u - v * v))
                base = c + np.array([u * rx, (h * 0.9 - 0.35) * ry, v * rz])
                for k in range(5):
                    a = 2 * math.pi * k / 5 + rnd.uniform(0, 1)
                    d = np.array([math.cos(a) * 0.7, 1.0, math.sin(a) * 0.7])
                    d /= np.linalg.norm(d)
                    L = rnd.uniform(2.2, 3.6)
                    mid = base + d * L * 0.55
                    p.line(base, mid, DARK if h < 0.5 else GREEN)
                    p.line(mid, base + d * L, TIP if h > 0.3 else GREEN)
        for y in np.arange(-8, 0.01, p.step):  # the pot: an oval tub, wider at the top, with a white rim
            k = 0.85 + 0.15 * (y + 8) / 8
            n = int(2 * math.pi * 24 * k / p.step)
            for j in range(n):
                a = 2 * math.pi * j / n
                q = (24 * k * math.cos(a), y, 14 * k * math.sin(a))
                p.put(q, RIM if y > -1.2 else POT, (math.cos(a), 0, math.sin(a)))
    return points_at(draw, 13000, 0.6)


def peacock():
    """A peacock in display: a great fan of tail feathers, each with a bronze, green and blue eye, behind a blue body
    with a crested head."""
    def draw(p, pal):
        BLUE, TEAL, GREEN, BRONZE, GOLD, EYE, DEEP, WING, BEAK = (
            pal("#2C68F0"), pal("#30C0B0"), pal("#40C060"), pal("#C89838"), pal("#F8D050"), pal("#2848C8"),
            pal("#6A50D8"), pal("#B88850"), pal("#F0E0B0"))
        centre = np.array([0.0, 6.0, 4.0])
        n = 46
        for k in range(n):  # the fan, facing the viewer (-z)
            ang = math.radians(8 + 164 * k / (n - 1))
            d = np.array([math.cos(ang), math.sin(ang), 0.0])
            side = np.array([-d[1], d[0], 0.0])
            L = 54 + 6 * math.sin(k * 1.7)
            z = 4 + 2.0 * math.sin(k * 0.9)
            for t in np.arange(6, L - 5, p.step):  # shaft and vane
                w = 0.6 + 2.6 * (t / L) ** 1.5
                col = GREEN if t < L * 0.55 else (TEAL if t < L * 0.75 else BRONZE)
                q = centre + d * t + np.array([0, 0, z - 4])
                p.put(q, GOLD)
                for v in np.arange(-w, w + 1e-6, p.step):
                    p.put(q + side * v, col, (0, 0, -1), two_sided=True)
            e = centre + d * (L - 4) + np.array([0, 0, z - 4.2])  # the eye
            for (r, col) in ((4.6, GOLD), (3.6, BRONZE), (2.7, TEAL), (1.8, EYE), (0.9, DEEP)):
                for rr in np.arange(0, r, p.step):
                    m = max(6, int(2 * math.pi * max(rr, 0.4) / p.step))
                    for j in range(m):
                        a = 2 * math.pi * j / m
                        q = e + side * (rr * math.cos(a)) + d * (rr * 1.25 * math.sin(a)) + np.array([0, 0, -0.05 * r])
                        p.put(q, col, (0, 0, -1), two_sided=True)
        p.ball((0, 7, -2), 6.5, BLUE)  # body
        p.ball((0, 2, -1), 5.5, BLUE)
        for sd in (-1, 1):
            p.ball((5.5 * sd, 5, 0), 4.0, WING)  # folded wings
        for k in range(10):  # neck
            t = k / 9
            p.ball((0.6 * math.sin(t * 2), 12 + t * 13, -3 - 1.5 * t), 3.0 - 1.0 * t, BLUE)
        p.ball((0.8, 26.5, -5), 2.6, BLUE)  # head
        p.line((0.8, 26, -7.5), (0.8, 25.2, -9.5), BEAK, width=0.6)
        for k in range(5):  # crest
            q = np.array([0.8 + (k - 2) * 0.9, 29, -5.5])
            p.line((0.8, 28, -5), q + [0, 3.5, 0], TEAL)
            p.ball(q + [0, 3.8, 0], 0.7, BLUE)
    return points_at(draw, 17000, 0.6)


def swan():
    """A swan gliding with its wings raised in an arch: layered coverts, secondaries and long primaries, an S-curved
    neck and a gold beak with a dark knob."""
    pal = Pal()
    WHITE, SHADE, GOLD, DARK = pal("#F8F6F0"), pal("#D8E2F2"), pal("#F8A838"), pal("#605858")
    m = Model("swan")
    m.ell((0, 0, 0), (22, 9.5, 12), WHITE, 3)  # body
    m.tube([(16, 4, 0), (24, 14, 0), (20, 26, 0), (24, 36, 0), (30, 38, 0)], [4.5, 3.4, 2.8, 2.6, 2.6], WHITE, 1.5)
    m.sphere((30, 38, 0), 3.8, WHITE, 1)
    m.cone((33, 38, 0), (40, 35, 0), 1.6, 0.6, GOLD, 0.4)
    m.sphere((33.6, 38.6, 0), 1.1, DARK, 0.3)  # the knob at the base of the beak
    for sd in (-1, 1):
        m.paint(sculpt_mask((31.5, 39, 3.4 * sd), 1.0), GAP)
        # the wing: an arch rising from the shoulder, up and back, then curving out at the wrist
        arm = [np.array(v, float) for v in ((6, 6, 7 * sd), (-2, 20, 13 * sd), (-12, 28, 16 * sd), (-24, 30, 18 * sd))]
        m.tube(arm, [3.2, 2.6, 2.0, 1.4], WHITE, 1.5)
        n = 13
        for k in range(n):  # flight feathers hanging back from the arm: short near the body, long at the tip
            t = k / (n - 1)
            i = min(2, int(t * 3))
            base = arm[i] + (arm[i + 1] - arm[i]) * (t * 3 - i)
            L = 9 + 20 * t ** 1.3
            tip = base + np.array([-L * 0.85, -L * (0.55 - 0.35 * t), 2.0 * sd * t])
            m.ell((base + tip) / 2, (L / 2 + 1, 2.6 - 0.8 * t, 1.1), WHITE if k % 2 else SHADE, 0.8)
            m.cone(base, tip, 1.6, 0.6, WHITE if k % 2 else SHADE, 0.8)
        for k in range(6):  # coverts over the top of the wing
            t = k / 5
            c = arm[0] + (arm[2] - arm[0]) * t + np.array([-3, 1.5, 0])
            m.ell(c, (5.5, 3.0, 1.6), WHITE, 1.2)
    m.cone((-20, 2, 0), (-28, 8, 0), 4, 1, WHITE, 2)  # tail
    m.paint(lambda X, Y, Z: (X > 31) & (X < 34) & (Y > 36), DARK)
    return solid(m, pal, 14000)


def earth():
    """The Earth: blue oceans, green and gold continents, white polar caps and wisps of cloud."""
    pal = Pal()
    OCEAN, DEEP, LAND, DESERT, ICE = pal("#3A80E8"), pal("#2858C0"), pal("#58C060"), pal("#E8C870"), pal("#F4F8FF")
    m = Model("earth")
    R = 34
    m.sphere((0, 0, 0), R, OCEAN, 0)

    def noise(X, Y, Z):
        n = np.zeros_like(X)
        for (f, ph, w) in ((0.09, 0.3, 1.0), (0.17, 1.7, 0.5), (0.31, 2.9, 0.25)):
            n += w * np.sin(X * f + ph) * np.sin(Y * f * 1.3 + ph * 2) * np.sin(Z * f * 0.9 + ph * 3)
        return n
    m.paint(lambda X, Y, Z: noise(X, Y, Z) < -0.05, DEEP)
    m.paint(lambda X, Y, Z: noise(X, Y, Z) > 0.18, LAND)
    m.paint(lambda X, Y, Z: (noise(X, Y, Z) > 0.18) & (np.abs(Y) < 12) & (np.sin(X * 0.4) > 0.3), DESERT)
    m.paint(lambda X, Y, Z: np.abs(Y) > R * 0.86, ICE)
    m.paint(lambda X, Y, Z: np.sin(X * 0.3 + Y * 0.6) * np.sin(Z * 0.5 - Y * 0.2) > 0.86, ICE)  # clouds
    return solid(m, pal, 12000)


def digit(rows):
    """A numeral as Minecraft's own font draws it, five square pixels wide and seven high (100 units): a pale core in a
    gold body with an orange rim, flat, on two faces."""
    on = np.array([[c == "#" for c in r] for r in rows.split()])
    pal, side, fine = Pal(), 100 / 7, 19  # stars along a pixel's side
    CORE, GOLD, RIM = pal("#FFF3CC"), pal("#FFC94A"), pal("#F8923A")
    p = Points(side / fine)
    m = np.pad(np.kron(on, np.ones((fine, fine), bool)), 8)
    deep = np.zeros(m.shape, int)  # stars in from the numeral's edge, corners included
    while m.any():
        deep += m
        m = np.logical_and.reduce([np.roll(m, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    for r, c in zip(*np.nonzero(deep)):
        d = deep[r, c]
        for z in (-5, 5):
            p.put(((c - deep.shape[1] / 2) * p.step, (deep.shape[0] - r) * p.step, z), CORE if d > 6 else GOLD if d > 2 else RIM)
    I, J, K, col, tone = p.arrays()
    return pal.hex, I, J, K, col, tone


def digit_2():
    return digit(".###. #...# ....# ..##. .#... #...# #####")


def digit_0():
    return digit(".###. #...# #..## #.#.# ##..# #...# .###.")


def digit_7():
    return digit("##### #...# ....# ...#. ..#.. ..#.. ..#..")


SHAPES = {f.__name__: f for f in (torii, tokyo_tower, crane, sun, rainbow, umbrella, storm, koi, butterfly, sakura,
                                  jellyfish, planet, helix, galaxy, wireframe, phoenix, whale, wave, maneki_neko,
                                  lanterns, ferris_wheel, knot, kiku, dragonfly, snowflake, sensu, heart,
                                  mt_fuji, pagoda, skytree, shinkansen, daruma, goldfish, uchiwa, owl, octopus,
                                  sea_turtle, seahorse, rose, lotus, star, crescent_moon, atom, music_notes,
                                  hot_air_balloon, paper_plane, diamond, bonsai, swan, earth, peacock, sailboat, dolphins,
                                  digit_2, digit_0, digit_7)}


def main():
    import figures  # (it takes its tools from here)
    SHAPES.update(figures.FIGURES)
    import figures_wide
    SHAPES.update(figures_wide.FIGURES)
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
    import shapes3d  # (once, under its own name, as cine/figures.py knows it)
    shapes3d.main()
