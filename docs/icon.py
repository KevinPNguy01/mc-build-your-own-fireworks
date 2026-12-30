"""Draws the mod's round icon: Minecraft's firework rocket in front of a ball burst, on a black night sky.

Run: python docs/icon.py <out folder>    writes icon_1024.png, icon_512.png, icon_256.png and icon_128.png
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

N = 2048                      # drawn at twice the largest size, then shrunk
C, R = N / 2, N * 0.462       # the circle
RED, WHITE, FUSE = (222, 44, 44), (248, 246, 242), (92, 52, 30)
BURST = [(255, 250, 225), (255, 214, 92), (255, 150, 36)]     # the ball, from the middle out


def mix(a, b, k): return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def rocket():
    """{(x, y, z): colour}, y up the rocket."""
    rnd, v = random.Random(4), {}
    def box(x0, x1, y0, y1, z0, z1, colour, rough=0.05):
        for x in range(x0, x1):
            for y in range(y0, y1):
                for z in range(z0, z1):
                    c = colour(x, y, z) if callable(colour) else colour
                    v[x, y, z] = mix(c, (0, 0, 0) if rnd.random() < 0.5 else (255, 255, 255), rnd.random() * rough * 2)
    box(-1, 2, 0, 8, -1, 2, lambda x, y, z: WHITE if (y - x + z) % 4 < 2 else RED, 0.03)       # tube, slanted stripes
    box(-2, 3, 8, 10, -2, 3, RED)                                                               # stepped tip
    box(-1, 2, 10, 12, -1, 2, RED)
    box(0, 1, 12, 14, 0, 1, RED)
    for x, y in ((1, -1), (2, -2), (3, -3), (4, -3), (5, -2)): box(x, x + 1, y, y + 1, 0, 1, FUSE) # curled fuse
    return v


def project(tilt, turn, nod):
    a, b, c = (math.radians(d) for d in (turn, nod, tilt))
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), math.sin(c), 0], [-math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return rz @ rx @ ry


FACES = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
         (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}
SHADE = {(1, 0, 0): 0.62, (-1, 0, 0): 0.62, (0, 1, 0): 1.12, (0, -1, 0): 0.5, (0, 0, 1): 1.0, (0, 0, -1): 1.0}


def solid(voxels, m, unit, at):
    """The blocks as a picture: only the faces that show, far ones first."""
    im, faces = Image.new("RGBA", (N, N)), []
    for p, colour in voxels.items():
        for n, corners in FACES.items():
            if (m @ n)[2] <= 1e-6 or tuple(np.add(p, n)) in voxels: continue
            q = [m @ np.add(p, c) for c in corners]
            k = SHADE[n]
            faces.append((sum(c[2] for c in q), [(at[0] + c[0] * unit, at[1] - c[1] * unit) for c in q],
                          mix(colour, (255, 255, 255), k - 1) if k > 1 else mix((34, 12, 52), colour, k)))
    d = ImageDraw.Draw(im)
    for _, q, colour in sorted(faces, key=lambda f: f[0]):
        d.polygon(q, fill=colour + (255,), outline=colour + (255,), width=2)
    return im


def disc():
    """Black night sky, with a few faint stars."""
    y, x = np.mgrid[0:N, 0:N]
    k = np.clip((y - C + R) / (2 * R), 0, 1)[..., None]
    im = Image.fromarray((np.array((5, 6, 12)) * (1 - k) + np.array((15, 17, 32)) * k).astype(np.uint8)).convert("RGBA")
    over, rnd = Image.new("RGBA", (N, N)), random.Random(11); d = ImageDraw.Draw(over)
    for _ in range(60):
        x, y, h = rnd.random() * N, rnd.random() * N, N * rnd.choice((0.0016, 0.0020, 0.0028))
        d.rectangle([x - h, y - h, x + h, y + h], fill=(215, 225, 255, rnd.randint(90, 170)))
    return Image.alpha_composite(im, over)


def ball(at, size, colours=BURST):
    """A round burst: streaks of square sparks thrown out evenly over a ball, seen from the front."""
    im = Image.new("RGBA", (N, N)); d = ImageDraw.Draw(im)
    def ring(count, r0, r1, big, turn):
        for i in range(count):
            a = 2 * math.pi * (i + turn) / count; ca, sa = math.cos(a), math.sin(a)
            def slab(k0, k1, w, c):
                q = [(at[0] + size * k * ca - v * w * N * sa, at[1] + size * k * sa + v * w * N * ca) for k, v in ((k0, -1), (k1, -1), (k1, 1), (k0, 1))]
                d.polygon(q, fill=c + (255,))
            for j in range(5):                                                       # the trail, wider and brighter outward
                t = j / 4; k = r0 + (r1 - r0) * j / 5
                slab(k, k + (r1 - r0) / 5 + 0.002, big * (0.22 + 0.33 * t), mix((60, 22, 10), colours[2], 0.35 + 0.65 * t))
            head = big * N / size
            slab(r1, r1 + head * 2, big, colours[1])                                 # the square spark at its head
            slab(r1 + head * 0.5, r1 + head * 1.5, big * 0.5, colours[0])
    ring(20, 0.30, 0.93, 0.0165, 0)          # the rim of the ball
    ring(20, 0.24, 0.68, 0.0125, 0.5)        # those thrown partly toward us look shorter
    glow = im.filter(ImageFilter.GaussianBlur(N * 0.028))
    glow.putalpha(glow.getchannel("A").point(lambda v: min(255, int(v * 1.15))))
    return Image.alpha_composite(glow, im)


def grown(mask, px):
    """The mask, px wider all round."""
    out = mask
    for i in range(72):
        a = 2 * math.pi * i / 72
        out = ImageChops.lighter(out, ImageChops.offset(mask, round(px * math.cos(a)), round(px * math.sin(a))))
    return out.filter(ImageFilter.GaussianBlur(N * 0.003)).point(lambda v: max(0, min(255, (v - 96) * 4)))


def icon(colours=BURST):
    ring = Image.new("L", (N, N)); ImageDraw.Draw(ring).ellipse([C - R, C - R, C + R, C + R], fill=255)
    back = Image.alpha_composite(disc(), ball((N * 0.53, N * 0.47), N * 0.40, colours))
    im = Image.new("RGBA", (N, N)); im.paste(back, (0, 0), ring)
    m = project(tilt=38, turn=-36, nod=17)
    unit, mid = N * 0.0475, m @ (0.9, 6, 0.5)
    ship = solid(rocket(), m, unit, (N * 0.485 - mid[0] * unit, N * 0.52 + mid[1] * unit))
    edge = grown(ship.getchannel("A"), N * 0.021)
    shadow = ImageChops.multiply(ImageChops.offset(edge, round(N * 0.012), round(N * 0.022)).filter(ImageFilter.GaussianBlur(N * 0.012)), ring)
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (N, N), c) for c in (10, 8, 40)] + [shadow.point(lambda v: int(v * 0.55))]))
    white = Image.new("RGBA", (N, N), (255, 255, 255, 255)); white.putalpha(edge)
    return Image.alpha_composite(Image.alpha_composite(im, white), ship)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    big = icon()
    for n in (1024, 512, 256, 128): big.resize((n, n), Image.LANCZOS).save(os.path.join(out, f"icon_{n}.png"), optimize=True)
