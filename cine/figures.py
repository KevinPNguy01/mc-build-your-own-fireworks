"""The showcase shells made anew after seeing the first ones filmed: they had come out as pale blobs, faces turned away.

What the film showed, and what these keep to: stars glow, so pale colours bleach and a hole shows the far side through it:
base colours are deep, black marks are black stars (INK), and nothing burns behind a pupil. Every figure looks +x and shows the
viewer (toward -z) its left side, its head turned to them; `mirrored` ones look the other way. Written by cine/shapes3d.py.
"""
import functools
import math
import random

import numpy as np

import sculpt
from sculpt import GAP, Model
from shapes3d import INK, Pal, fan, points_at, sheet


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def solid(m, pal, target):
    """(From a coarse try to the right grid: much sooner than from a fine one.)"""
    I, J, K, col, tone, _ = m.build(target, 2.5)
    return pal.hex, I, J, K, col, tone


def deep(shape):
    """Without the lightened side: the film's own glow bleaches bright colours enough."""
    hexes, I, J, K, col, tone = shape
    return hexes, I, J, K, col, np.minimum(tone, 1)


def mirrored(make):
    """The same figure looking the other way (-x)."""
    @functools.wraps(make)
    def other():
        hexes, I, J, K, col, tone = make()
        return hexes, np.max(I) - I, J, K, col, tone
    return other


class Frame:
    """A part with directions of its own, a turned head say: places are (forward, up, to its right)."""

    def __init__(self, m, at, forward, up=(0, 1, 0)):
        self.m, self.at, self.f = m, np.array(at, float), unit(forward)
        self.u = unit(np.array(up, float) - self.f * (np.array(up, float) @ self.f))
        self.s = np.cross(self.f, self.u)

    def p(self, c):
        return self.at + c[0] * self.f + c[1] * self.u + c[2] * self.s

    def local(self, X, Y, Z):
        x, y, z = X - self.at[0], Y - self.at[1], Z - self.at[2]
        return tuple(x * d[0] + y * d[1] + z * d[2] for d in (self.f, self.u, self.s))

    def ell(self, c, r, color, blend=2.0):
        c, r = np.array(c, float), np.array(r, float)
        at, big = self.p(c), float(max(r))

        def sdf(X, Y, Z):
            a = [(q - o) / k for q, o, k in zip(self.local(X, Y, Z), c, r)]
            k0 = np.sqrt(sum(q * q for q in a))
            return k0 * (k0 - 1) / np.maximum(np.sqrt(sum((q / k) ** 2 for q, k in zip(a, r))), 1e-6)
        self.m.parts.append(sculpt.Part(at - big, at + big, sdf, color, blend))

    def cone(self, a, b, ra, rb, color, blend=1.0):
        self.m.cone(self.p(a), self.p(b), ra, rb, color, blend)

    def tube(self, pts, radii, color, blend=0.8, steps=6):
        self.m.tube([self.p(q) for q in pts], radii, color, blend, steps)

    def paint(self, fn, color, reach=26):
        """Paints where fn(forward, up, right), no further than `reach` from the frame's middle."""
        def where(X, Y, Z):
            f, u, s = self.local(X, Y, Z)
            return (f * f + u * u + s * s < reach * reach) & fn(f, u, s)
        self.m.paint(where, color)

    def eyes(self, f, u, s, r, white, ink, iris=None, pupil=0.62, look=(0.80, 0.05, 0.60), rim=True, clear="near"):
        """An eyeball on each side with a black pupil (in an iris) and a glint, dark round the edge.
        Black sparks leave gaps, and the far side would glow through them: it is taken away behind the nearer eye (clear="both": behind
        both), along the line of sight of a viewer below."""
        for sd in (-1, 1):
            c, d = np.array([f, u, s * sd], float), unit((look[0], look[1], look[2] * sd))
            self.ell(c, (r, r, r), white, 0.2)

            def away(F, U, S, d, c=c):  # (angle from direction d at the eyeball's middle, distance from it in radii)
                q = [F - c[0], U - c[1], S - c[2]]
                n = np.sqrt(sum(x * x for x in q)) + 1e-9
                return np.arccos(np.clip(sum(x * y for x, y in zip(q, d)) / n, -1, 1)), n / r
            if rim:
                self.paint(lambda F, U, S, d=d, away=away: (away(F, U, S, d)[1] < 1.42) & (away(F, U, S, d)[1] > 1.06), ink, 40)
            if iris is not None:
                self.paint(lambda F, U, S, d=d, away=away: (away(F, U, S, d)[1] < 1.1) & (away(F, U, S, d)[0] < pupil * 1.6), iris, 40)
            self.paint(lambda F, U, S, d=d, away=away: (away(F, U, S, d)[1] < 1.1) & (away(F, U, S, d)[0] < pupil * 1.15), ink, 40)
            up = unit(d + np.array([0, 0.42, 0]) + 0.28 * np.array([self.f[2], 0, self.s[2]]) * -1)
            self.paint(lambda F, U, S, d=up, away=away: (away(F, U, S, d)[1] < 1.12) & (away(F, U, S, d)[0] < 0.30), white, 40)
            x, y, z = self.p(c)
            if clear == "both" or z < self.p((f, u, -s * sd))[2]:
                self.m.paint(lambda X, Y, Z, x=x, y=y, z=z: (Z > z + 1.4 * r) & (Z < z + 34) & (np.hypot(X - x, Y - y - 0.3 * (Z - z)) < 1.5 * r), GAP)


def poly(points):
    """Outline from corners (along, across): how far a point lies outside it, below 0 inside."""
    pts = [np.array(q, float) for q in points]

    def inside(a, b):
        near, within = np.full(np.shape(a), 1e9), np.zeros(np.shape(a), bool)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            d = q - p
            t = np.clip(((a - p[0]) * d[0] + (b - p[1]) * d[1]) / (d @ d), 0, 1)
            near = np.minimum(near, np.hypot(a - p[0] - t * d[0], b - p[1] - t * d[1]))
            if p[1] != q[1]:
                within ^= ((p[1] > b) != (q[1] > b)) & (a < d[0] * (b - p[1]) / d[1] + p[0])
        return np.where(within, -near, near)
    # looked up in a table: asked of every corner for every point of the grid, an outline takes minutes
    low, high = np.min(pts, axis=0) - 12, np.max(pts, axis=0) + 12
    step = max(high - low) / 500
    na, nb = (np.ceil((high - low) / step).astype(int) + 1)
    table = inside(*np.meshgrid(low[0] + step * np.arange(na), low[1] + step * np.arange(nb), indexing="ij"))

    def quick(a, b):
        x, y = np.clip((a - low[0]) / step, 0, na - 1.001), np.clip((b - low[1]) / step, 0, nb - 1.001)
        i, j = x.astype(int), y.astype(int)
        x, y = x - i, y - j
        return (table[i, j] * (1 - x) + table[i + 1, j] * x) * (1 - y) + (table[i, j + 1] * (1 - x) + table[i + 1, j + 1] * x) * y
    return quick


def smooth(points, steps=6):
    """A closed curve through the points."""
    pts, out = [np.array(q, float) for q in points], []
    n = len(pts)
    for i in range(n):
        a, b, c, d = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for u in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return out


def arcs(x, y, size, thin=0.15):
    """Rows of overlapping scales: true on their edges."""
    row = np.floor(x / size)
    v = y / size + 0.5 * (row % 2)
    return np.abs(np.hypot(x / size - row - 1.0, (v - np.floor(v) - 0.5) * 1.25) - 0.72) < thin


def arm(m, pts, radii, color, edge):
    """An arm lying on the body, with a dark edge round it: in its own colour alone it could not be told from the body."""
    m.tube([np.array(q, float) + np.array([0, -0.7, 2.0]) for q in pts], [k + 1.2 for k in radii], edge, 0)
    m.tube(pts, radii, color, 0)


def leg(m, pts, radii, color, hoof=None, paw=None):
    m.tube(pts, radii, color, 1.5)
    x, y, z = pts[-1]
    if hoof is not None:
        m.cone((x, y + 0.5, z), (x + 1.0, y - 3.5, z), radii[-1] * 1.05, radii[-1] * 1.35, hoof, 0)
    if paw is not None:
        m.ell((x + 2.4, y - 0.5, z), (radii[-1] * 1.65, radii[-1] * 0.85, radii[-1] * 1.2), paw, 1.0)


# ------------------------------------------------------------------------------------------------ the zodiac's animals
def tiger():
    """A striding tiger: black stripes, cream cheeks and belly, a ringed tail."""
    pal = Pal()
    FUR, CREAM, INK_, AMBER, PINK = pal("#E46C0A"), pal("#DCCDB4"), pal(INK), pal("#FFC820"), pal("#F07088")
    m = Model("tiger")
    # the belly belongs to the body's own colour: the legs keep their fur and stripes
    coat = lambda X, Y, Z: np.where(Y < 25.5 - 5 * ((X + 1) / 26) ** 2, CREAM, FUR).astype(np.int16)
    m.tube([(-33, 31, 0), (-18, 33, 0), (2, 32, 0), (20, 35, 0), (29, 39, 0)], [10, 12, 12.5, 13, 10.5], coat, 3)
    leg(m, [(19, 28, -7), (23, 16, -8), (21, 4, -8)], [6.5, 4.8, 4.2], FUR, paw=CREAM)
    leg(m, [(22, 28, 7), (34, 18, 7), (39, 7, 7)], [6.5, 4.6, 4.0], FUR, paw=CREAM)
    leg(m, [(-28, 28, -7), (-22, 17, -8), (-32, 10, -8), (-29, 4, -8)], [8, 5.6, 4.2, 4.0], FUR, paw=CREAM)
    leg(m, [(-30, 28, 7), (-37, 17, 7), (-47, 10, 7), (-47, 4, 7)], [8, 5.4, 4.0, 3.8], FUR, paw=CREAM)
    m.tube([(-41, 35, 0), (-54, 35, 0), (-63, 46, 0), (-58, 60, 0), (-49, 60, 0)], [3.6, 3.2, 3.0, 2.8, 2.4], FUR, 1.5)
    wave = lambda X, Y: np.sin(X * 0.60 + 0.9 * np.sin(Y * 0.22))
    m.paint(lambda X, Y, Z: (X > -44) & (X < 25) & (Y > 25) & (wave(X, Y) > 0.50 + 0.032 * np.abs(Y - 38)), INK_)
    m.paint(lambda X, Y, Z: (Y < 24) & (Y > 8) & (np.abs(Z) > 4) & ((X > 13) | (X < -16)) & (np.sin(Y * 1.05 + X * 0.15) > 0.62), INK_)
    m.paint(lambda X, Y, Z: (X < -44) & (Y > 28) & (np.sin((X - Y) * 0.52) > 0.45), INK_)
    m.paint(lambda X, Y, Z: (X > -52) & (X < -40) & (Y > 54), CREAM)
    h = Frame(m, (39, 47, -7), (0.60, -0.02, -0.80))
    h.ell((0, 0, 0), (12, 11.5, 13), FUR, 3)
    for sd in (-1, 1):
        h.ell((3, -4.5, 6.5 * sd), (8, 7.5, 7), CREAM, 1.5)
        h.ell((-2, 10.5, 9 * sd), (2.6, 5.4, 5.4), FUR, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > -1.5) & (np.hypot(u - 10.8, s - 9 * sd) < 3.4) & (u > 8), CREAM)
        h.paint(lambda f, u, s, sd=sd: (np.hypot(u - 10.5, s - 9 * sd) > 4.4) & (u > 10.5) & (s * sd > 4), INK_)
        h.paint(lambda f, u, s, sd=sd: (s * sd > 8.6) & (u < 5) & (u > -11) & (np.sin(u * 1.25 + 0.25 * f) > 0.42), INK_)
    h.ell((10.5, -5, 0), (5.5, 4.8, 6.4), CREAM, 1.5)
    h.paint(lambda f, u, s: (u > 5.2) & (f > -6) & (np.abs(s) < 6.8) & (np.abs((np.abs(s) + 0.25 * (u - 5)) % 3.2 - 0.2) < 0.75), INK_)
    h.eyes(9.4, 2.8, 5.6, 3.1, AMBER, INK_, pupil=1.1, look=(0.8, 0.05, 0.55), rim=False)
    h.paint(lambda f, u, s: (f > 12) & (np.abs(s) < 2.6 - 0.7 * (-1.2 - u)) & (u < -1.2) & (u > -4.4), PINK)
    h.paint(lambda f, u, s: (f > 11) & (np.abs(s) < 0.6) & (u < -4.2) & (u > -7), INK_)
    h.paint(lambda f, u, s: (f > 9) & (np.abs(np.hypot(np.abs(s) - 2.7, u + 6.3) - 2.6) < 0.6) & (u < -6.3), INK_)
    return deep(solid(m, pal, 11000))


def rat():
    """A mouse sitting up with a wedge of cheese: big round ears, a pink nose and a long curling tail."""
    pal = Pal()
    FUR, PALE, PINK, INK_, CHEESE, HOLE = pal("#6C76A0"), pal("#C4C4D0"), pal("#F07C98"), pal(INK), pal("#FFC010"), pal("#D87808")
    m = Model("rat")
    m.ell((0, 14, 0), (15, 15, 13), FUR, 3)
    m.ell((-7, 9, -6), (11, 9, 9), FUR, 2)
    m.paint(lambda X, Y, Z: (Z < -4) & ((X / 15) ** 2 + ((Y - 14) / 15) ** 2 + (Z / 13) ** 2 < 1.12) & (((X - 8) / 9) ** 2 + ((Y - 14) / 12) ** 2 < 1), PALE)
    for z in (-10, 6):
        m.ell((9, 1.6, z), (8, 2.6, 3.6), PINK, 1)
    m.tube([(-11, 5, 3), (-26, 2, 2), (-39, 8, 0), (-44, 22, 0), (-35, 32, 0), (-27, 26, 0)], [2.8, 2.2, 1.9, 1.7, 1.4, 1.0], PINK, 1)
    h = Frame(m, (7, 34, -4), (0.64, -0.04, -0.77))
    h.ell((0, 0, 0), (11, 10, 10.5), FUR, 2.5)
    h.cone((7, -2.5, 0), (15, -4, 0), 6, 2.6, FUR, 2.5)
    h.ell((17.4, -3.4, 0), (2.4, 2.2, 2.6), PINK, 0)
    for sd in (-1, 1):
        h.ell((-3, 11, 10 * sd), (2.2, 9, 9), FUR, 1)
        h.paint(lambda f, u, s, sd=sd: (f > -2.4) & (np.hypot(u - 11, s - 10 * sd) < 6.6) & (u > 5), PINK)
        h.ell((9, -6, 4 * sd), (4, 3, 3), PALE, 1)
        for k in (0, 1, 2):
            h.cone((14, -4 - k, 3 * sd), (14, -3.6 - 3.4 * k, 12.5 * sd), 0.55, 0.45, PALE, 0)
    h.eyes(7.0, 2.8, 5.8, 3.4, PALE, INK_, pupil=1.15, look=(0.75, 0.1, 0.6), rim=False)
    wedge = poly([(-10, -5), (11, -5), (11, 5.5)])
    sheet(m, (17, 13, -15), (1, 0.12, -0.15), (0, 1, 0), wedge, CHEESE, 3.4, blend=0, reach=18)
    for x, y, r in ((25, 14, 1.8), (22.5, 9.6, 1.3)):
        m.paint(lambda X, Y, Z, x=x, y=y, r=r: (np.hypot(X - x, Y - y) < r) & (Z < -16), HOLE)
    m.tube([(12, 22, -3), (21, 22, -8), (25, 20, -14)], [3.0, 2.6, 2.4], FUR, 1)  # the far arm, over the top of the cheese
    m.sphere((25, 19, -16), 2.9, PINK, 0)
    arm(m, [(1, 23, -10), (2, 13, -16), (13, 11, -20)], [3.6, 3.2, 2.7], FUR, pal("#2C3458"))  # the near one, elbow bent, under it
    m.sphere((15.5, 11.5, -21), 3.2, PINK, 0)
    for k in (-1, 0, 1):
        m.cone((16.5, 11.5 + 1.6 * k, -22), (20, 12.4 + 1.9 * k, -21), 1.1, 0.8, PINK, 0)
    return solid(m, pal, 10500)


def rabbit():
    """A sitting rabbit with tall pink-lined ears, holding a carrot."""
    pal = Pal()
    FUR, SHADE, PINK, INK_, CARROT, LEAF = pal("#CFC4BC"), pal("#9C98B4"), pal("#F07C98"), pal(INK), pal("#F06A08"), pal("#28A83C")
    m = Model("rabbit")
    m.ell((-4, 15, 0), (17, 15.5, 13), FUR, 3)
    m.ell((-10, 10, -9), (12, 10, 6), FUR, 1.2)
    m.paint(lambda X, Y, Z: (Z < -8) & (np.abs(np.hypot((X + 10) / 12, (Y - 10) / 10) - 0.98) < 0.055) & (Y > 5), SHADE)  # the haunch
    m.ell((9, 15, -3), (10, 13, 10), FUR, 3)
    m.ell((-3, 2, -13), (11, 3, 4.4), FUR, 1)
    m.sphere((-22, 13, 2), 5.6, FUR, 0.6)
    h = Frame(m, (14, 37, -5), (0.52, -0.04, -0.85))
    h.ell((0, 0, 0), (11, 10.5, 11.5), FUR, 2.5)
    h.ell((9, -4, 0), (4.6, 4.2, 6), FUR, 2)
    for sd, tip in ((-1, (-7, 37, -10)), (1, (-4, 35, 11))):
        a, b = np.array([-2, 8, 4.5 * sd]), np.array(tip, float)
        h.tube([a, (a + b) / 2 + np.array([-1, 0, 1.2 * sd]), b], [3.4, 4.8, 1.8], FUR, 1)

        def lining(f, u, s, a=a, b=b, sd=sd):
            t = np.clip((u - a[1]) / (b[1] - a[1]), 0, 1)
            mid = a[2] + (b[2] - a[2]) * t + 1.2 * sd * 4 * t * (1 - t)
            return (u > 13) & (u < 40) & (np.abs(s - mid) < 2.9 * np.sin(np.pi * np.clip(t * 0.95, 0, 1)) ** 0.6) & (f > -3.6 - 4.5 * t)
        h.paint(lining, PINK, 46)
        h.paint(lambda f, u, s, sd=sd: (f > 4) & (np.hypot(u + 4.2, s - 8.4 * sd) < 2.1), PINK)
    h.eyes(7.4, 2.0, 6.2, 3.5, FUR, INK_, pupil=1.15, look=(0.8, 0.05, 0.5), rim=False)
    h.paint(lambda f, u, s: (f > 11) & (np.abs(s) < 2.0 + 0.8 * (u + 2.2)) & (u < -1.2) & (u > -4.2), PINK, 16)
    h.paint(lambda f, u, s: (f > 10) & (np.abs(np.hypot(np.abs(s) - 1.8, u + 5.0) - 1.8) < 0.6) & (u < -5.2) & (np.abs(s) < 3.8), INK_, 16)
    top, tip = np.array([29.0, 20, -19]), np.array([10.0, -1, -19])  # the carrot, upright before its chest
    m.cone(top, tip, 4.6, 1.0, CARROT, 0)
    for d in ((6, 9, 0), (10, 5, -2), (9, 1, 1)):
        m.cone(top + np.array([0.5, 2, 0]), top + np.array(d), 1.5, 1.0, LEAF, 0.3)
    paws = ((20.0, 10.0, -23.5), (26.0, 13.5, -15.0))  # one before it, one behind
    arm(m, [(5, 23, -10), (5, 12, -17), paws[0]], [4.4, 4.0, 3.4], FUR, SHADE)  # its elbow bent
    m.tube([(15, 20, -4), (22, 13, -8), paws[1]], [4.0, 3.6, 3.4], FUR, 1.2)
    m.sphere(paws[0], 4.0, FUR, 0.8)
    x, y, z = paws[0]
    axis = lambda X, Y: np.abs((X - tip[0]) * 0.742 - (Y - tip[1]) * 0.671)  # (how far from the carrot's middle)
    along = lambda X, Y: (X - tip[0]) * 0.671 + (Y - tip[1]) * 0.742
    beside = lambda X, Y: np.hypot(X - x, Y - y)
    m.paint(lambda X, Y, Z: (Z < -20) & (axis(X, Y) < 3) & (along(X, Y) > 2) & (along(X, Y) < 25) & (beside(X, Y) > 5.5) & (along(X, Y) > 15) & (along(X, Y) % 5 < 1.0), pal("#A83C04"))
    m.paint(lambda X, Y, Z: (Z < z - 1.5) & (X > x - 0.5) & (beside(X, Y) < 4.4) & (np.abs(np.abs(Y - y) - 1.3) < 0.5), SHADE)  # its toes
    return solid(m, pal, 9500)


def ox():
    """A sturdy ox: wide horns, a pale muzzle with a gold ring, a woolly forelock and dark hooves."""
    pal = Pal()
    HIDE, DARK, CREAM, MUZZLE, INK_, GOLD = pal("#8A4016"), pal("#4C2410"), pal("#D8C49C"), pal("#E09A88"), pal(INK), pal("#FFB818")
    m = Model("ox")
    m.tube([(-34, 36, 0), (-16, 36, 0), (6, 38, 0), (24, 42, 0)], [14, 15.5, 16.5, 15], HIDE, 3)
    m.ell((17, 52, 0), (13, 8, 9), HIDE, 4)
    leg(m, [(18, 28, -8), (20, 15, -9), (19, 6, -9)], [8, 5.4, 4.8], HIDE, hoof=DARK)
    leg(m, [(24, 28, 8), (31, 16, 8), (30, 7, 8)], [8, 5.2, 4.6], HIDE, hoof=DARK)
    leg(m, [(-32, 28, -8), (-28, 17, -9), (-33, 6, -9)], [9.5, 5.6, 4.8], HIDE, hoof=DARK)
    leg(m, [(-36, 28, 8), (-43, 17, 8), (-46, 7, 8)], [9, 5.2, 4.6], HIDE, hoof=DARK)
    m.paint(lambda X, Y, Z: ((X + 6) / 19) ** 2 + ((Y - 20.5) / 6) ** 2 < 1, CREAM)
    m.paint(lambda X, Y, Z: (Y < 12) & (Y > 4.5), CREAM)
    m.tube([(-47, 42, 0), (-54, 34, -1), (-54, 20, -2)], [2.2, 1.8, 1.8], HIDE, 1)
    m.ell((-54, 15, -2), (3.2, 6, 3.2), CREAM, 1)
    m.tube([(26, 44, -1), (38, 46, -4)], [13, 10], HIDE, 3)
    h = Frame(m, (45, 45, -9), (0.55, -0.22, -0.80))
    h.ell((0, 0, 0), (13, 10.5, 10.5), HIDE, 3)
    h.ell((11.5, -4, 0), (7, 7, 8.6), MUZZLE, 1.5)
    for sd in (-1, 1):
        h.tube([(-3, 8, 6 * sd), (-2, 11, 16 * sd), (1, 19, 22 * sd), (3, 29, 19 * sd)], [4.2, 3.7, 2.7, 0.9], CREAM, 0.5)
        h.paint(lambda f, u, s: (u > 23) & (np.abs(s) > 15), GOLD, 50)
        h.tube([(-4, 4, 9 * sd), (-5, 3, 15 * sd), (-5, 0, 20 * sd)], [2.6, 3.8, 1.4], HIDE, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > 13) & (np.hypot(u + 2.4, s - 4 * sd) < 1.7), INK_)
    h.eyes(7.4, 3.4, 7.0, 3.5, CREAM, INK_, rim=False, pupil=1.15, look=(0.82, 0.02, 0.5))
    h.paint(lambda f, u, s: (f > 13) & (np.abs(u + 7.4 - 0.05 * s * s) < 0.6) & (np.abs(s) < 5.4), INK_)
    for k, (f, s) in enumerate(((2, 0), (0, -3.4), (0, 3.4), (5, -1.8), (5, 1.8), (-3, 0))):
        h.ell((f, 10, s), (3.4, 3.0, 3.0), DARK, 0.6)
    ring = [(18.6 + 1.6 * math.sin(a), -5.6 - 3.4 + 3.6 * math.cos(a), 3.6 * math.sin(a)) for a in np.linspace(0.4, 2 * math.pi - 0.4, 14)]
    h.tube(ring, [0.95, 0.95], GOLD, 0, 2)
    return deep(solid(m, pal, 10000))


def horse():
    """A galloping chestnut horse, its cream mane and tail streaming."""
    pal = Pal()
    COAT, MANE, INK_, DARK, GOLD = pal("#A84A10"), pal("#E4C88C"), pal(INK), pal("#5C2408"), pal("#F0A828")
    m = Model("horse")
    m.tube([(-30, 41, 0), (-12, 41, 0), (8, 42, 0), (21, 46, 0)], [11.5, 11.5, 12.5, 11], COAT, 3)
    m.tube([(20, 48, 0), (31, 60, -1), (40, 71, -3)], [10, 7.4, 6], COAT, 3)
    leg(m, [(18, 38, -6), (33, 31, -7), (38, 18, -7), (30, 11, -7)], [7, 4.4, 3.0, 2.9], COAT, hoof=GOLD)
    leg(m, [(20, 39, 6), (38, 39, 6), (54, 35, 6), (62, 28, 6)], [7, 4.4, 3.0, 2.9], COAT, hoof=GOLD)
    leg(m, [(-28, 35, -6), (-35, 23, -7), (-51, 20, -7), (-60, 10, -7)], [9, 5.2, 3.2, 2.9], COAT, hoof=GOLD)
    leg(m, [(-28, 36, 6), (-41, 30, 6), (-58, 32, 6), (-68, 26, 6)], [9, 5.0, 3.2, 2.9], COAT, hoof=GOLD)
    m.paint(lambda X, Y, Z: ((Y < 15.5) | ((X > 53) & (Y < 34)) | ((X < -57) & (Y < 33))) & (Y > 8), MANE)
    for k in range(7):  # tail
        a = k / 6
        m.tube([(-40, 47, (a - 0.5) * 3), (-54, 54 - 3 * a, (a - 0.5) * 6), (-70, 52 - 13 * a, (a - 0.5) * 9), (-84 + 5 * a, 58 - 27 * a, (a - 0.5) * 12)], [2.6, 3.2, 2.7, 0.8], MANE if k % 3 else GOLD, 0.8)
    for k in range(10):  # mane
        a = k / 9
        x, y = 22 + 20 * a, 58 + 20 * a
        m.tube([(x, y, -1), (x - 8, y + 3.5, -4 + 4 * (k % 2)), (x - 18, y + 1 - 2 * (k % 3), -5 + 8 * (k % 2))], [3.0, 2.7, 0.8], MANE if k % 3 else GOLD, 0.8)
    h = Frame(m, (45, 74, -5), (0.70, -0.42, -0.58))
    h.ell((0, 0, 0), (8.4, 8, 6.8), COAT, 2.5)
    h.cone((4, -1.5, 0), (18, -3.5, 0), 6.4, 4.4, COAT, 2)
    for sd in (-1, 1):
        h.cone((-4, 6, 3.6 * sd), (-5, 15, 5 * sd), 2.6, 0.7, COAT, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > 17) & (np.hypot(u + 2.0, s - 2.8 * sd) < 1.25), INK_)
    h.paint(lambda f, u, s: (u > 0.2 - 0.18 * f) & (f > 3) & (np.abs(s) < 2.3), MANE)
    h.eyes(4.4, 2.4, 4.9, 3.4, MANE, INK_, pupil=1.2, look=(0.6, 0.1, 0.8), rim=False)
    h.paint(lambda f, u, s: (f > 13) & (np.abs(u + 5.4) < 0.55), INK_)
    h.tube([(2, 8, 0), (7, 7, -1.5), (10, 3, -2.4)], [2.6, 2.2, 0.8], MANE, 0.5)
    return deep(solid(m, pal, 10000))


def goat():
    """A billy goat: ridged horns sweeping back, a beard, a russet saddle, and a bell on a red collar."""
    pal = Pal()
    FUR, RUSSET, HORN, RIDGE, INK_, GOLD, RED, PINK = (pal("#C8C0B4"), pal("#A04C18"), pal("#D89830"), pal("#8A5010"), pal(INK), pal("#FFC020"),
                                                       pal("#D82018"), pal("#E08878"))
    m = Model("goat")
    m.tube([(-27, 36, 0), (-9, 36, 0), (12, 37, 0), (21, 41, 0)], [11.5, 12.5, 12.5, 10], FUR, 3)
    for k in range(12):  # shaggy underside
        m.cone((-24 + 4 * k, 28, -6 if k % 2 else 5), (-25 + 4 * k, 20.5 - (k % 3), -7 if k % 2 else 6), 3.2, 0.7, FUR, 1.5)
    leg(m, [(17, 30, -6), (19, 17, -7), (18, 6, -7)], [6, 3.9, 3.3], FUR, hoof=RIDGE)
    leg(m, [(20, 30, 6), (29, 19, 6), (31, 8, 6)], [6, 3.7, 3.2], FUR, hoof=RIDGE)
    leg(m, [(-27, 30, -6), (-23, 18, -7), (-29, 6, -7)], [7.5, 4.2, 3.3], FUR, hoof=RIDGE)
    leg(m, [(-29, 30, 6), (-34, 18, 6), (-41, 7, 6)], [7.5, 4.0, 3.2], FUR, hoof=RIDGE)
    m.cone((-38, 42, 0), (-46, 51, 0), 3.4, 1.4, FUR, 1.5)
    m.tube([(18, 43, 0), (27, 53, -2), (33, 60, -4)], [10, 8, 7], FUR, 2.5)
    m.paint(lambda X, Y, Z: ((X + 8) / 19) ** 2 + ((Y - 48) / 11.5) ** 2 < 1, RUSSET)
    h = Frame(m, (38, 63, -7), (0.55, -0.26, -0.79))
    h.ell((0, 0, 0), (10.5, 8.4, 8), FUR, 2.5)
    h.ell((9.5, -3, 0), (6.5, 5.2, 5.6), FUR, 2.5)
    h.paint(lambda f, u, s: (np.abs(s) > 2.2) & (f < 8.5) & (u > -4 + 0.4 * f), RUSSET, 15)
    for sd in (-1, 1):
        horn = [(-2, 7, 3.4 * sd), (-6, 18, 5.5 * sd), (-16, 24, 9 * sd), (-25, 18, 13 * sd), (-25, 9, 15 * sd)]
        h.tube(horn, [3.6, 3.3, 2.8, 2.0, 0.9], HORN, 0.3)
        h.paint(lambda f, u, s: (u > 9.5) & (f < 3) & (np.sin((u - 0.95 * f) * 1.05) > 0.62), RIDGE, 44)
        h.tube([(-4, 3, 7 * sd), (-5, 2.5, 13 * sd), (-5, -1, 19 * sd)], [2.3, 3.2, 1.0], FUR, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > 14) & (np.hypot(u + 1.4, s - 2.5 * sd) < 1.2), INK_)
    h.eyes(5.4, 2.6, 5.8, 3.4, GOLD, INK_, rim=False, pupil=1.15, look=(0.75, 0.02, 0.6))
    h.paint(lambda f, u, s: (f > 14.6) & (np.abs(s) < 1.6) & (np.abs(u + 1.2) < 1.2), PINK)
    h.paint(lambda f, u, s: (f > 11) & (np.abs(u + 5.0 - 0.04 * s * s) < 0.55), INK_)
    for k in (-1, 0, 1):
        h.tube([(9, -7, 1.6 * k), (8.5, -14, 1.8 * k), (6, -21 + 2 * abs(k), 1.2 * k)], [2.6, 2.0, 0.5], FUR, 0.8)
    c = np.array([24.5, 50, -1.5])
    ax = unit((0.62, 0.76, -0.1))
    e1 = unit(np.cross(ax, (0, 0, 1)))
    e2 = np.cross(ax, e1)
    m.tube([c + 9.2 * (math.cos(a) * e1 + math.sin(a) * e2) for a in np.linspace(0, 2 * math.pi, 22)], [1.9, 1.9], RED, 0, 2)
    m.sphere(c + 9.2 * e1 * (1 if e1[1] < 0 else -1) + np.array([1, -4, -5]), 3.6, GOLD, 0)
    return deep(solid(m, pal, 9000))


def monkey():
    """A sitting monkey, face to the viewer, hugging a peach, its tail curled beside it."""
    pal = Pal()
    FUR, SKIN, INK_, WHITE, PEACH, LEAF, BLUSH = pal("#94480F"), pal("#E8A070"), pal(INK), pal("#E8E0D4"), pal("#F05878"), pal("#28A83C"), pal("#F8A050")
    m = Model("monkey")
    m.ell((0, 17, 0), (14.5, 18, 12.5), FUR, 3)
    m.paint(lambda X, Y, Z: (Z < -5) & (Z > -13.4) & ((X / 9.5) ** 2 + ((Y - 17) / 13) ** 2 < 1), SKIN)
    m.tube([(9, 3, 6), (24, 1, 6), (35, 10, 5), (35, 25, 4), (26, 29, 3), (23, 22, 3)], [3.4, 3.2, 3.0, 2.8, 2.5, 2.0], FUR, 1.5)
    for sd in (-1, 1):
        m.tube([(9 * sd, 7, -3), (21 * sd, 13, -10), (17 * sd, 2, -14)], [7, 5.6, 4.2], FUR, 1.5)
        m.ell((17.5 * sd, 1.0, -18), (4.6, 3.0, 7), SKIN, 1)
        m.tube([(13 * sd, 29, -2), (21 * sd, 18, -9), (9 * sd, 17, -17)], [5, 4.3, 3.6], FUR, 1.2)
        m.sphere((7.6 * sd, 17, -19.5), 3.7, SKIN, 0.8)
    m.sphere((0, 18, -20), 7.4, PEACH, 0)
    m.paint(lambda X, Y, Z: (Z < -22) & (np.abs(X - 1.4 + 0.06 * (Y - 18) ** 2) < 0.7) & (np.abs(Y - 18) < 6.6), pal("#B82048"))
    m.paint(lambda X, Y, Z: (Z < -22) & ((X + 3.2) ** 2 + (Y - 20) ** 2 < 7), BLUSH)
    m.ell((4, 26, -21), (4.4, 1.9, 1.6), LEAF, 0)
    h = Frame(m, (0, 45, -3), (0.10, -0.03, -1.0))
    h.ell((0, 1, 0), (12.5, 13.5, 14.5), FUR, 2.5)
    for sd in (-1, 1):
        h.ell((0, 1, 15 * sd), (2.8, 6.4, 5.6), FUR, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > 0.4) & (np.hypot(u - 1, (s - 15.6 * sd) * 1.1) < 4.2) & (s * sd > 11), SKIN)
        h.cone((2, 13, 1.5 * sd), (0, 18.5, 4 * sd), 2.4, 0.7, FUR, 1)
    h.ell((8.5, -6, 0), (6.5, 6.0, 8.6), SKIN, 2)
    face = lambda u, s: (np.hypot(u - 3.2, np.abs(s) - 4.8) < 6.7) | ((u + 5.5) ** 2 / 58 + s ** 2 / 92 < 1)
    h.paint(lambda f, u, s: (f > 1.5) & face(u, s), SKIN)
    h.eyes(9.6, 3.2, 5.2, 3.3, WHITE, INK_, pupil=0.72, look=(1, 0.0, 0.0), rim=False, clear="both")
    for sd in (-1, 1):
        h.paint(lambda f, u, s, sd=sd: (f > 12) & (np.hypot(u + 2.8, s - 1.6 * sd) < 0.95), INK_)
        h.paint(lambda f, u, s, sd=sd: (f > 5) & (np.hypot(u + 4.6, s - 8.0 * sd) < 1.9), PEACH)
    h.paint(lambda f, u, s: (f > 8) & (np.abs(u + 9.0 - 0.10 * s * s) < 0.75) & (np.abs(s) < 5.4), INK_)
    return solid(m, pal, 14000)


def dragon():
    """An eastern dragon flying after its pearl: a winding scaled body with a gold belly, a red mane and spines, antlers,
    whiskers and clawed feet."""
    pal = Pal()
    SCALE, EDGE, GOLD, RED, INK_, WHITE, HORN, PEARL, EYE = (pal("#0C9040"), pal("#045024"), pal("#F0B020"), pal("#E42810"), pal(INK), pal("#E8E4D8"),
                                                             pal("#D89028"), pal("#58D8FF"), pal("#FFE020"))
    m = Model("dragon")
    path = [(-92, 40, 0), (-78, 24, 0), (-58, 14, 5), (-38, 26, 8), (-20, 44, 2), (0, 42, -7), (14, 22, -8), (32, 12, 0), (48, 24, 2), (54, 42, -3)]
    pts, rad = m.tube(path, [1.6, 4.5, 7.4, 8.8, 9.4, 9.8, 9.6, 9.2, 8.2, 7.2], SCALE, 1.5)
    ways = [unit(np.gradient(np.array(pts), axis=0)[i]) for i in range(len(pts))]
    P, R, W = np.array(pts), np.array(rad), np.array(ways)
    N = np.stack([-W[:, 1], W[:, 0], np.zeros(len(W))], axis=1)  # which way is up along it
    N = N / np.linalg.norm(N, axis=1, keepdims=True)

    def along(X, Y, Z):  # nearest place on the path, and how far up its back
        best, k = np.full(X.shape, 1e9), np.zeros(X.shape, int)
        for i in range(len(P)):
            d = (X - P[i, 0]) ** 2 + (Y - P[i, 1]) ** 2 + (Z - P[i, 2]) ** 2
            k, best = np.where(d < best, i, k), np.minimum(d, best)
        d = np.stack([X, Y, Z], -1) - P[k]
        return k, np.sqrt(best) / R[k], np.einsum("...i,...i", d, N[k]) / R[k], np.einsum("...i,...i", d, W[k])
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

    def skin(X, Y, Z):
        k, far, up, on = along(X, Y, Z)
        a = lengths[k] + on
        belly = up < -0.42
        c = np.where(arcs(a + 40, np.arcsin(np.clip(up, -1, 1)) * 9 + 40, 4.6, 0.14), EDGE, SCALE)
        return np.where(belly, np.where(np.abs(a % 4.4 - 2.2) < 0.55, HORN, GOLD), c), far
    for c in (EDGE, GOLD, HORN):
        m.paint(lambda X, Y, Z, c=c: (skin(X, Y, Z)[0] == c) & (skin(X, Y, Z)[1] < 1.12) & (X < 52), c)
    for i in range(4, len(P) - 3, 2):  # spines
        top = P[i] + N[i] * R[i] * 0.85
        m.cone(top, top + N[i] * (3.5 + 0.62 * R[i]) - W[i] * 4, 1.9, 0.5, RED, 0.3)
    for a in (-0.7, 0, 0.7):  # tail tuft
        m.tube([P[0], P[0] + np.array([-7, 7 + 5 * a, 0]), P[0] + np.array([-15 + 3 * abs(a), 12 + 13 * a, 0])], [2.2, 2.6, 0.6], RED, 0.8)
    for i, sd, reach in ((17, -1, (-6, -15)), (19, 1, (9, -14)), (40, -1, (12, -13)), (42, 1, (-3, -16))):  # legs
        hip = P[i] - N[i] * R[i] * 0.3 + np.array([0, 0, 7 * sd])
        knee = hip + np.array([reach[0], reach[1] * 0.55, 4 * sd])
        foot = knee + np.array([reach[0] * 0.2 + 6, reach[1] * 0.55, 0])
        m.tube([hip, knee, foot], [5.4, 3.6, 2.8], SCALE, 1.2)
        for d in ((6.5, -1.5, -2.6), (7, -3.5, 0), (6.5, -1.5, 2.6), (-4, -3, 0)):
            m.cone(foot, foot + np.array(d), 1.7, 0.6, GOLD, 0.2)
    h = Frame(m, (60, 53, -6), (0.78, -0.02, -0.62))
    h.ell((0, 0, 0), (11, 9, 9.5), SCALE, 2.5)
    h.ell((13, 0.5, 0), (10, 5.0, 7), SCALE, 2)
    h.ell((9.5, -9, 0), (10, 2.6, 5.6), SCALE, 1.2)
    h.paint(lambda f, u, s: (f > 2) & (u < -3.0) & (u > -7.4) & (np.abs(s) < 6.2), RED)
    h.paint(lambda f, u, s: (f > 0) & (u < -9.4), GOLD, 24)
    for sd in (-1, 1):
        for f in (6, 10, 14, 18):
            h.cone((f, -3.2, (5.8 - 0.14 * max(0, f - 10)) * sd), (f, -7.0 if f != 18 else -8.2, 5.0 * sd), 1.15, 0.5, WHITE, 0)
        h.ell((20.5, 4.2, 3.4 * sd), (2.8, 2.6, 2.4), SCALE, 0.8)
        h.paint(lambda f, u, s, sd=sd: (f > 21) & (np.hypot(u - 4.4, s - 3.4 * sd) < 1.1), INK_, 30)
        h.tube([(-3, 7, 4 * sd), (-10, 17, 6 * sd), (-19, 25, 7 * sd), (-22, 33, 7 * sd)], [2.6, 2.2, 1.7, 0.8], HORN, 0.4)
        h.tube([(-11, 18, 6 * sd), (-9, 26, 9 * sd), (-10, 31, 10 * sd)], [1.8, 1.4, 0.7], HORN, 0.4)
        h.tube([(19, 0, 6 * sd), (30, 7, 11 * sd), (37, -2, 14 * sd), (32, -13, 15 * sd)], [1.3, 1.1, 0.9, 0.7], GOLD, 0.2)
        for k in range(6):
            a = -0.9 + 0.36 * k
            h.tube([(-6, 1 + 4 * a, 7 * sd), (-15, 6 * a + 2, 10 * sd), (-25 + 2 * abs(k - 2), 13 * a, 10 * sd)], [3.0, 2.6, 0.7], RED, 0.6)
        h.ell((7, 8.4, 5.2 * sd), (5, 1.7, 2.4), RED, 0.3)
    h.tube([(6, -11, 0), (3, -19, 0), (7, -26, 0)], [2.8, 2.2, 0.6], RED, 0.6)
    h.eyes(7.6, 4.8, 5.6, 4.0, WHITE, INK_, EYE, pupil=0.50, look=(0.70, 0.02, 0.62))
    m.sphere((96, 40, -14), 6.2, PEARL, 0)
    m.paint(lambda X, Y, Z: (X > 88) & (X < 95) & (Y > 40) & (np.hypot(X - 94, Y - 43) < 2.2), WHITE)
    for a in (0.9, 1.6, 2.3):
        m.cone((96 + 6 * math.cos(a), 40 + 6 * math.sin(a), -14), (96 + 13 * math.cos(a + 0.25), 40 + 14 * math.sin(a + 0.1), -14), 2.2, 0.5, GOLD, 0.4)
    return solid(m, pal, 27000)


# ------------------------------------------------------------------------------------------------ creatures
def koi():
    """A nishikigoi: white with vermilion patches, gauzy fins and barbels, its body in a gentle bend."""
    pal = Pal()
    WHITE, RED, INK_, EDGE, FIN = pal("#D8D0C8"), pal("#E43008"), pal(INK), pal("#A89CA0"), pal("#F09070")
    m = Model("koi")
    m.tube([(-38, 3, 3), (-24, 0, 0), (-4, 0, -2), (15, 1, -1), (28, 1, 1), (36, 0, 2)], [3.6, 7.6, 11.4, 11.6, 9.0, 5.4], WHITE, 2)

    def rays(length, n, half, tip=WHITE):
        def pick(a, b):
            f, th = np.hypot(a, b) / length, np.arctan2(b, a) / half
            base = np.where(f < 0.36, RED, np.where(f < 0.62, FIN, tip))
            return np.where((np.abs(np.sin(th * n * math.pi / 2)) < 0.22) & (f > 0.2), np.where(f < 0.6, RED, EDGE), base)
        return pick
    for up, L in ((0.50, 29), (-0.46, 31)):
        sheet(m, (-38, 3, 3), (-math.cos(up), math.sin(up), 0.1), (math.sin(up), math.cos(up), 0), fan(L, 0.42, ripple=0.03, waves=4),
              rays(L, 6, 0.42), 0.9, bend=lambda a, b: 1.4 * np.sin(b * 0.4) * np.clip(a / 25, 0, 1), reach=40)
    sheet(m, (2, 8, -1), (-0.62, 0.78, 0), (-0.78, -0.62, 0), fan(15, 0.85, ripple=0.03, waves=5), rays(15, 9, 0.85), 0.8, reach=22)
    for sd in (-1, 1):
        sheet(m, (18, -5, 8 * sd), (-0.55, -0.55, 0.62 * sd), (0.5, -0.85, 0), fan(16, 0.60, ripple=0.03, waves=4), rays(16, 6, 0.60), 0.8, reach=22)
        sheet(m, (-8, -9, 4 * sd), (-0.75, -0.62, 0.2 * sd), (0.62, -0.75, 0), fan(11, 0.45), rays(11, 5, 0.45), 0.8, reach=16)
        m.tube([(37, -2.5, 2 + 3 * sd), (42, -4, 2 + 5 * sd), (43, -8, 2 + 6 * sd)], [0.9, 0.8, 0.6], FIN, 0)
    body = lambda X, Y, Z: (X > -36) & (np.abs(Y) < 12.4) & (np.abs(Z + 1) < 12.6)
    m.paint(lambda X, Y, Z: body(X, Y, Z) & (X < 17) & (X > -30) & arcs(X + 60, Y + 60, 4.2, 0.13), EDGE)
    for x, y, z, r in ((26, 8, 0, 10), (4, 7, -5, 11.5), (-19, 4, -3, 8.5), (-2, -9, -8, 5), (-33, 3, 0, 5)):
        m.paint(lambda X, Y, Z, x=x, y=y, z=z, r=r: body(X, Y, Z) & ((X - x) ** 2 + (Y - y) ** 2 + 0.35 * (Z - z) ** 2 < (r + np.sin(X * 0.7 + Y)) ** 2), RED)
    m.paint(lambda X, Y, Z: body(X, Y, Z) & (np.abs(np.hypot(X - 29, Y) - 9.6) < 0.7) & (X < 24), EDGE)
    m.paint(lambda X, Y, Z: (X > 38.5) & (np.abs(Y + 0.6) < 0.7), INK_)
    h = Frame(m, (29, 1, 1), (1, 0, 0.08))
    h.eyes(2.5, 2.6, 6.4, 3.4, WHITE, INK_, pupil=1.0, look=(0.35, 0.05, 0.93), rim=False)
    return solid(m, pal, 21000)


def butterfly():
    """A monarch with its wings spread to the viewer: amber cells between black veins, white dots along the dark rims."""
    pal = Pal()
    AMBER, FLAME, DARK, WHITE, BODY = pal("#FF9C10"), pal("#E85004"), pal("#261010"), pal("#E8E4DC"), pal("#6A3010")
    m = Model("butterfly")
    fore = smooth([(1, 4), (7, 20), (24, 41), (45, 50), (55, 45), (50, 27), (37, 11), (18, 2), (2, 0)])
    hind = smooth([(1, 2), (14, 3), (34, 6), (43, -5), (42, -21), (30, -36), (18, -33), (8, -17), (1, -6)])
    ends = {0: [(16, 31), (30, 46), (45, 50), (54, 42), (50, 27), (40, 14), (24, 4)], 1: [(36, 5), (44, -8), (41, -22), (31, -35), (20, -34), (10, -20)]}
    for k, line in enumerate((fore, hind)):
        inside = poly(line)

        def colour(a, b, k=k, inside=inside):
            d = -inside(a, b)
            vein = np.zeros(np.shape(a), bool)
            for e in ends[k]:
                e = np.array(e, float)
                t = np.clip((a * e[0] + b * e[1]) / (e @ e), 0, 1)
                vein |= np.hypot(a - t * e[0], b - t * e[1]) < 0.55 + 0.35 * t
            rim = d < 4.6
            ang = np.arctan2(b, a) * 26 + np.hypot(a, b) * 0.35
            dots = (d > 1.3) & (d < 3.6) & (np.sin(ang) > 0.45)
            c = np.where(np.hypot(a, b) < 30, AMBER, FLAME)
            return np.where(dots, WHITE, np.where(rim | vein, DARK, c))
        for sd in (-1, 1):
            sheet(m, (1.5 * sd, 2, 0.5 * k), (sd, 0, -0.30), (0, 1, 0), inside, colour, 0.75, bend=lambda a, b, sd=sd: sd * 0.0022 * a * a, blend=0, reach=62)
    m.tube([(0, 12, -1), (0, 2, -1), (0, -12, -1), (0, -24, 0)], [3.0, 3.6, 2.6, 1.2], BODY, 0.5)
    m.paint(lambda X, Y, Z: (np.abs(X) < 3.4) & (Z < 1) & (Y < 1) & (np.sin(Y * 1.5) > 0.5), AMBER)
    m.sphere((0, 15.5, -1.5), 3.3, BODY, 0.3)
    for sd in (-1, 1):
        m.sphere((2.0 * sd, 16.4, -3.4), 1.5, WHITE, 0)
        m.tube([(1 * sd, 18, -1), (6 * sd, 28, -3), (13 * sd, 35, -4)], [0.8, 0.7, 0.7], BODY, 0)
        m.sphere((13.5 * sd, 35.6, -4), 1.6, AMBER, 0)
    hexes, I, J, K, col, tone = solid(m, pal, 17000)
    tone[np.abs(I - np.median(I)) > 5] = 1  # (its thin wings would be lit in stripes, one for each step of the grid)
    return hexes, I, J, K, col, tone


def crane():
    """A folded paper crane: a red and gold wing before a white one, sharp folds, neck and tail stretched out."""
    def draw(p, pal):
        RED, DEEP, GOLD, WHITE, SHADE = pal("#E01C28"), pal("#980C1C"), pal("#FFC030"), pal("#DCD4C8"), pal("#8C98C4")
        front, back, keel = (17, 5, 0), (-17, 5, 0), (0, -17, 0)
        near, far = (0, 4, -9), (0, 4, 9)
        p.tri(front, (0, 8, 7), (24, 62, 26), WHITE, GOLD)  # far wing
        p.tri((0, 8, 7), back, (24, 62, 26), SHADE, GOLD)
        for z, a, b in ((far, SHADE, WHITE), (near, RED, DEEP)):  # body
            p.tri(front, z, keel, a, GOLD)
            p.tri(z, back, keel, b, GOLD)
        head, tail = (46, 37, 0), (-47, 41, 0)
        for z, c in ((3.4, SHADE), (-3.4, RED)):  # neck and tail: narrow folded spikes
            p.tri((18, 5, 0), (6, -8, z), head, c, GOLD)
            p.tri((-18, 5, 0), (-6, -8, z), tail, c if z > 0 else DEEP, GOLD)
        p.tri(head, (41, 31, -1.5), (60, 27, 0), GOLD, GOLD)  # beak
        p.tri(head, (41, 31, 1.5), (60, 27, 0), GOLD, GOLD)
        w = np.array((-24, 51, -34), float)  # near wing, a fold down its middle, waves of gold on it
        p.tri(front, (0, 6, -8), w, RED, GOLD)
        p.tri((0, 6, -8), back, w, DEEP, GOLD)
        for t in (0.28, 0.46, 0.64):
            a, c, b = (np.array(q, float) * (1 - t) + w * t + np.array([0, 0, -0.8]) for q in (front, (0, 6, -8), back))
            p.line(a, c, GOLD, 0.5)
            p.line(c, b, GOLD, 0.5)
    return points_at(draw, 17000, 0.7)


def swan():
    """A swan with its wings arched over its back, row over row of curved feathers: a black mask and an orange beak on an S-curved neck."""
    pal = Pal()
    WHITE, SOFT, BEAK, INK_ = pal("#B0ACA8"), pal("#84858C"), pal("#F07808"), pal(INK)
    m = Model("swan")
    m.tube([(-24, 5, 0), (-10, 0, 0), (8, 0, 0), (18, 4, 0)], [5, 11, 11, 7], WHITE, 3)
    m.cone((-24, 5, 0), (-37, 14, 0), 5, 1.2, WHITE, 2)
    m.tube([(16, 5, -1), (28, 15, -2), (25, 30, -3), (27, 43, -4), (35, 48, -5)], [6.5, 4.6, 3.6, 3.2, 3.4], WHITE, 2)
    h = Frame(m, (36, 48, -6), (0.86, -0.22, -0.46))
    h.ell((0, 0, 0), (5.6, 4.6, 4.4), WHITE, 1.5)
    h.cone((5, -0.6, 0), (14.5, -2.4, 0), 2.9, 1.5, BEAK, 0.4)
    h.paint(lambda f, u, s: (f > 2.6) & (f < 6.6 + 0.5 * u) & (np.abs(u) < 3.2), INK_, 14)
    h.ell((6.0, 2.4, 0), (2.0, 1.6, 1.7), INK_, 0.2)
    h.eyes(1.2, 1.3, 3.0, 2.0, WHITE, INK_, pupil=1.1, look=(0.4, 0.1, 0.9), rim=False)

    # The wings, arched over its back: a bone, and three rows of feathers hanging from it, each one a curved, tapering plume of its
    # own that lies over the next row (one sheet for the whole wing catches the light all alike: a board)
    for sd, ahead, lift in ((1, 11, 11), (-1, 0, 0)):
        bone = [np.array(q, float) for q in ((9, 6, 8), (8, 21, 14), (2, 35, 18), (-9, 45, 18), (-20, 49, 15))]
        bone = [np.array([q[0] + ahead * k / 4, q[1] + lift * k / 4, q[2] * sd]) for k, q in enumerate(bone)]

        def on(t):
            k = min(3, int(t * 4))
            return bone[k] + (bone[k + 1] - bone[k]) * (t * 4 - k)
        for count, shortest, longest, thick, out, color in ((12, 20, 31, 3.0, 0.0, SOFT), (10, 13, 19, 2.7, 2.6, WHITE), (9, 7, 10, 2.5, 4.4, WHITE)):
            for k in range(count):
                t = 0.10 + 0.90 * k / (count - 1)
                L = shortest + (longest - shortest) * t ** 1.2
                a = math.radians(236 - 88 * t)  # from down along the body to back and up at the wing's end
                way, base = np.array([math.cos(a), math.sin(a), 0]), on(t) + np.array([0, 0, out * sd])
                curl = np.array([-0.10 * L, 0.16 * L, 0]) * t
                pts = [base, base + way * L * 0.38 + np.array([0, 0, 0.10 * L * sd]), base + way * L * 0.74 + curl * 0.4 + np.array([0, 0, 0.09 * L * sd]),
                       base + way * L + curl + np.array([0, 0, -0.02 * L * sd])]
                m.tube(pts, [thick * 0.8, thick * 1.1, thick, 0.8], color, 0.3)
        m.tube(bone, [4.6, 4.4, 4.0, 3.6, 2.6], WHITE, 1.2)
    return solid(m, pal, 24000)


def dolphins():
    """Two dolphins leaping one after the other, dark backs and pale bellies, eyes and a smile, over a curling line of sea."""
    pal = Pal()
    BODY, BACK, BELLY, SPRAY, FOAM, INK_ = pal("#2E70D0"), pal("#163C94"), pal("#C0D0E8"), pal("#30B0F0"), pal("#D8E4F0"), pal(INK)
    m = Model("dolphins")

    def dolphin(cx, cy, cz, R, big):
        ang = np.radians(np.linspace(20, 152, 9))
        at = lambda a, r=R: np.array([cx + r * math.cos(a), cy + r * math.sin(a), cz])
        k = big
        m.tube([at(a) for a in ang], [2.2 * k, 5.6 * k, 7.2 * k, 7.8 * k, 7.6 * k, 6.6 * k, 5.0 * k, 3.2 * k, 1.9 * k], BODY, 1.5)
        nose = ang[0]
        m.cone(at(nose + 0.05), at(nose - 0.17), 2.6 * k, 1.5 * k, BODY, 1.5)  # beak
        out, on = (lambda a: np.array([math.cos(a), math.sin(a), 0])), (lambda a: np.array([math.sin(a), -math.cos(a), 0]))
        a = ang[4] + 0.1
        fin = poly([(-6, -3), (6, -3), (-3, 11), (-8, 12)])
        sheet(m, at(a, R + 6.0 * k), on(a), out(a), lambda p, q: fin(p / k, q / k) * k, BACK, 1.2, blend=1, reach=16 * k)
        for sd in (-1, 1):
            a = ang[2] + 0.12
            m.cone(at(a, R - 3 * k) + np.array([0, 0, 5 * k * sd]), at(a + 0.22, R - 12 * k) + np.array([0, 0, 12 * k * sd]), 2.8 * k, 0.8, BACK, 0.8)
            e = at(ang[1] + 0.05, R - 0.4 * k)
            m.paint(lambda X, Y, Z, e=e, sd=sd: ((Z - cz) * sd > 0) & (np.hypot(X - e[0], Y - e[1]) < 2.2 * k), BELLY)
            m.paint(lambda X, Y, Z, e=e, sd=sd: ((Z - cz) * sd > 0) & (np.hypot(X - e[0], Y - e[1]) < 1.5 * k), INK_)
        t = ang[-1]
        for sd in (-1, 1):  # flukes, turned to be seen
            lobe = poly([(-2, 0), (4, -3), (13, 2), (15, 7), (7, 6), (0, 5)])
            sheet(m, at(t + 0.03), out(t) * 0.75 * sd + np.array([0, 0, -0.65 * sd]), -on(t), lambda p, q: lobe(p / k, q / k) * k, BACK, 1.1, blend=1, reach=18 * k)
        polar = lambda X, Y: (np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx))
        near = lambda X, Y, Z: (np.abs(Z - cz) < 9 * k) & (np.abs(polar(X, Y)[0] - R) < 9 * k) & (polar(X, Y)[1] > nose - 0.3) & (polar(X, Y)[1] < t)
        m.paint(lambda X, Y, Z: near(X, Y, Z) & (polar(X, Y)[0] < R - 2.4 * k), BELLY)
        m.paint(lambda X, Y, Z: near(X, Y, Z) & (polar(X, Y)[0] > R + 4.0 * k), BACK)
        m.paint(lambda X, Y, Z: near(X, Y, Z) & (np.abs(polar(X, Y)[0] - R + 2.4 * k) < 0.55) & (polar(X, Y)[1] < ang[1] - 0.03), INK_)
    dolphin(-14, -2, 0, 33, 1.0)
    dolphin(27, -12, -9, 25, 0.78)
    for x in np.arange(-58, 62, 2.2):  # sea: two rows of waves, foam on the crests
        for z, ph, dy in ((6, 0, 0), (-10, 1.6, -4)):
            y = -13 + dy + 2.6 * math.sin(x * 0.32 + ph)
            m.sphere((x, y, z), 1.5, FOAM if math.sin(x * 0.32 + ph) > 0.55 else SPRAY, 0.4)
    rnd = random.Random(4)
    for x0 in (-46, 22, 54):
        for _ in range(16):
            a, s = rnd.uniform(0.35, 2.8), rnd.uniform(5, 14)
            m.sphere((x0 + s * math.cos(a), -11 + s * math.sin(a), rnd.uniform(-6, 6)), rnd.uniform(0.9, 1.6), FOAM if rnd.random() < 0.5 else SPRAY, 0)
    return solid(m, pal, 25000)


def jellyfish():
    """A jellyfish: a striped pink bell with a scalloped rim, frilly arms under its middle and long wavy tentacles all round."""
    pal = Pal()
    BELL, STRIPE, RIM, ARM, TENT, TIP = pal("#D048B8"), pal("#F090E0"), pal("#F8C0F0"), pal("#F0407C"), pal("#1CA0E8"), pal("#80E8FF")
    m = Model("jellyfish")
    m.ell((0, 0, 0), (28, 25, 28), BELL, 0)
    around = lambda X, Z: np.arctan2(Z, X) * 12 / (2 * math.pi)
    m.paint(lambda X, Y, Z: (Y > -2) & (np.hypot(X, Z) > 6) & (np.abs(around(X, Z) % 1 - 0.5) < 0.16), STRIPE)
    m.paint(lambda X, Y, Z: (Y > 19) & (np.hypot(X, Z) < 7), STRIPE)
    m.parts.append(sculpt.Part(np.array([-40, -40, -40.0]), np.array([40, -4, 40.0]), lambda X, Y, Z: Y + 4, BELL, 0, True))
    for k in range(24):  # the rim, in scallops
        a = 2 * math.pi * k / 24
        m.sphere((27.4 * math.cos(a), -4.5, 27.4 * math.sin(a)), 3.7, RIM, 0.4)
    for k in range(10):  # tentacles, swaying together, bright at their ends
        a = 2 * math.pi * (k + 0.5) / 10
        L = 50 + 9 * math.sin(k * 2.4)
        q = [(24 * (1 - 0.15 * t) * math.cos(a) + 4.2 * math.sin(6.5 * t + 0.7 * k) * t ** 0.5, -5 - L * t, 24 * (1 - 0.15 * t) * math.sin(a)) for t in np.linspace(0, 1, 9)]
        m.tube(q[:7], [1.7, 1.5], TENT, 0, 5)
        m.tube(q[6:], [1.5, 1.2], TIP, 0, 5)
    for k in range(4):  # frilly arms
        a = math.pi / 2 * k + 0.5
        q = [((8 - 3 * t) * math.cos(a) + 2.5 * math.sin(7 * t + k), -2 - 36 * t, (8 - 3 * t) * math.sin(a)) for t in np.linspace(0, 1, 10)]
        for i, c in enumerate(q):
            m.sphere(c, (4.6 - 0.28 * i) * (1.0 if i % 2 else 0.78), ARM if i % 2 else STRIPE, 0.6)
    return deep(solid(m, pal, 15000))


def dragonfly():
    """A dragonfly seen from above: long wings of dark-veined glass with red marks near the tips, a jewelled body, green eyes."""
    def draw(p, pal):
        BODY, BAND, EYE, VEIN, PANE, MARK, WHITE = pal("#0880C8"), pal("#30E0D0"), pal("#20C838"), pal("#B8E4FF"), pal("#2A6CB0"), pal("#F03010"), pal("#F0F4F0")
        for k in range(24):
            x = -6 - k * 2.35
            p.ball((x, 0, 0), 2.7 - k * 0.055 + (0.7 if k > 19 else 0), BAND if k % 4 == 0 else BODY)
        for x, r in ((-2, 4.0), (3, 4.8), (6, 4.0)):
            p.ball((x, 0, 0), r, BODY)
        for s in (-1.6, 1.6):
            p.line((-4, s, -4.6), (7, s, -4.4), BAND, 0.6)
        for sd in (-1, 1):
            p.ball((11, 3.3 * sd, -0.5), 4.1, EYE)
            p.ball((11.5, 4.0 * sd, -4.2), 1.0, WHITE)
        for (x0, span, chord, sweep) in ((5, 50, 6.6, 9), (-3, 46, 8.6, -5)):
            for sd in (-1, 1):
                for u in np.arange(0, span, p.step * 0.8):
                    f = u / span
                    w = chord * (math.sin(math.pi * min(1, 0.10 + 0.88 * f ** 0.8)) ** 0.55)
                    xc = x0 + sweep * f ** 1.5
                    for v in np.arange(-w, w, p.step * 0.8):
                        rows = [w - p.step * 1.3, w * 0.45, 0.0, -w * 0.45]
                        vein = abs(v) > w - p.step * 1.3 or min(abs(v - r) for r in rows) < p.step * 0.55 or (u + 0.7 * abs(v)) % 4.4 < p.step * 0.9
                        mark = 0.84 < f < 0.93 and v > w * 0.45
                        p.put((xc + v, sd * (u + 3.5), -1.2 - 0.07 * u), MARK if mark else VEIN if vein else PANE)
    return points_at(draw, 18000, 0.6)


# ------------------------------------------------------------------------------------------------ flowers
def petal(p, at, way, tilt, curl, length, width, cup, colours, pointed, n=1.0):
    """One petal: from `at` outward (angle `way` round the stem), rising by `tilt` and curling by `curl` (radians) along it.
    colours: from its foot to its tip; pointed: 0 round, 1 a sharp tip."""
    us = np.arange(0, 1 + 1e-6, p.step * 0.7 / length)
    d, side = np.array([math.cos(way), 0, math.sin(way)]), np.array([-math.sin(way), 0, math.cos(way)])
    q = np.array(at, float)
    for u in us:
        a = tilt + curl * u
        w = width * (math.sin(math.pi * (0.10 + 0.52 * u)) if pointed < 0.5 else 1.25 * u ** 0.55) * max(0.0, 1 - u ** (6 if pointed < 0.5 else 2.6)) ** (0.5 if pointed < 0.5 else 0.8)
        q = q + (d * math.cos(a) + np.array([0, math.sin(a), 0])) * p.step * 0.7
        nrm = np.array([0, math.cos(a), 0]) - d * math.sin(a)
        for v in np.arange(-w, w + 1e-6, p.step * 0.7):
            t = v / max(w, 1e-6)
            c = colours[min(len(colours) - 1, int((u + 0.10 * t * t) * len(colours)))]
            p.put(q + side * v + nrm * cup * t * t * w, c, nrm - side * t * 0.8 * cup, two_sided=True, over=True)


def lotus():
    """A lotus in full flower: four rings of pointed petals, pale at the foot and deep pink at the tips, round a gold heart, on a leaf."""
    def draw(p, pal):
        tones = [pal(h) for h in ("#F0D8B0", "#F0A8B0", "#EC78A0", "#E44C8C", "#D42078")]
        GOLD, LEAF, VEIN = pal("#FFC020"), pal("#0C7434"), pal("#38B858")
        for x in np.arange(-33, 33.1, p.step):
            for z in np.arange(-33, 33.1, p.step):
                r, a = math.hypot(x, z), math.atan2(z, x)
                if r < 33 and abs((a + 0.4 + math.pi) % (2 * math.pi) - math.pi) > 0.12:
                    p.put((x, -4 + 0.0035 * r * r, z), VEIN if r > 31.6 or abs(math.sin(a * 7)) < 0.9 / max(r, 1) * 3 else LEAF, (0, 1, 0))
        for count, off, tilt, curl, L, w in ((9, 0.0, 0.10, 0.55, 38, 8.6), (9, 0.35, 0.45, 0.60, 36, 8.6), (8, 0.1, 0.85, 0.50, 32, 8.0), (6, 0.5, 1.15, 0.45, 25, 7.0)):
            for k in range(count):
                petal(p, (0, 0, 0), 2 * math.pi * k / count + off, tilt, curl, L, w, 0.45, tones, 1)
        p.ball((0, 9, 0), 5.5, GOLD)
    return points_at(draw, 22000, 0.9)


def rose():
    """A red rose: petals wound tight at the heart and opening outward, dark in their depths and bright at the rims, a stem with
    thorns and veined leaves."""
    def draw(p, pal):
        tones = [pal(h) for h in ("#580210", "#840614", "#B00C1C", "#D81428", "#F84858")]
        STEM, LEAF, VEIN = pal("#147830"), pal("#109038"), pal("#70DC60")
        for k in range(7):  # sepals
            petal(p, (0, -9, 0), 0.9 * k, -0.5, -0.4, 13, 2.8, 0.2, [STEM, LEAF], 1)
        for count, off, tilt, curl, L, w in ((5, 0.0, 0.25, 0.10, 27, 13.5), (5, 0.6, 0.62, 0.20, 26, 13), (5, 0.2, 0.95, 0.32, 24, 11.5), (4, 0.9, 1.22, 0.35, 22, 9.5)):
            for k in range(count):
                petal(p, (0, -8, 0), 2 * math.pi * k / count + off, tilt, curl, L, w, 0.42, tones, 0)
        for t in np.arange(0, 4.2 * math.pi, p.step * 0.10):  # the heart: a scroll
            r = 1.0 + 0.62 * t
            for y in np.arange(4, 15.5 - 0.30 * r, p.step * 0.8):
                p.put((r * math.cos(t), y, r * math.sin(t)), tones[4] if y > 14.2 - 0.30 * r else tones[1 + int(t / 2.1) % 2], (math.cos(t), 0.2, math.sin(t)))
        for k in range(46):
            p.ball((1.6 * math.sin(k * 0.07), -10 - k * 1.25, 0), 1.7, STEM)
        for y, sd in ((-24, 1), (-36, -1), (-50, 1)):
            p.line((sd, y, -1), (4.6 * sd, y + 1.5, -1.5), VEIN, 0.6)
        for y, way, L in ((-28, 1, 27), (-40, -1, 29)):  # leaves
            for u in np.arange(0, 1, p.step * 0.6 / L):
                w = 8.6 * math.sin(math.pi * u ** 0.8) ** 0.8 * (1 + 0.10 * math.sin(u * 60))
                for v in np.arange(-w, w, p.step * 0.7):
                    vein = abs(v) < 0.9
                    p.put((way * (2 + u * L), y + v * 0.85 + 10 * u - 7 * u * u, -2 - 3 * u - 0.12 * abs(v)), VEIN if vein else LEAF, (0, 0.6, -1))
    return points_at(draw, 22000, 0.9)


# ------------------------------------------------------------------------------------------------ sky, stones and machines
def galaxy():
    """A spiral galaxy: a gold heart, two bright blue arms with rosy clouds in them, darkness between."""
    def draw(p, pal):
        CORE, GOLD, BLUE, ICE, ROSE, DUST = pal("#FFE8B0"), pal("#FFA828"), pal("#2C5CF0"), pal("#88B8FF"), pal("#F03C98"), pal("#4C28A0")
        rnd = random.Random(8)
        for _ in range(2600):
            r = abs(rnd.gauss(0, 5.2))
            a = rnd.uniform(0, 2 * math.pi)
            p.put((r * 1.35 * math.cos(a), r * math.sin(a), rnd.gauss(0, 2.4) * math.exp(-r / 9)), CORE if r < 4.2 else GOLD)
        for k in range(4):
            main = k % 2 == 0
            for _ in range(4200 if main else 1100):
                t = rnd.random() ** 0.8
                r = 7 + 47 * t
                a = k * math.pi / 2 + 2.55 * math.log(r / 6) + rnd.gauss(0, 0.13 if main else 0.10) * (1.15 - 0.4 * t)
                q = rnd.random()
                c = GOLD if r < 13 and q < 0.6 else ROSE if q < 0.07 else ICE if q < 0.42 else BLUE
                p.put((r * math.cos(a), r * math.sin(a), rnd.gauss(0, 0.9)), c if main else (DUST if q < 0.6 else BLUE))
        for k in range(26):  # rosy clouds along the arms
            r = rnd.uniform(16, 50)
            a = (k % 2) * math.pi + 2.55 * math.log(r / 6) + rnd.gauss(0, 0.05)
            p.ball((r * math.cos(a), r * math.sin(a), 0), rnd.uniform(1.0, 1.9), ROSE)
    return points_at(draw, 9000, 0.8)


def storm():
    """A thunderhead: towering grey-blue billows, dark underneath, a forked yellow bolt and slanting rain."""
    pal = Pal()
    CLOUD, TOP, UNDER, BOLT, HOT, RAIN = pal("#5870A8"), pal("#98A8CC"), pal("#2C3868"), pal("#FFC808"), pal("#FFF4B0"), pal("#1C98F0")
    m = Model("storm")
    puffs = ((-30, 6, 0, 12), (-15, 11, 2, 16), (2, 18, 0, 18), (19, 11, 2, 15), (32, 5, 0, 11), (-20, 4, -8, 12), (-3, 6, -10, 14), (14, 4, -9, 13), (27, 2, -6, 9), (9, 27, 0, 11), (-11, 23, 1, 10))
    for x, y, z, r in puffs:
        m.sphere((x, y, z), r, CLOUD, 1.2)
    m.paint(lambda X, Y, Z: Y > 17 + 4 * np.sin(X * 0.33), TOP)
    m.paint(lambda X, Y, Z: (Y < 0.5 + 1.6 * np.sin(X * 0.5)) & np.any([(X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2 < (r + 1.5) ** 2 for x, y, z, r in puffs], axis=0), UNDER)
    bolt = poly([(-2, 2), (8, 2), (2, -13), (10, -13), (-9, -46), (-3, -21), (-11, -21)])
    sheet(m, (3, 0, -14), (1, 0, 0), (0, 1, 0), bolt, lambda a, b: np.where(bolt(a, b) < -1.7, HOT, BOLT), 1.8, blend=0, reach=50)
    fork = poly([(0, 0), (5, 0), (2, -9), (6, -9), (-5, -28), (-2, -14), (-6, -14)])
    sheet(m, (-22, -5, -8), (1, 0, 0), (0, 1, 0), fork, BOLT, 1.3, blend=0, reach=32)
    rnd = random.Random(3)
    for k in range(17):
        x, z, y = -36 + 4.4 * k, rnd.uniform(-8, 8), -10 - rnd.uniform(0, 20)
        if -30 < x < -14 or -11 < x < 16:
            z = 9
        m.cone((x, y, z), (x - 4, y - 9, z), 1.15, 0.7, RAIN, 0)
    return solid(m, pal, 17000)


def diamond():
    """A brilliant-cut diamond, every facet its own blue, with white light along the edges and a sparkle."""
    def draw(p, pal):
        blues = [pal(h) for h in ("#0C50C0", "#38A0F0", "#A8D8F8", "#1870D8", "#68C4F8", "#0838A0", "#D0ECFC", "#2888E8")]
        EDGE = pal("#F0F8FF")
        ring = lambda r, y, n, off=0.0: [np.array([r * math.cos(2 * math.pi * (k + off) / n), y, r * math.sin(2 * math.pi * (k + off) / n)]) for k in range(n)]
        table, mid, girdle, low = ring(18, 17, 8, 0.5), ring(27, 11.5, 8), ring(35, 4, 16, 0.5), ring(18, -15, 8)
        tip, c = np.array([0, -36, 0]), 0
        for k in range(8):
            a, b = table[k - 1], table[k]
            g = [girdle[(2 * k + j) % 16] for j in (-2, -1, 0, 1)]
            right, far = girdle[(2 * k + 1) % 16], mid[(k + 1) % 8]
            m = (g[2] + right) / 2
            for j, tri in enumerate(((np.array([0, 17, 0]), a, b), (a, b, mid[k]), (mid[k], g[1], g[2]), (mid[k], b, m), (far, b, m), (g[2], mid[k], m), (right, far, m),
                                     (g[1], g[2], low[k]), (g[2], right, low[k]), (low[k], low[(k + 1) % 8], right), (low[k], low[(k + 1) % 8], tip))):
                if tri[0][2] + tri[1][2] + tri[2][2] < 26:  # (the far facets would only shine through)
                    p.tri(*tri, blues[(3 * k + 5 * j) % 8])
        for k in range(8):
            for a, b in ((table[k - 1], table[k]), (table[k], mid[k]), (table[k - 1], mid[k]), (mid[k], girdle[(2 * k - 1) % 16]), (mid[k], girdle[2 * k % 16]),
                         (girdle[2 * k], girdle[(2 * k + 1) % 16]), (girdle[2 * k], girdle[2 * k - 1]), (girdle[(2 * k - 1) % 16], low[k]), (girdle[2 * k], low[k]), (low[k], tip), (low[k], low[(k + 1) % 8])):
                if a[2] + b[2] < 12:
                    p.line(a, b, EDGE)
        for d in ((9, 0), (-9, 0), (0, 12), (0, -12), (4, 4), (-4, 4), (4, -4), (-4, -4)):  # sparkle
            p.line((-27, 17, -22), (-27 + d[0], 17 + d[1], -22), EDGE)
    return points_at(draw, 15000, 0.7)


LANDS = [  # coastlines, roughly: (east, north) in degrees
    [(-168, 66), (-140, 70), (-95, 72), (-80, 62), (-62, 58), (-56, 50), (-70, 43), (-76, 35), (-81, 26), (-90, 30), (-97, 26), (-95, 18), (-87, 15), (-83, 9),
     (-79, 8), (-88, 13), (-105, 20), (-115, 31), (-124, 40), (-124, 48), (-135, 58), (-155, 58)],
    [(-79, 8), (-60, 8), (-50, 0), (-35, -6), (-39, -15), (-48, -27), (-58, -37), (-66, -46), (-70, -55), (-74, -48), (-71, -30), (-71, -18), (-81, -5)],
    [(-17, 15), (-15, 27), (-6, 35), (10, 37), (20, 32), (32, 31), (38, 20), (43, 12), (51, 11), (42, -2), (40, -15), (33, -27), (26, -34), (18, -34), (12, -18), (9, -2),
     (9, 4), (-5, 5), (-13, 9)],
    [(-9, 37), (-9, 43), (-1, 46), (5, 52), (10, 57), (8, 62), (20, 70), (40, 67), (70, 72), (105, 77), (140, 73), (179, 68), (162, 58), (156, 52), (154, 59), (142, 58), (138, 52),
     (132, 43), (128, 40), (129, 36), (126, 35), (125, 39), (121, 40), (119, 36), (122, 30), (117, 23), (109, 21), (106, 18), (109, 12), (105, 9), (101, 13), (103, 2), (99, 8), (97, 16),
     (91, 22), (86, 20), (80, 15), (77, 8), (73, 18), (67, 25), (57, 26), (50, 30), (56, 25), (59, 22), (45, 13), (35, 28), (36, 36), (27, 37), (23, 38), (14, 45), (16, 40), (12, 43), (3, 43)],
    [(114, -22), (122, -18), (130, -12), (136, -12), (137, -17), (142, -11), (146, -19), (153, -28), (150, -37), (140, -38), (131, -32), (115, -34)],
    [(-55, 82), (-20, 80), (-22, 70), (-43, 60), (-53, 68)], [(130, 31), (136, 34), (141, 35), (142, 40), (146, 44), (141, 46), (139, 38), (132, 35)],
    [(109, 1), (117, 7), (119, 1), (115, -4), (110, -3)], [(95, 6), (106, -4), (105, -6), (100, -2)], [(131, -1), (141, -3), (150, -10), (141, -9), (133, -4)],
    [(44, -16), (50, -14), (47, -25), (44, -23)], [(-5, 50), (1, 52), (-2, 57), (-6, 58)], [(105, -6), (114, -7), (114, -9), (106, -8)], [(119, 1), (124, 1), (121, -5), (119, -4)],
    [(120, 18), (122, 17), (126, 8), (122, 7), (121, 13)], [(173, -35), (178, -38), (170, -46), (167, -46)]]
SANDS = [(10, 23, 27, 8), (45, 23, 11, 8), (102, 42, 15, 5), (62, 42, 12, 5), (128, -25, 13, 7), (-110, 34, 8, 6), (21, -23, 7, 6)]  # deserts: middle, reach


def earth():
    """The Earth with Japan in the middle of what you see: seas, forests, deserts, ice, a few bands of cloud, a red light on Tokyo."""
    pal = Pal()
    SEA, SHELF, LAND, SAND, ICE, TOKYO = pal("#0838B8"), pal("#1868E0"), pal("#189030"), pal("#D8A040"), pal("#D8E4F0"), pal("#FF2010")
    m, R = Model("earth"), 40
    m.sphere((0, 0, 0), R, SEA, 0)

    def globe(X, Y, Z):  # (north up, the viewer over 128 east)
        Y, Z = 0.819 * Y - 0.574 * Z, 0.574 * Y + 0.819 * Z  # leaning 35 degrees toward them, or they would see Australia
        r = np.sqrt(X * X + Y * Y + Z * Z)
        return (np.degrees(np.arctan2(X, -Z)) + 128 + 180) % 360 - 180, np.degrees(np.arcsin(np.clip(Y / r, -1, 1)))

    def dist(X, Y, Z):
        e, n = globe(X, Y, Z)
        return np.min([poly(line)(e, n) for line in LANDS], axis=0)
    m.paint(lambda X, Y, Z: dist(X, Y, Z) < 3.2, SHELF)
    m.paint(lambda X, Y, Z: dist(X, Y, Z) < 0.4, LAND)

    def dry(X, Y, Z):
        e, n = globe(X, Y, Z)
        return (dist(X, Y, Z) < 0) & np.any([((e - a) / c) ** 2 + ((n - b) / d) ** 2 < 1 for a, b, c, d in SANDS], axis=0)
    m.paint(dry, SAND)
    m.paint(lambda X, Y, Z: (globe(X, Y, Z)[1] < -68) | (globe(X, Y, Z)[1] > 76 + 3 * np.sin(np.radians(globe(X, Y, Z)[0] * 5))), ICE)

    def cloud(X, Y, Z):
        e, n = globe(X, Y, Z)
        a = n - 9 * np.sin(np.radians(e * 2.2)) - 4 * np.sin(np.radians(e * 5 + 40))
        gaps = np.sin(np.radians(e * 3.4 + n * 2))
        return ((np.abs(a - 2) < 1.7) & (gaps > 0.75)) | ((np.abs(a + 42) < 2.6) & (gaps > -0.2)) | ((np.abs(a - 52) < 1.8) & (gaps < -0.55))
    m.paint(cloud, ICE)
    m.paint(lambda X, Y, Z: np.hypot(globe(X, Y, Z)[0] - 139.7, globe(X, Y, Z)[1] - 36) < 3.0, TOKYO)
    hexes, I, J, K, col, tone = solid(m, pal, 22000)
    return hexes, I, J, K, col, np.ones_like(tone)  # (no shading: its three steps film as hard lines across so smooth a ball)


def hot_air_balloon():
    """A hot-air balloon in deep rainbow gores with pale seams and a zigzag girdle, a woven basket on ropes, its burner lit."""
    pal = Pal()
    gores = [pal(h) for h in ("#C00C08", "#D85000", "#D89000", "#0C8030", "#0834B8", "#5C14A8")]
    BASKET, WEAVE, ROPE, FLAME, HOT, SEAM = pal("#A85C18"), pal("#5C2C08"), pal("#C89858"), pal("#FF8C08"), pal("#FFE880"), pal("#E0D8CC")
    m = Model("hot_air_balloon")
    m.ell((0, 22, 0), (26, 27, 26), gores[0], 0)
    m.cone((0, 6, 0), (0, -15, 0), 19, 7, gores[0], 6)
    part = lambda X, Z: (np.arctan2(Z, X) / (2 * math.pi) * 12) % 12
    for k in range(12):
        m.paint(lambda X, Y, Z, k=k: (Y > -23) & (part(X, Z).astype(int) == k), gores[k % 6])
    m.paint(lambda X, Y, Z: (Y > -23) & (np.abs(part(X, Z) % 1 - 0.5) > 0.5 - 0.55 / np.maximum(np.hypot(X, Z), 3)), SEAM)
    zig = lambda X, Z: 3.4 * np.abs((part(X, Z) * 2) % 2 - 1)
    m.paint(lambda X, Y, Z: (np.abs(Y - 18 - zig(X, Z)) < 1.3) | (np.abs(Y - 27 + zig(X, Z)) < 1.3), SEAM)
    m.paint(lambda X, Y, Z: (Y < -18.5) & (Y > -23), gores[0])
    box = lambda X, Y, Z: np.maximum(np.maximum(np.abs(X), np.abs(Z)) - 6.5 - 0.10 * (Y + 45), np.abs(Y + 41) - 5)
    m.parts.append(sculpt.Part(np.array([-9, -47, -9]), np.array([9, -35, 9]), box, BASKET, 0.3))
    m.paint(lambda X, Y, Z: (Y < -35.5) & ((np.floor((X + Z) / 2.2) + np.floor(Y / 1.8)) % 2 == 0) & (Y < -37.6), WEAVE)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cone((6.5 * sx, -36, 6.5 * sz), (6.2 * sx, -19, 6.2 * sz), 0.75, 0.75, ROPE, 0)
    m.cone((0, -31, 0), (0, -21, 0), 2.8, 0.7, FLAME, 0)
    m.cone((0, -31.5, 0), (0, -26, 0), 3.0, 1.0, HOT, 0)
    return deep(solid(m, pal, 25000))


def pagoda():
    """A five-storey pagoda: red posts, pale walls with dark windows, five flared blue roofs with gold edges and bells, a gold spire."""
    def draw(p, pal):
        RED, WALL, ROOF, TILE, GOLD, INK_, UNDER = pal("#CC1C10"), pal("#D8C8A8"), pal("#1C4488"), pal("#4C80C8"), pal("#FFB820"), pal(INK), pal("#8C2410")
        y = 0.0
        for x in np.arange(-15, 15.1, p.step):  # stone base
            for z in np.arange(-15, 15.1, p.step):
                p.put((x, -3, z), UNDER, (0, -1, 0))
                if max(abs(x), abs(z)) > 15 - p.step:
                    for yy in np.arange(-3, 0.1, p.step):
                        p.put((x, yy, z), TILE, (0, 0, -1))
        for k in range(5):
            b, h, R = 11 - 1.05 * k, 9.4 - 0.6 * k, 20.0 - 1.7 * k
            for yy in np.arange(y, y + h, p.step):
                for t in np.arange(-b, b + 1e-6, p.step):
                    f, g = abs(t) / b, (yy - y) / h
                    post = f > 0.88 or 0.30 < f < 0.42
                    c = RED if post or g > 0.80 or g < 0.12 else INK_ if f < 0.30 and 0.16 < g < 0.74 else WALL
                    for q, nrm in (((t, yy, -b), (0, 0, -1)), ((t, yy, b), (0, 0, 1)), ((-b, yy, t), (-1, 0, 0)), ((b, yy, t), (1, 0, 0))):
                        p.put(q, c, nrm)
            y += h
            for x in np.arange(-R, R + 1e-6, p.step):
                for z in np.arange(-R, R + 1e-6, p.step):
                    e = max(abs(x), abs(z)) / R
                    lift = 5.0 * (abs(x) / R * abs(z) / R) ** 3
                    yy = y + 10.5 * max(0.0, 1 - e) ** 1.15 + lift
                    along = x if abs(z) > abs(x) else z
                    corner = abs(abs(x) - abs(z)) < p.step * 1.1
                    nrm = (np.sign(x) * (abs(x) >= abs(z)), 0.9, np.sign(z) * (abs(z) > abs(x)))
                    p.put((x, yy, z), GOLD if e > 0.94 or corner else TILE if along % 3.4 < 1.0 else ROOF, nrm)
                    if e < 0.94 and e * R > b:
                        p.put((x, yy - 1.6, z), UNDER if along % 3 < 1.8 else RED, (0, -1, 0), over=False)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    p.ball((R * sx, y + 2.6, R * sz), 1.0, GOLD)
            y += 5.4
        p.line((0, y - 2, 0), (0, y + 25, 0), GOLD, width=0.8)
        for k in range(8):
            p.ball((0, y + 3 + k * 2.2, 0), 2.3 - k * 0.14, GOLD if k % 2 else RED)
        p.ball((0, y + 26, 0), 1.8, GOLD)
    return points_at(draw, 24000, 0.8)


def ferris_wheel():
    """The great wheel at night: bands of rainbow light running out along its spokes, round cabins on the rim, white legs."""
    def draw(p, pal):
        rainbow = [pal(h) for h in ("#F01810", "#F87008", "#F8C808", "#18B838", "#1088F0", "#4038E0", "#B428D0")]
        STEEL, HUB = pal("#8098C8"), pal("#FFE8B0")
        R = 50
        for k in range(48):  # spokes, their light in rings; between them the sky
            a = 2 * math.pi * k / 48
            z = -4 if k % 2 else 4
            for r in np.arange(9 if k % 4 else 5, R, p.step * 0.8):
                band = int((r / R + 0.10 * math.cos(6 * a)) * 7.6)
                if (r / R * 7.6 + 0.76 * math.cos(6 * a)) % 1 < 0.80 and (r > 22 or k % 2 == 0):
                    p.put((r * math.cos(a), r * math.sin(a), z), rainbow[band % 7])
        for z in (-5, 5):
            for a in np.arange(0, 2 * math.pi, p.step * 0.7 / R):
                p.put((R * math.cos(a), R * math.sin(a), z), STEEL)
                p.put(((R + 1.2) * math.cos(a), (R + 1.2) * math.sin(a), z), STEEL)
        p.ball((0, 0, -4), 4.4, HUB)
        for k in range(28):
            a = 2 * math.pi * k / 28
            p.ball(((R + 5.4) * math.cos(a), (R + 5.4) * math.sin(a), 0), 3.0, rainbow[k % 7])
        for sd in (-1, 1):
            for z in (-13, 13):
                p.line((0, 0, z * 0.5), (33 * sd, -67, z), STEEL, width=0.8)
        for z in (-13, 13):
            p.line((-38, -67, z), (38, -67, z), STEEL, width=1.0)
            p.line((-15, -31, z * 0.7), (15, -31, z * 0.7), STEEL, width=0.8)
    return points_at(draw, 17000, 0.8)


def shinkansen():
    """The green Hayabusa: a long duck-billed nose with a black windscreen and lit headlamps, a pink line, a row of windows, doors,
    bogies and a pantograph."""
    pal = Pal()
    GLASS = pal("#1C4C90")
    GREEN, WHITE, PINK, INK_, STEEL, LAMP, LINE = pal("#009468"), pal("#C4CCD4"), pal("#F01878"), pal(INK), pal("#5C6C88"), pal("#FFE890"), pal("#6C7C94")
    m = Model("shinkansen")
    top = lambda X: np.interp(X, [-70, 14, 22, 30, 38, 48, 60, 70], [15, 15, 14.6, 12.6, 8.4, 4.0, -0.6, -5.5])
    half = lambda X: np.interp(X, [-70, 26, 44, 58, 66, 70], [11, 11, 10, 7.8, 5.2, 2.6])

    def hull(X, Y, Z):
        t, w, low = top(X), half(X), np.interp(X, [-70, 50, 70], [-10, -10, -8.6])
        mid, h = (t + low) / 2, np.maximum((t - low) / 2, 0.8)
        q = (np.abs((Y - mid) / h) ** 3.4 + np.abs(Z / w) ** 3.4) ** (1 / 3.4)
        return np.maximum((q - 1) * np.minimum(h, w) * 0.8, np.abs(X) - 70)
    m.parts.append(sculpt.Part(np.array([-71, -11, -12]), np.array([71, 16, 12]), hull, WHITE, 0))
    edge = lambda X: np.interp(X, [-70, 30, 70], [1.6, 1.6, -5.6])  # where green meets white: down along the nose
    m.paint(lambda X, Y, Z: (Y > edge(X)) & (Y < 15.2), GREEN)
    m.paint(lambda X, Y, Z: np.abs(Y - edge(X)) < 1.05, PINK)
    side = lambda Z: np.abs(Z) > 6
    m.paint(lambda X, Y, Z: side(Z) & (X > -64) & (X < 10) & (Y > 5.2) & (Y < 10.2) & ((X + 64) % 7.4 < 4.8) & (np.abs(X + 27) > 3.4), INK_)
    for x in (-27, 15):  # doors, with their own small window
        m.paint(lambda X, Y, Z, x=x: side(Z) & (np.abs(np.abs(X - x) - 3.0) < 0.5) & (Y > -7) & (Y < 11), LINE)
        m.paint(lambda X, Y, Z, x=x: side(Z) & (np.abs(X - x) < 1.4) & (Y > 5.0) & (Y < 10), INK_)
    m.paint(lambda X, Y, Z: (X > 25) & (X < 37.5) & (Y > 5.4 + 0.20 * (X - 25)) & (Y < top(X) - 0.5 + 3 * (np.abs(Z) < 7)), GLASS)  # windscreen
    m.paint(lambda X, Y, Z: (X > 49) & (X < 56) & (np.abs(Y - 1.4 + 0.36 * (X - 52)) < 1.25) & (np.abs(Z) > 3), LAMP)
    m.paint(lambda X, Y, Z: side(Z) & (np.abs(X + 69) < 1), LINE)
    for x in (-52, -8, 30):
        m.ell((x, -11, 0), (11, 2.6, 8), STEEL, 0)
        for dx in (-5.5, 5.5):
            for sd in (-1, 1):
                m.ell((x + dx, -12.5, 7.5 * sd), (3.6, 3.6, 1.6), STEEL, 0)
    m.tube([(-44, 15, 0), (-36, 20, 0), (-45, 25, 0)], [0.9, 0.9], STEEL, 0)
    m.cone((-45, 25, -7), (-45, 25, 7), 0.9, 0.9, LAMP, 0)
    return solid(m, pal, 24000)


FIGURES = {f.__name__: f for f in (shinkansen, lotus, rose, hot_air_balloon, earth, diamond, monkey, goat, dragon, horse, butterfly, koi, galaxy, storm, dolphins,
                                   dragonfly, pagoda, ferris_wheel, crane, jellyfish)}
FIGURES.update({f.__name__: mirrored(f) for f in (tiger, rat, rabbit, ox, swan)})
