"""A small signed-distance-field sculptor for 3D firework shells.

Parts (ellipsoids, round cones, tubes along curves) blend smoothly into each other; each part has a colour, or a
function that picks a colour by position. The finished model is sampled on a voxel grid and its surface becomes
the shell's stars, so the stars sit evenly over the skin of the model.

Axes: x forward (where the animal faces), y up, z to the animal's right.
"""
import json
import math

import numpy as np

GAP = -1  # a colour that leaves no star: eyes, stripes and other dark marks become holes in the shell


def _smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


class Part:
    def __init__(self, lo, hi, sdf, color, blend, carve=False):
        self.lo, self.hi, self.sdf, self.color, self.blend, self.carve = lo, hi, sdf, color, blend, carve


class Model:
    def __init__(self, name):
        self.name = name
        self.parts = []
        self.paints = []

    # ---------------------------------------------------------------- primitives
    def ell(self, c, r, color, blend=2.0):
        c, r = np.array(c, float), np.array(r, float)

        def sdf(X, Y, Z):
            px, py, pz = (X - c[0]) / r[0], (Y - c[1]) / r[1], (Z - c[2]) / r[2]
            k0 = np.sqrt(px * px + py * py + pz * pz)
            k1 = np.sqrt((px / r[0]) ** 2 + (py / r[1]) ** 2 + (pz / r[2]) ** 2)
            return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)

        self.parts.append(Part(c - r, c + r, sdf, color, blend))
        return self

    def sphere(self, c, r, color, blend=2.0):
        return self.ell(c, (r, r, r), color, blend)

    def cone(self, a, b, ra, rb, color, blend=2.0, carve=False):
        """A round cone from a (radius ra) to b (radius rb): limbs, horns, snouts."""
        a, b = np.array(a, float), np.array(b, float)
        ba = b - a
        l2 = float(ba @ ba)
        if l2 < 1e-9:
            return self.sphere(a, max(ra, rb), color, blend)
        rr = ra - rb
        a2 = l2 - rr * rr
        il2 = 1.0 / l2

        def sdf(X, Y, Z):
            pax, pay, paz = X - a[0], Y - a[1], Z - a[2]
            y = pax * ba[0] + pay * ba[1] + paz * ba[2]
            z = y - l2
            qx, qy, qz = pax * l2 - y * ba[0], pay * l2 - y * ba[1], paz * l2 - y * ba[2]
            x2 = qx * qx + qy * qy + qz * qz
            y2 = y * y * l2
            z2 = z * z * l2
            k = math.copysign(1.0, rr) * rr * rr * x2 if rr != 0 else np.zeros_like(x2)
            mid = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - ra
            out = np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - ra, mid)
            return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - rb, out)

        r = max(ra, rb)
        self.parts.append(Part(np.minimum(a, b) - r, np.maximum(a, b) + r, sdf, color, blend, carve))
        return self

    def tube(self, pts, radii, color, blend=1.0, steps=6):
        """A tube through control points (Catmull-Rom), radius interpolated along it. color may be
        fn(i, n, centre, radius) -> colour or fn(X, Y, Z) per point via a callable returning a function."""
        pts = [np.array(p, float) for p in pts]
        n = len(pts)
        samples = []
        for i in range(n - 1):
            p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
            for s in range(steps):
                u = s / steps
                q = 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
                samples.append(q)
        samples.append(pts[-1])
        m = len(samples)
        rad = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(radii)), radii)
        for i in range(m - 1):
            col = color(i, m - 1, samples[i], rad[i]) if callable(color) and getattr(color, "per_segment", False) else color
            self.cone(samples[i], samples[i + 1], rad[i], rad[i + 1], col, blend)
        return samples, rad

    def carve(self, c, r):
        """Cut a sphere out of the model (a mouth, a socket)."""
        c = np.array(c, float)
        r = float(r)

        def sdf(X, Y, Z):
            return np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - r

        self.parts.append(Part(c - r, c + r, sdf, GAP, 0.0, carve=True))
        return self

    def paint(self, fn, color):
        """Recolour the surface where fn(X, Y, Z) is true; GAP removes the stars there."""
        self.paints.append((fn, color))
        return self

    def mirror(self, fn):
        """Call fn(side) for side = -1 and +1: legs, ears, eyes."""
        for s in (-1, 1):
            fn(s)
        return self

    # ---------------------------------------------------------------- sampling
    def sample(self, h):
        lo = np.min([p.lo for p in self.parts if not p.carve], axis=0) - 3
        hi = np.max([p.hi for p in self.parts if not p.carve], axis=0) + 3
        nx, ny, nz = (np.ceil((hi - lo) / h).astype(int) + 1)
        xs, ys, zs = lo[0] + np.arange(nx) * h, lo[1] + np.arange(ny) * h, lo[2] + np.arange(nz) * h
        D = np.full((nx, ny, nz), 1e9, np.float32)
        Dr = np.full((nx, ny, nz), 1e9, np.float32)
        C = np.zeros((nx, ny, nz), np.int16)
        for p in self.parts:
            pad = p.blend + 2 * h
            i0 = max(0, int((p.lo[0] - pad - lo[0]) / h)); i1 = min(nx, int((p.hi[0] + pad - lo[0]) / h) + 2)
            j0 = max(0, int((p.lo[1] - pad - lo[1]) / h)); j1 = min(ny, int((p.hi[1] + pad - lo[1]) / h) + 2)
            k0 = max(0, int((p.lo[2] - pad - lo[2]) / h)); k1 = min(nz, int((p.hi[2] + pad - lo[2]) / h) + 2)
            if i0 >= i1 or j0 >= j1 or k0 >= k1:
                continue
            X, Y, Z = np.meshgrid(xs[i0:i1], ys[j0:j1], zs[k0:k1], indexing="ij")
            d = p.sdf(X, Y, Z).astype(np.float32)
            sl = (slice(i0, i1), slice(j0, j1), slice(k0, k1))
            if p.carve:
                D[sl] = np.maximum(D[sl], -d)
                continue
            col = p.color(X, Y, Z) if callable(p.color) else np.full(d.shape, p.color, np.int16)
            nearer = d < Dr[sl]
            C[sl] = np.where(nearer, col, C[sl])
            Dr[sl] = np.minimum(Dr[sl], d)
            D[sl] = _smin(D[sl], d, p.blend)
        inside = D <= 0
        pad = np.pad(inside, 1, constant_values=False)
        full = (pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1]
                & pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2])
        surf = inside & ~full
        I, J, K = np.nonzero(surf)
        X, Y, Z = xs[I], ys[J], zs[K]
        col = C[I, J, K].astype(int)
        for fn, c in self.paints:
            col = np.where(fn(X, Y, Z), c, col)
        # surface normals from the distance field, for baked light and shade
        Dc = np.clip(D, -4 * h, 4 * h)
        gx, gy, gz = np.gradient(Dc)
        n = np.stack([gx[I, J, K], gy[I, J, K], gz[I, J, K]], axis=1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        tone = shade(n)
        keep = col != GAP
        return I[keep], J[keep], K[keep], col[keep], tone[keep]

    def build(self, target=7000, h=1.0):
        """Samples at the grid step that gives about `target` stars."""
        for _ in range(5):
            I, J, K, col, tone = self.sample(h)
            n = len(I)
            if abs(n - target) < target * 0.06:
                break
            h *= math.sqrt(n / target)
        return I, J, K, col, tone, h


# light from above, a little toward the viewer's left and front (the viewer looks along +z, the model's right side)
LIGHT = np.array([-0.35, 0.8, -0.5]) / np.linalg.norm([-0.35, 0.8, -0.5])
TONES = (0.6, 0.86, 1.12)  # shadow, mid, lit


def shade(normals):
    """0 = in shadow, 1 = mid, 2 = lit, from how a surface faces the light."""
    d = normals @ LIGHT
    return np.where(d > 0.35, 2, np.where(d > -0.25, 1, 0))


def toned(hex_color, tone):
    r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
    if max(r, g, b) < 40:  # black stays black
        return hex_color
    f = TONES[tone]
    if f > 1:  # lighten toward white so bright colours keep their hue
        r, g, b = (int(c + (255 - c) * (f - 1) * 1.6) for c in (r, g, b))
    else:
        r, g, b = (int(c * f) for c in (r, g, b))
    return "#%02X%02X%02X" % tuple(max(0, min(255, c)) for c in (r, g, b))


def save(path, colors, I, J, K, col, tone=None):
    """{"colors", "points": [[x, y, z, colour]]} with y up and z to the model's right. `colors` are "#rrggbb" base
    colours; with `tone`, each point gets its base colour lit or shaded."""
    if tone is None:
        tone = np.ones(len(I), int)
    keys = sorted(set(zip(col.tolist(), tone.tolist())))
    remap = {k: i for i, k in enumerate(keys)}
    pts = [[int(i), int(j), int(k), remap[(int(c), int(t))]] for i, j, k, c, t in zip(I, J, K, col, tone)]
    I0, J0, K0 = int(np.min(I)), int(np.min(J)), int(np.min(K))
    for p in pts:
        p[0] -= I0; p[1] -= J0; p[2] -= K0
    data = {"w": int(np.max(I)) - I0 + 1, "h": int(np.max(J)) - J0 + 1, "d": int(np.max(K)) - K0 + 1,
            "colors": [toned(colors[c], t) for c, t in keys], "points": pts}
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    return data


class Points:
    """Shapes drawn as lines, filled triangles and dotted surfaces rather than solids: lattices, wireframes, arcs.
    Points are snapped to a grid of `step` and merged; each may carry a normal for shading."""

    def __init__(self, step=1.0):
        self.step = step
        self.cells = {}

    def put(self, p, color, normal=None, two_sided=False, over=True):
        """`two_sided`: a thin sheet, lit from whichever side faces the light. `over=False` keeps what is there."""
        k = tuple(int(round(v / self.step)) for v in p)
        if not over and k in self.cells:
            return
        if color == GAP:
            self.cells.pop(k, None)
            return
        if normal is not None and two_sided and np.dot(normal, LIGHT) < 0:
            normal = -np.asarray(normal, float)
        t = 1 if normal is None else int(shade(np.array([normal]))[0])
        self.cells[k] = (color, t)

    def line(self, a, b, color, width=0.0):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(np.linalg.norm(b - a) / (self.step * 0.7)))
        for i in range(n + 1):
            p = a + (b - a) * i / n
            if width > 0:
                self.ball(p, width, color)
            else:
                self.put(p, color)

    def ball(self, c, r, color):
        """A small solid-looking sphere (its surface)."""
        c = np.array(c, float)
        m = max(6, int(4 * math.pi * r * r / (self.step * self.step) * 1.2))
        g = math.pi * (3 - math.sqrt(5))
        for i in range(m):
            y = 1 - 2 * (i + 0.5) / m
            rr = math.sqrt(1 - y * y)
            v = np.array([rr * math.cos(g * i), y, rr * math.sin(g * i)])
            self.put(c + v * r, color, v)

    def tri(self, a, b, c, color, edge=None):
        """A filled triangle, shaded by its facing; `edge` colours its outline."""
        a, b, c = (np.array(v, float) for v in (a, b, c))
        nrm = np.cross(b - a, c - a)
        nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
        if nrm @ LIGHT < 0:
            nrm = -nrm  # paper is lit from whichever side faces the light
        n = max(1, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / (self.step * 0.7)))
        for i in range(n + 1):
            for j in range(n + 1 - i):
                p = a + (b - a) * (i / n) + (c - a) * (j / n)
                self.put(p, color, nrm)
        if edge is not None:
            for u, v in ((a, b), (b, c), (c, a)):
                self.line(u, v, edge)

    def arrays(self):
        ks = list(self.cells)
        I = np.array([k[0] for k in ks]); J = np.array([k[1] for k in ks]); K = np.array([k[2] for k in ks])
        col = np.array([self.cells[k][0] for k in ks]); tone = np.array([self.cells[k][1] for k in ks])
        return I, J, K, col, tone
