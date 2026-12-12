"""The twelve zodiac animals as 3D firework shells, sculpted with cine/sculpt.py.

Each animal is built from smooth blended parts; its surface becomes about 7000 stars. Black markings (eyes,
nostrils, tiger stripes) are gaps in the shell. Writes cine/shapes/<animal>.json and a preview sheet of each
animal from three sides (cine/shapes/preview3d_*.png).

Run: python cine/zodiac3d.py [animal ...]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt  # noqa: E402
from sculpt import GAP, Model  # noqa: E402

OUT = os.path.join(HERE, "shapes")

# exact star colours (the harness swaps them in per palette entry); each also gets lit and shaded tones
HEX = ["#F4F1EA", "#F08A30", "#E060C8", "#78B8F0", "#F8D048", "#90E048", "#F4A0B8", "#B8B8C0", "#48C0D0", "#9860E0",
       "#5870E8", "#B87040", "#58B048", "#E84838", "#F8D060", "#FBE6C4", "#7A4A28", "#F06868"]
(WHITE, ORANGE, MAGENTA, LBLUE, YELLOW, LIME, PINK, LGRAY, CYAN, PURPLE, BLUE, BROWN, GREEN, RED, GOLD, CREAM, DARK,
 CORAL) = range(18)


def sphere_mask(c, r):
    return lambda X, Y, Z: (X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2 <= r * r


def eyes(m, x, y, z, r=1.6, iris=CREAM, slit=False):
    """An eye on each side: a bright rim with a dark pupil (a gap) looking forward and out."""
    for s in (-1, 1):
        c = np.array([x, y, s * z])
        m.sphere(c, r, iris, 0.3)
        d = np.array([0.75, 0.1, 0.75 * s])
        d /= np.linalg.norm(d)
        pc = c + d * r * 0.8
        if slit:  # goats: a horizontal pupil
            m.paint(lambda X, Y, Z, pc=pc: ((X - pc[0]) ** 2 / (r * 0.75) ** 2 + (Y - pc[1]) ** 2 / (r * 0.28) ** 2
                                            + (Z - pc[2]) ** 2 / (r * 0.75) ** 2) <= 1, GAP)
        else:
            m.paint(sphere_mask(pc, r * 0.62), GAP)


def belly(top, bottom, cut=0.35, band=None):
    """Tube colouring: `bottom` under the tube's centre line, `top` above (alternating with `band` in rings)."""
    def seg(i, n, c, r):
        t = band if band is not None and (i // 3) % 2 else top
        return lambda X, Y, Z: np.where(Y < c[1] - cut * r, bottom, t).astype(np.int16)
    seg.per_segment = True
    return seg


def leg(m, pts, radii, color, foot=None, foot_r=None, foot_color=None):
    m.tube(pts, radii, color)
    if foot is not None:
        m.ell(foot, foot_r, foot_color if foot_color is not None else color, 1.0)


# ------------------------------------------------------------------------------------------------ animals
def rat():
    m = Model("rat")
    m.ell((0, 16, 0), (20, 12, 12), LGRAY)
    m.ell((-9, 15, 0), (13, 12, 12.5), LGRAY, 4)
    m.cone((14, 19, 0), (34, 13, 0), 10, 2.8, LGRAY, 4)
    m.sphere((35.5, 13, 0), 2.2, PINK, 0.5)
    for s in (-1, 1):
        m.ell((16, 27, 7 * s), (1.8, 6, 5.5), PINK, 0.8)
        leg(m, [(14, 11, 6 * s), (17, 5, 6.5 * s), (18, 1.5, 6.5 * s)], [3, 2.2, 1.8], LGRAY, (20, 1.2, 6.5 * s), (3, 1.2, 2), PINK)
        leg(m, [(-12, 10, 8 * s), (-8, 5, 9 * s), (-5, 1.5, 9 * s)], [5, 3, 2], LGRAY, (-2, 1.2, 9 * s), (4, 1.2, 2.2), PINK)
        m.tube([(33, 14, 2 * s), (37, 15, 7 * s), (39, 17, 12 * s)], [0.8, 0.6], WHITE, 0)
        m.tube([(33, 13, 2 * s), (37, 12, 8 * s), (38, 11, 13 * s)], [0.8, 0.6], WHITE, 0)
    m.tube([(-20, 13, 0), (-32, 8, 3), (-45, 4, 0), (-56, 6, -6), (-64, 12, -8)], [2.8, 1.0], PINK)
    m.paint(lambda X, Y, Z: (Y < 9.5) & (X > -18) & (X < 22), CREAM)
    for s in (-1, 1):
        for dz in (-1.2, 0, 1.2):
            m.cone((21, 1.2, 6.5 * s + dz), (23.2, 0.8, 6.5 * s + dz * 1.4), 0.6, 0.3, PINK, 0.2)
        m.ell((17.5, 27.5, 7.6 * s), (0.8, 4.5, 3.8), CORAL, 0.3)
    eyes(m, 26.5, 18.5, 5.4, 1.9)
    return m


def ox():
    m = Model("ox")
    m.ell((0, 38, 0), (34, 16, 15.5), BROWN)
    m.ell((18, 46, 0), (16, 12, 14), BROWN, 6)
    m.ell((-22, 40, 0), (15, 15, 15), BROWN, 6)
    m.cone((28, 44, 0), (40, 38, 0), 12, 9.5, BROWN, 5)
    m.ell((46, 35, 0), (9, 11, 9), BROWN, 4)
    m.ell((52, 26, 0), (7, 6, 8), PINK, 3)
    for s in (-1, 1):
        m.paint(sphere_mask((58.5, 26, 3 * s), 1.6), GAP)
        m.tube([(44, 44, 6 * s), (42, 48, 14 * s), (46, 53, 20 * s), (53, 56, 21 * s)], [3.2, 0.8], YELLOW, 1)
        m.ell((41, 42, 12 * s), (2.2, 3, 5), BROWN, 1)
        leg(m, [(20, 28, 9 * s), (22, 13, 9 * s), (21, 4, 9 * s)], [6.5, 4, 3.6], BROWN, (21.5, 2.2, 9 * s), (4.5, 2.2, 4.2), LGRAY)
        leg(m, [(-24, 30, 9 * s), (-28, 15, 9 * s), (-25, 4, 9 * s)], [8, 4.5, 3.6], BROWN, (-24.5, 2.2, 9 * s), (4.5, 2.2, 4.2), LGRAY)
    m.tube([(-35, 46, 0), (-39, 36, 0), (-39, 22, 1)], [2, 1.2], BROWN)
    m.ell((-39, 18, 1), (2.6, 4.5, 2.6), DARK, 1)
    ring = [(59.5, 24 - 3.2 * math.cos(a), 3.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)]
    m.tube(ring, [0.7, 0.7], GOLD, 0, steps=2)
    m.paint(lambda X, Y, Z: (Y < 26) & (X > -20) & (X < 24) & (np.abs(Z) < 11), CREAM)
    m.paint(lambda X, Y, Z: (X > 47) & (Y > 44) & (np.abs(Z) > 12), CREAM)  # pale horn bases
    m.paint(lambda X, Y, Z: (Y < 2.2) & (np.abs(np.abs(Z) - 9) < 0.5), GAP)  # cloven hooves
    eyes(m, 50.5, 38, 7.6, 2.0)
    return m


def tiger():
    m = Model("tiger")
    m.ell((0, 26, 0), (30, 10.5, 10.5), ORANGE)
    m.ell((20, 27, 0), (12, 13, 11), ORANGE, 5)
    m.ell((-20, 27, 0), (12, 12, 11), ORANGE, 5)
    m.sphere((36, 34, 0), 10.5, ORANGE, 4)
    for s in (-1, 1):
        m.ell((38, 29.5, 5.5 * s), (7, 5.5, 5.5), WHITE, 2)
        m.ell((32, 43, 7 * s), (2.2, 4.2, 4), ORANGE, 1)
        leg(m, [(24, 20, 7 * s), (26, 10, 7 * s), (27, 3, 7 * s)], [5.5, 4, 3.6], ORANGE, (29, 2.2, 7 * s), (5, 2.2, 3.8), WHITE)
        leg(m, [(-22, 22, 7 * s), (-28, 12, 7 * s), (-24, 3, 7 * s)], [7, 4.5, 3.6], ORANGE, (-22, 2.2, 7 * s), (5, 2.2, 3.8), WHITE)
    m.ell((45, 29.5, 0), (5, 4, 5.5), WHITE, 2)
    m.ell((49.8, 31.5, 0), (1.5, 1.6, 2.3), PINK, 0.5)
    m.tube([(-30, 28, 0), (-42, 22, 2), (-52, 26, 4), (-58, 36, 2), (-56, 45, -2)], [3.4, 2.6], ORANGE)
    m.paint(lambda X, Y, Z: (Y < 20.5) & (X > -26) & (X < 30), WHITE)
    m.paint(lambda X, Y, Z: (X > 26) & (Y < 33) & (np.abs(Z) < 6), WHITE)
    # stripes: wavy vertical bands on the body and legs, rings on the tail, a few on the brow
    m.paint(lambda X, Y, Z: (np.sin(X * 0.62 + 1.6 * np.sin(Y * 0.22 + Z * 0.1)) > 0.78) & (X > -33) & (X < 27)
            & (Y > 19), GAP)
    m.paint(lambda X, Y, Z: (np.sin((X - Y) * 0.75) > 0.75) & (X < -33), GAP)
    m.paint(lambda X, Y, Z: (X > 30) & (X < 41) & (Y > 38) & (np.sin(Z * 1.3) > 0.72), GAP)
    for s in (-1, 1):
        for dy in (-1, 0.6):
            m.tube([(47, 29 + dy, 4.5 * s), (52, 30 + dy * 1.6, 10 * s), (55, 31 + dy * 2.4, 15 * s)], [0.55, 0.4], WHITE, 0)
        m.paint(lambda X, Y, Z, s=s: (X < 31.5) & (Y > 41) & (np.abs(Z - 7 * s) < 3.5), CREAM)
    eyes(m, 44.2, 35.2, 4.6, 1.8, iris=YELLOW)
    return m


def rabbit():
    m = Model("rabbit")
    m.ell((0, 17, 0), (17, 15, 13), WHITE)
    m.ell((10, 24, 0), (10, 12, 10), WHITE, 5)
    m.ell((16, 37, 0), (10, 9, 8.5), WHITE, 4)
    m.ell((24, 34, 0), (4.5, 3.8, 4.8), WHITE, 2)
    m.sphere((28, 35.5, 0), 1.6, PINK, 0.5)
    for s in (-1, 1):
        m.ell((-4, 12, 7 * s), (13, 10, 7), WHITE, 4)
        m.ell((6, 2.4, 9 * s), (11, 2.4, 4), WHITE, 2)
        leg(m, [(14, 16, 5 * s), (17, 2.5, 5 * s)], [3.4, 2.6], WHITE, (18.5, 2.2, 5 * s), (3.6, 2, 3), WHITE)
        m.tube([(12, 44, 3.5 * s), (8, 58, 5 * s), (4, 72, 6 * s)], [3.4, 4.2, 2.2], WHITE, 1.5)
    m.paint(lambda X, Y, Z: (Y > 47) & (X > 12.6 - (Y - 44) * 0.31), PINK)
    m.ell((-17, 14, 0), (4, 4, 4.5), WHITE, 1)
    for s in (-1, 1):
        for dy in (-0.8, 0.8):
            m.tube([(26, 34.5 + dy, 3 * s), (30, 35 + dy * 2, 8 * s), (33, 35.5 + dy * 3, 12 * s)], [0.5, 0.35], LGRAY, 0)
        for dz in (-1.3, 0, 1.3):
            m.paint(lambda X, Y, Z, s=s, dz=dz: (X > 16.5) & (Y < 3.2) & (np.abs(Z - 9 * s - dz) < 0.3), GAP)
    m.paint(lambda X, Y, Z: (X > 24) & (Y < 33) & (Y > 31.5) & (np.abs(Z) < 1.2), GAP)  # mouth
    eyes(m, 21.5, 39.8, 6.0, 1.9, iris=CORAL)
    return m


def dragon():
    m = Model("dragon")
    path = [(56, 42, 0), (44, 28, 7), (28, 18, 5), (12, 30, -8), (0, 46, -8), (-14, 50, 4), (-28, 36, 10),
            (-40, 22, 6), (-52, 26, -4), (-62, 40, -10), (-68, 52, -14)]
    samples, rad = m.tube(path, [6.5, 7.5, 8, 8, 8, 7.5, 7, 6, 4.5, 2.8, 1.2], belly(GREEN, YELLOW, 0.3, LIME), 1.5)
    n = len(samples)
    # back spikes: flame-red on the neck (the mane), orange down the back
    for i in range(2, n - 3, 2):
        c, r = samples[i], rad[i]
        d = samples[i + 1] - samples[i - 1]
        d = d / np.linalg.norm(d)
        base = c + np.array([0, r * 0.75, 0])
        tip = base + np.array([0, 3.5 + r * 0.5, 0]) - d * 3.5
        m.cone(base, tip, max(1.2, r * 0.28), 0.3, RED if i < n * 0.3 else ORANGE, 0.6)
    # legs with claws at two points along the body
    for frac, side in ((0.2, 1), (0.25, -1), (0.62, 1), (0.67, -1)):
        i = int(n * frac)
        c = samples[i]
        knee = c + np.array([4, -9, 7 * side])
        foot = c + np.array([9, -14, 9 * side])
        m.tube([c, knee, foot], [3.6, 2.6, 2.2], GREEN, 1.2)
        for a in (-0.6, 0, 0.6):
            m.cone(foot, foot + np.array([3.5 * math.cos(a), -1.2, 3.5 * math.sin(a) * side + side * 0.5]), 0.9, 0.2, YELLOW, 0.3)
    # tail fin: a fan of flame
    tail = samples[-1]
    for a in (-0.5, -0.15, 0.2, 0.55):
        m.cone(tail, tail + np.array([-9 * math.cos(a), 6 + 8 * math.sin(a), -3]), 1.6, 0.3, ORANGE, 0.5)
    # head
    m.ell((62, 46, 0), (9, 7, 7.5), GREEN, 3)
    m.cone((66, 45, 0), (80, 43, 0), 6, 4.5, GREEN, 2)
    m.cone((66, 39.5, 0), (78, 36, 0), 4, 2.4, YELLOW, 1.5)
    m.carve((79, 39.5, 0), 3.2)
    for s in (-1, 1):
        m.ell((81, 46, 2.6 * s), (1.8, 1.8, 1.6), GREEN, 1)
        m.ell((65.5, 50, 5 * s), (4.2, 2.2, 2.6), GREEN, 1.5)
        m.tube([(60, 52, 3 * s), (56, 61, 7 * s), (52, 69, 9 * s)], [1.9, 1.0], GOLD, 0.5)
        m.tube([(56, 61, 7 * s), (61, 67, 10 * s)], [1.2, 0.6], GOLD, 0.3)
        m.tube([(54, 65, 8 * s), (49, 70, 14 * s)], [1.1, 0.5], GOLD, 0.3)
        m.tube([(80, 43, 3 * s), (88, 41, 9 * s), (95, 47, 14 * s), (100, 54, 13 * s)], [1.0, 0.6], GOLD, 0.2)
        for k in range(4):  # cheek frill
            m.cone((60, 42 - k * 1.5, 6 * s), (52 - k, 40 - k * 3, 11 * s), 1.4, 0.3, RED, 0.4)
    for k in range(5):  # teeth along the upper jaw
        for s in (-1, 1):
            m.cone((70 + k * 2, 40.3, 2.8 * s), (70.5 + k * 2, 38.2, 2.6 * s), 0.6, 0.15, WHITE, 0.1)
    m.tube([(70, 36, 0), (69, 31, 0), (67, 27, 1)], [1.6, 0.5], GOLD, 0.5)  # beard
    m.sphere((92, 30, 10), 4.5, CREAM, 0)  # the flaming pearl it chases
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        m.cone((92 + 4 * math.cos(a), 30 + 4 * math.sin(a), 10), (92 + 8.5 * math.cos(a), 30 + 8.5 * math.sin(a) + 2, 10),
               1.2, 0.2, ORANGE, 0.3)
    # scale chevrons on the back: a lighter band every few blocks along the body
    m.paint(lambda X, Y, Z: (np.sin(X * 0.9 + np.abs(Z) * 0.9) > 0.86) & (X < 58) & (Y > 26), LIME)
    eyes(m, 67.8, 48.2, 5.4, 1.8, iris=YELLOW)
    return m


def snake():
    m = Model("snake")
    pts = []
    turns = 2.0
    for k in range(int(turns * 12) + 1):
        t = k / 12
        a = t * 2 * math.pi
        R = 25 - 6.5 * t
        pts.append((R * math.cos(a), 5 + t * 4.6, R * math.sin(a)))
    pts += [(8, 22, 3), (1, 32, 1), (7, 41, 0), (17, 44, 0)]
    radii = [1.0, 4.5, 5.2, 5.5, 5.5, 5.2, 4.6, 4.2]
    m.tube(pts, radii, belly(LIME, YELLOW, 0.3), 1.0, steps=4)
    m.paint(lambda X, Y, Z: (np.sin(X * 0.55) * np.sin(Z * 0.55) > 0.45) & (Y > 6) & (Y < 18), GREEN)
    m.ell((23, 45, 0), (7.5, 4.5, 5.2), LIME, 2)
    m.ell((25, 42.5, 0), (5.5, 2, 4), YELLOW, 1)
    for s in (-1, 1):
        m.tube([(30, 43.5, 0), (35, 43.5, 0), (38, 44.5, 2 * s)], [0.7, 0.5], RED, 0)
    m.paint(lambda X, Y, Z: (np.sin((X + Z) * 1.4) > 0.7) & (Y < 9) & (Y > 2.5), CREAM)  # belly plates
    for s in (-1, 1):
        m.paint(sphere_mask((30.3, 46.3, 1.4 * s), 0.6), GAP)
    eyes(m, 26, 47.2, 3.7, 1.4, iris=YELLOW)
    return m


def horse():
    m = Model("horse")
    m.ell((0, 44, 0), (26, 11.5, 11), ORANGE)
    m.ell((18, 44, 0), (11, 13, 10.5), ORANGE, 5)
    m.ell((-19, 46, 0), (12, 13, 11), ORANGE, 5)
    m.tube([(22, 50, 0), (29, 60, 0), (34, 70, 0)], [9, 7, 6], ORANGE, 3)
    m.cone((34, 72, 0), (46, 62, 0), 6.2, 4, ORANGE, 2.5)
    m.ell((37, 67, 0), (6, 5, 5), ORANGE, 2)
    m.ell((46.5, 61.5, 0), (4, 3.6, 4.4), LGRAY, 1.5)
    m.paint(lambda X, Y, Z: (np.abs(Z) < 1.8) & (X > 37) & (X < 45.5) & (Y > 63) & (Y < 72), WHITE)
    m.tube([(17, 56, 0), (24, 66, 0), (30, 77, 0), (33, 79, 0)], [3.6, 3.2, 2.2, 1.2], BROWN, 1.5)
    for k in range(7):
        y = 58 + k * 3
        x = 18 + k * 2
        m.cone((x, y, 0), (x - 7, y + 1.5, (-1) ** k * 3), 2.2, 0.4, BROWN, 0.6)
    for s in (-1, 1):
        m.cone((33, 77, 2.6 * s), (32, 83, 3 * s), 1.9, 0.4, ORANGE, 0.6)
        leg(m, [(-20, 38, 6 * s), (-26, 24, 6 * s), (-22, 12, 6 * s), (-24, 3, 6 * s)], [7, 3.6, 2.6, 2.8], ORANGE,
            (-24, 1.8, 6 * s), (3.4, 1.8, 3.2), LGRAY)
    leg(m, [(20, 36, -6), (21, 22, -6), (21, 7, -6), (21, 3, -6)], [5, 3, 2.5, 2.8], ORANGE, (21.5, 1.8, -6), (3.4, 1.8, 3.2), LGRAY)
    leg(m, [(20, 36, 6), (28, 27, 6), (25, 19, 6), (29, 15, 6)], [5, 3, 2.5, 2.6], ORANGE, (30, 14, 6), (3.2, 2, 3.2), LGRAY)
    m.tube([(-30, 50, 0), (-38, 47, 0), (-42, 37, 2), (-43, 24, 0)], [3.5, 4.5, 4, 1.6], BROWN, 1.5)
    for k in range(5):  # more tail strands
        m.tube([(-34, 48, 0), (-40 - k * 0.6, 38, (k - 2) * 1.5), (-41 - k, 26 - k, (k - 2) * 2.2)], [1.4, 0.5], BROWN, 0.3)
    m.paint(lambda X, Y, Z: (Y < 10) & (Y > 3.5) & (np.abs(Z) > 4), WHITE)  # white socks
    for s in (-1, 1):
        m.paint(sphere_mask((49.5, 61.5, 2.2 * s), 0.9), GAP)
    eyes(m, 39, 70.8, 4.9, 1.6)
    return m


def goat():
    m = Model("goat")
    m.ell((0, 34, 0), (22, 10.5, 10), WHITE)
    m.ell((14, 35, 0), (9, 11, 9.5), WHITE, 4)
    m.ell((-15, 35, 0), (9, 10, 9.5), WHITE, 4)
    m.cone((18, 39, 0), (26, 49, 0), 6.5, 5, WHITE, 3)
    m.cone((27, 52, 0), (37, 46, 0), 5.2, 3.2, WHITE, 2)
    m.ell((38, 46.5, 0), (2, 2.2, 3), PINK, 0.8)
    m.cone((34.5, 43.5, 0), (33, 35, 0), 1.9, 0.5, LGRAY, 0.6)
    for s in (-1, 1):
        m.tube([(26, 56, 2.6 * s), (22, 62, 4 * s), (16, 63, 5 * s), (13, 58, 5.5 * s)], [2.2, 0.6], YELLOW, 0.8)
        m.ell((24, 52, 6.5 * s), (2.2, 1.2, 4), WHITE, 0.8)
        leg(m, [(15, 28, 5 * s), (16, 14, 5 * s), (16, 3, 5 * s)], [3.6, 2.1, 2], WHITE, (16.5, 1.6, 5 * s), (2.6, 1.6, 2.4), LGRAY)
        leg(m, [(-15, 30, 5 * s), (-19, 18, 5 * s), (-16, 3, 5 * s)], [5, 2.2, 2], WHITE, (-15.5, 1.6, 5 * s), (2.6, 1.6, 2.4), LGRAY)
    m.cone((-22, 40, 0), (-26, 46, 0), 2.2, 0.8, WHITE, 1)
    m.paint(lambda X, Y, Z: (Y > 56) & (np.sin((X - Y) * 2.2) > 0.6) & (np.abs(Z) > 2), GOLD)  # horn ridges
    m.paint(lambda X, Y, Z: (Y < 1.8) & (np.abs(np.abs(Z) - 5) < 0.35), GAP)
    eyes(m, 31, 51.7, 3.7, 1.5, iris=YELLOW, slit=True)
    return m


def monkey():
    m = Model("monkey")
    m.ell((0, 26, 0), (12, 16, 12), BROWN)
    m.ell((5, 24, 0), (9, 12, 9), ORANGE, 3)
    m.sphere((4, 48, 0), 10, BROWN, 4)
    m.ell((11, 47, 0), (5, 7, 7), PINK, 2)
    m.ell((14.5, 43.5, 0), (3.6, 3.6, 4.6), PINK, 1.5)
    m.paint(lambda X, Y, Z: (X > 15) & (np.abs(Y - 42) < 0.7) & (np.abs(Z) < 2.5), GAP)
    for s in (-1, 1):
        m.ell((3, 49, 10.5 * s), (3, 4, 1.6), PINK, 1)
        m.tube([(4, 36, 11 * s), (12, 24, 12 * s), (16, 14, 8 * s)], [4, 3, 3], BROWN, 2)
        m.ell((17.5, 12, 7 * s), (3.2, 2.6, 3), PINK, 1)
        m.tube([(-2, 12, 9 * s), (12, 10, 11 * s), (14, 3, 9 * s)], [6, 4, 3.5], BROWN, 2)
        m.ell((17, 2, 9 * s), (4, 2, 3), PINK, 1)
    m.tube([(-11, 14, 0), (-22, 8, 4), (-30, 14, 4), (-30, 26, 0), (-24, 30, -3)], [2.6, 1.4], BROWN)
    for s in (-1, 1):
        for k in range(4):
            m.cone((19, 12 - k * 0.6, (7 + (k - 1.5) * 1.1) * s), (20.8, 10.5 - k * 0.6, (7 + (k - 1.5) * 1.3) * s), 0.6, 0.4, PINK, 0.2)
        m.paint(sphere_mask((17.9, 45, 1.0 * s), 0.6), GAP)
    m.ell((4, 58, 0), (7, 2.5, 7), DARK, 1.5)  # darker cap of fur
    eyes(m, 14.3, 50.2, 3.0, 1.5)
    return m


def rooster():
    m = Model("rooster")
    m.ell((0, 32, 0), (16, 12.5, 11), WHITE)
    m.ell((10, 33, 0), (10, 13, 10), WHITE, 5)
    m.cone((12, 40, 0), (17, 52, 0), 7, 5, WHITE, 3)
    m.sphere((18, 56, 0), 5.5, WHITE, 2)
    m.paint(lambda X, Y, Z: (Y > 41) & (Y < 51) & (X > 5), ORANGE)
    m.cone((22.5, 56, 0), (28, 54.5, 0), 2.3, 0.4, YELLOW, 0.5)
    for c, r in (((14, 62, 0), 2.5), ((16.5, 63.8, 0), 2.9), ((19.2, 63.2, 0), 2.7), ((21.5, 61.6, 0), 2.2)):
        m.ell(c, (r, r, 1.4), RED, 1.2)
    m.ell((21.5, 50, 0), (2, 3.6, 1.4), RED, 1)
    feathers = [(0, GREEN, 0), (2.5, BLUE, 1), (-2.5, CYAN, 1), (4.5, ORANGE, 2), (-4.5, GREEN, 2)]
    for z, col, k in feathers:
        lift = 6 - 2 * k
        m.tube([(-12, 36, z * 0.5), (-18, 50 + lift, z), (-28, 57 + lift, z * 1.3), (-35, 48 + lift, z * 1.5),
                (-33, 38 + lift * 0.5, z * 1.6)], [3.2, 2.4, 0.8], col, 0.8)
    for s in (-1, 1):
        m.ell((-1, 33, 9.8 * s), (12, 7, 2.6), LGRAY, 1)
        m.ell((1, 22, 4.5 * s), (5, 5, 4), WHITE, 2)
        m.tube([(2, 18, 4.5 * s), (3, 10, 4.5 * s), (3, 2, 4.5 * s)], [2.4, 1.4, 1.2], YELLOW, 0.8)
        for dx, dz in ((6, 0), (4.5, 3), (4.5, -3), (-3.5, 0)):
            m.cone((3, 1.5, 4.5 * s), (3 + dx, 1, 4.5 * s + dz), 1.0, 0.5, YELLOW, 0.3)
    m.paint(lambda X, Y, Z: (np.abs(Z) > 11) & (np.sin(X * 1.1) > 0.75), CREAM)  # feather rows on the wings
    for s in (-1, 1):
        m.cone((2.6, 5, 4.5 * s), (0.5, 5.3, 4.5 * s), 0.6, 0.2, YELLOW, 0.2)  # spurs
    for z, col in ((1.2, BLUE), (-1.2, GREEN)):
        m.tube([(-12, 36, z), (-16, 54, z), (-24, 64, z * 1.5), (-32, 60, z * 2), (-36, 50, z * 2.2)], [2.4, 1.6, 0.6], col, 0.6)
    eyes(m, 20.4, 57.6, 4.5, 1.3, iris=YELLOW)
    return m


def dog():
    m = Model("dog")
    m.ell((0, 28, 0), (22, 10, 9.5), ORANGE)
    m.ell((16, 28, 0), (10, 12, 9.5), ORANGE, 5)
    m.cone((18, 34, 0), (26, 42, 0), 8, 7, ORANGE, 3)
    m.sphere((28, 45, 0), 8, ORANGE, 3)
    m.cone((32, 42.5, 0), (39, 41.5, 0), 4.6, 3, WHITE, 2)
    m.paint(sphere_mask((40.3, 42.3, 0), 1.6), GAP)
    for s in (-1, 1):
        m.ell((31, 41.5, 4 * s), (4, 3.8, 3.6), WHITE, 1.5)
        m.cone((25, 51, 4 * s), (25, 58.5, 5 * s), 3.6, 0.5, ORANGE, 1)
        leg(m, [(16, 20, 5 * s), (17, 10, 5 * s), (17, 3, 5 * s)], [3.6, 2.6, 2.4], ORANGE, (18.5, 1.8, 5 * s), (3.5, 1.8, 2.6), WHITE)
        leg(m, [(-16, 22, 5 * s), (-21, 12, 5 * s), (-17, 3, 5 * s)], [5.5, 3, 2.4], ORANGE, (-16.5, 1.8, 5 * s), (3.5, 1.8, 2.6), WHITE)
    m.tube([(-20, 34, 0), (-24, 43, 0), (-18, 49, 0), (-12, 45, 0), (-14, 41, 2)], [3.6, 3.2, 2], ORANGE, 1.5)
    m.paint(lambda X, Y, Z: (Y < 22.5) & (X > -14) & (X < 22), WHITE)
    m.paint(lambda X, Y, Z: (X > 21) & (Y < 37) & (Y > 18) & (np.abs(Z) < 7), WHITE)
    collar = [(22 + 6.2 * math.sin(a) * 0.35, 38.5 + 1.5 * math.cos(a), 7.6 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 19)]
    m.tube(collar, [1.2, 1.2], RED, 0.3, steps=2)
    m.sphere((24.3, 34.6, 0), 1.6, GOLD, 0.2)
    m.cone((38, 39.6, 0), (39.2, 36.8, 0), 1.3, 0.9, CORAL, 0.4)  # tongue
    eyes(m, 33.3, 47.2, 4.1, 1.5)
    return m


def pig():
    m = Model("pig")
    m.ell((0, 26, 0), (24, 15, 14), PINK)
    m.ell((24, 30, 0), (9, 10, 10), PINK, 5)
    m.cone((30, 28, 0), (36.5, 27.5, 0), 5.6, 4.8, PINK, 2)
    m.paint(lambda X, Y, Z: X > 37.4, MAGENTA)
    for s in (-1, 1):
        m.paint(sphere_mask((38.3, 28.5, 1.8 * s), 1.2), GAP)
        m.cone((22, 38, 6 * s), (28.5, 40.5, 9.5 * s), 3.6, 0.8, PINK, 1)
        for x in (14, -14):
            m.cone((x, 14, 8 * s), (x, 3, 8 * s), 4.2, 3.3, PINK, 2)
            m.ell((x + 0.5, 1.8, 8 * s), (3.4, 1.8, 3.4), MAGENTA, 1)
    helix = [(-24 - 1.1 * k, 31 + 2.2 * math.sin(k * 1.3), 2.2 * math.cos(k * 1.3)) for k in range(9)]
    m.tube(helix, [1.4, 0.9], PINK, 0.5)
    m.paint(lambda X, Y, Z: (Y < 1.8) & (np.abs(np.abs(Z) - 8) < 0.4), GAP)
    m.paint(lambda X, Y, Z: (Y < 15.5) & (Y > 11.5) & (X > -18) & (X < 18) & (np.abs(Z) < 9), CORAL)
    eyes(m, 31, 33.8, 5.6, 1.5)
    return m


ANIMALS = {f.__name__: f for f in (rat, ox, tiger, rabbit, dragon, snake, horse, goat, monkey, rooster, dog, pig)}
TARGET = {"dragon": 17000}
DEFAULT_TARGET = 15000


# ------------------------------------------------------------------------------------------------ previews
def view(data, yaw, pitch, size):
    pts = np.array(data["points"], float)
    cols = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in data["colors"]]
    xyz = pts[:, :3] - pts[:, :3].mean(axis=0)
    a, b = math.radians(yaw), math.radians(pitch)
    # model z is the animal's right; turn so +x (the nose) swings toward the viewer by `yaw`
    x = xyz[:, 0] * math.cos(a) + xyz[:, 2] * math.sin(a)
    zf = -xyz[:, 0] * math.sin(a) + xyz[:, 2] * math.cos(a)
    y = xyz[:, 1] * math.cos(b) - zf * math.sin(b)
    depth = xyz[:, 1] * math.sin(b) + zf * math.cos(b)
    span = max(np.ptp(x), np.ptp(y)) * 1.08
    s = size / span
    im = Image.new("RGB", (size, size), (6, 8, 18))
    d = ImageDraw.Draw(im)
    order = np.argsort(-depth)
    dmin, dmax = depth.min(), depth.max()
    for i in order:
        u, v = size / 2 + x[i] * s, size / 2 - y[i] * s
        f = 0.45 + 0.55 * (1 - (depth[i] - dmin) / max(1e-6, dmax - dmin))
        c = tuple(int(ch * f) for ch in cols[int(pts[i, 3])])
        d.ellipse((u - 0.8, v - 0.8, u + 0.8, v + 0.8), fill=c)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(ANIMALS)
    tiles = []
    for name in names:
        m = ANIMALS[name]()
        I, J, K, col, tone, h = m.build(TARGET.get(name, DEFAULT_TARGET))
        data = sculpt.save(os.path.join(OUT, name + ".json"), HEX, I, J, K, col, tone)
        print(f"{name}: {len(data['points'])} stars, grid {data['w']}x{data['h']}x{data['d']}, step {h:.2f}, colours {data['colors']}")
        tiles.append((name, [view(data, yw, p, 300) for yw, p in ((0, 0), (35, 18), (75, 10))]))
    for sheet in range(0, len(tiles), 6):
        part = tiles[sheet:sheet + 6]
        im = Image.new("RGB", (900, 300 * len(part)), (0, 0, 0))
        dr = ImageDraw.Draw(im)
        for r, (name, views) in enumerate(part):
            for c, v in enumerate(views):
                im.paste(v, (c * 300, r * 300))
            dr.text((6, r * 300 + 4), name, fill=(255, 255, 0))
        im.save(os.path.join(OUT, f"preview3d_{sheet // 6}.png"))


if __name__ == "__main__":
    main()
