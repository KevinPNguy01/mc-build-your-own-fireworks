"""Writes cine/wwy.json: the shot list for the fireworks scene, recreated in the Tokyo world.

Five shots follow the camera work of the scene; positions are world blocks (x east, z south, y up; sea level
y = -96). Every burst is matched to one in the reference footage: when it bursts, where it sits on screen at a
reference moment (u, v: 0..1 from the top left), and how big it looks there (r: radius as a fraction of the frame
width). `roto` turns that back into a world position through this shot's camera, at a chosen distance.
A few bursts are swapped for 3D zodiac animals of the same size and place.

Run: python cine/make_wwy.py
"""
import functools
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
    # The film's stars brake hard and then keep creeping outward for their whole life (its big shell doubles its radius
    # from 0.5 s to 5 s), each with a glowing tail (streak longer than the life), and only sag near the end. So they
    # move under air drag (coast: covered share of the way = ln(1 + coast n) / ln(1 + coast coast_ticks) after n
    # ticks; the shell's radius R is where they are at coast_ticks). They start to fall only after `sink_after` of the
    # life, at most `sink` of R per second, slower than their late outward drift (~0.08 R/s), so they curve down at
    # the end rather than drop (make_wwy.shell sets the fall per shell from R). The mod's friction stopped stars dead;
    # gravity from the start made them sag by ~1.3 s; a faster fall, or drag on it, made them drop straight down.
    # chrysanthemums: stars with long fading tails
    "chrys": {"shape": "peony", "stars": 260, "star": 0.4, "streak": 100, "streak_life": 14, "life": 4.4,
              "coast": 0.8, "coast_ticks": 30, "sink": 0.05, "sink_after": 0.6, "rise": 1.6, "climb": 140},
    # a fly-through: the camera passes inside it
    "pass": {"shape": "peony", "stars": 260, "star": 0.3, "streak": 60, "streak_life": 12, "life": 4.2,
             "coast": 0.8, "coast_ticks": 26, "sink": 0.04, "sink_after": 0.6, "rise": 1.2, "climb": 90},
    # small distant shells
    "small": {"shape": "peony", "stars": 120, "star": 0.4, "streak": 80, "streak_life": 12, "life": 3.6,
              "coast": 0.8, "coast_ticks": 26, "sink": 0.05, "sink_after": 0.6, "rise": 1.6, "climb": 140},
    # twinkling (strobe) shells: they open with short streaks, then their stars blink out in the shell's colour
    # (36 bare stars two pixels wide used to be all there was: the shell's own smoke outshone them)
    "dots": {"shape": "peony", "stars": 150, "star": 1.1, "twinkle": True, "streak": 44, "streak_life": 10,
             "life": 3.4, "coast": 0.8, "coast_ticks": 26, "sink": 0.05, "sink_after": 0.6, "rise": 1.5, "climb": 120},
    # the same without streaks, big and few: the telephoto close-up
    "beads": {"shape": "peony", "stars": 70, "star": 4.5, "twinkle": True, "life": 3.6, "rise": 1.5, "climb": 120},
    # a few fat comets with long tails (the close-up)
    "comet": {"shape": "peony", "stars": 16, "star": 7.0, "streak": 30, "streak_life": 26, "life": 4.0,
              "drag": 0.94, "rise": 1.0, "climb": 100},
    # falling embers, slow and long-lived
    "embers": {"shape": "peony", "stars": 90, "star": 0.45, "streak": 3, "streak_life": 4, "life": 5.0,
               "drag": 0.93, "gravity": 0.6, "rise": 1.2, "climb": 100},
    # shaped shells: they brake into shape and then keep growing gently (to ~1.26x by the end) like the shells around
    # them, live as long, and from 70% of their life come apart: star by star over about a second, each keeps drifting,
    # grows a short tail and burns out ~1.2 s later, so the shape thins away where it is. They never sink (any droop
    # read as the shape suddenly falling): no gravity, sink_max 0
    "figure": {"star": 0.4, "life": 4.8, "rise": 1.6, "climb": 140, "coast": 3.0, "coast_ticks": 30,
               "dissolve_at": 0.7, "dissolve_tail": 6,
               "gravity": 0, "sink_max": 0},
}
# expansion: a star covers this share of its way out after dt seconds (velocity kept per tick = drag)
DEFAULT_DRAG = 0.91


def grow(dt, drag=DEFAULT_DRAG, coast=None, coast_ticks=30):
    n = max(1.0, dt * 20)
    if coast:
        return math.log(1 + coast * n) / math.log(1 + coast * coast_ticks)
    return 1 - drag ** n


def spec(use, kw):
    """The motion settings of a shell: its own, else its template's."""
    t = SHELLS[use]
    return {k: kw.get(k, t.get(k, d)) for k, d in (("drag", DEFAULT_DRAG), ("coast", None), ("coast_ticks", 30))}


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


def roto(keys, t, tref, u, v, r, dist=None, R=None, drag=DEFAULT_DRAG, coast=None, coast_ticks=30):
    """World position and final radius of a burst at t that looks r (radius / frame width) at screen (u, v) at tref.
    Give the distance (dist) or the final radius (R); the other follows."""
    p, f, rt, up, tx, ty = basis(keys, tref)
    d = _norm([f[j] + rt[j] * (2 * u - 1) * tx + up[j] * (1 - 2 * v) * ty for j in range(3)])
    g = grow(tref - t, drag, coast, coast_ticks)
    width = lambda D: 2 * D * tx  # frame width in blocks at distance D
    if dist is None:
        dist = R * g / (r * width(1))
    if R is None:
        R = r * width(dist) / g
    return [p[j] + d[j] * dist for j in range(3)], R


# ---------------------------------------------------------------- film camera motion
# Measured from the film (optical flow, cine/motion notes in PROGRESS.md): for each matched shot, the camera's pan
# right and tilt up as screen movement ("degrees" of a 50-degree-wide frame) and its zoom (frame scale), at 0, 25,
# 50, 75 and 100 % of the shot.
FILM_MOTION = {
    "01": [[0, 0, 1], [0.34, 0, 1], [0.72, 0.01, 1], [1.07, 0.01, 1], [1.44, 0.02, 1]],
    "03": [[0, 0, 1], [0.01, 0.89, 1], [0, 1.82, 1.01], [-0.02, 2.77, 1.01], [-0.03, 3.76, 1.01]],
    "05": [[0, 0, 1], [0.02, 0.81, 0.95], [0.05, 1.5, 0.91], [0.06, 2.07, 0.87], [0.06, 2.54, 0.83]],
    "06": [[0, 0, 1], [1.49, 0.6, 0.94], [2.9, 1.18, 0.88], [4.16, 1.71, 0.84], [5.34, 2.19, 0.8]],
    "18": [[0, 0, 1], [0.66, -0.18, 0.98], [1.27, -0.32, 0.96], [1.85, -0.48, 0.95], [2.46, -0.65, 0.93]],
}


def film_cam(p, look, fov, dur, curve):
    """Keys that turn and zoom a fixed camera the way the film's camera moves (curve: FILM_MOTION entry)."""
    f0 = _norm([look[j] - p[j] for j in range(3)])
    yaw0 = math.atan2(f0[0], f0[2])  # Minecraft: 0 = south (+z), increasing toward -x? computed consistently below
    pitch0 = math.asin(f0[1])
    th = math.tan(math.radians(fov) / 2) * ASPECT  # our half-width tangent
    unit = 2 * math.tan(math.radians(25))  # the measurement's frame width, in tangent units
    keys = []
    for k, (yu, tu, zoom) in enumerate(curve):
        a = math.atan(math.tan(math.radians(yu)) / unit * 2 * th)  # pan right, radians
        b = math.atan(math.tan(math.radians(tu)) / unit * 2 * th)  # tilt up
        # screen right is r = (-f.z, 0, f.x): turning right moves the forward vector toward r
        fx, fz = f0[0], f0[2]
        h = math.hypot(fx, fz)
        hx, hz = fx / h, fz / h
        rx, rz = -hz, hx
        nx, nz = hx * math.cos(a) + rx * math.sin(a), hz * math.cos(a) + rz * math.sin(a)
        pit = pitch0 + b
        d = [nx * math.cos(pit), math.sin(pit), nz * math.cos(pit)]
        fv = 2 * math.degrees(math.atan(math.tan(math.radians(fov) / 2) / zoom))
        keys.append({"t": round(dur * k / (len(curve) - 1), 3), "p": list(p),
                     "look": [round(p[j] + d[j] * 1000, 1) for j in range(3)], "fov": round(fv, 2)})
    return keys


def move_cam(p, look, fov, dur, curve, D, rot=0.5):
    """Like film_cam, but the camera really moves: the film's pan and tilt become a truck and a crane (half of the
    turn is kept), and its zoom a dolly, with the fov fixed. D is the distance of the subject the move is sized for."""
    base = film_cam(p, look, fov, dur, curve)
    f0 = _norm([look[j] - p[j] for j in range(3)])
    h = math.hypot(f0[0], f0[2])
    right = (-f0[2] / h, 0.0, f0[0] / h)
    keys = []
    for k, (key, (yu, tu, zoom)) in enumerate(zip(base, curve)):
        d = _norm([key["look"][j] - p[j] for j in range(3)])
        yaw = math.atan2(d[0] * right[0] + d[2] * right[2], d[0] * f0[0] + d[2] * f0[2])  # turn right, radians
        tilt = math.asin(d[1]) - math.asin(f0[1])
        side, rise = D * math.tan(yaw), D * math.tan(tilt)
        fwd = D * (1 - 1 / zoom)  # zoom in = move closer
        off = [right[j] * side + (0, 1, 0)[j] * rise + f0[j] * fwd for j in range(3)]
        q = [round(p[j] + off[j], 2) for j in range(3)]
        lk = [look[j] + off[j] for j in range(3)]
        # keep part of the turn so the framing still follows the film
        lk = [round(lk[j] + (key["look"][j] - look[j]) * rot * 0, 1) for j in range(3)]
        dl = _norm([key["look"][j] - p[j] for j in range(3)])
        dist = math.dist(p, look)
        lk = [round(q[j] + (f0[j] * (1 - rot) + dl[j] * rot) * dist, 1) for j in range(3)]
        keys.append({"t": key["t"], "p": q, "look": lk, "fov": fov})
    return keys


def orbit_cam(target, bearing0, bearing1, dist, height, dur, fov, steps=6):
    """A camera circling a ground target while looking down at it: the ground turns in the frame (helicopter)."""
    keys = []
    for k in range(steps + 1):
        b = bearing0 + (bearing1 - bearing0) * k / steps
        q = orbit(target[0], target[2], b, dist, height, ground=target[1])
        keys.append({"t": round(dur * k / steps, 3), "p": q, "look": list(target), "fov": fov})
    return keys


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
    sp = spec(use, kw)
    sink = kw.get("sink", SHELLS[use].get("sink"))
    if sp["coast"] and sink and "gravity" not in kw:
        # a coasting star sinks at most sink * R per second, reached a second after its fall starts (vanilla gravity
        # pulls 0.004 blocks/tick^2 per unit)
        vmax = sink * R / 20
        d["sink_max"] = round(vmax, 4)
        d["gravity"] = round(vmax / 20 / 0.004, 3)
    return d


# A shaped shell gets about one star every SPACING_PX pixels across its on-screen width: small shapes are resampled to
# fewer, bigger stars rather than clumping, big ones keep their detail. Stars are about half a cell wide.
SPACING_PX = 3.5
FRAME_W = 1920


@functools.lru_cache(None)
def shape_meta(file):
    with open(os.path.join(HERE, file)) as fh:
        meta = json.load(fh)
    return {"w": meta["w"], "h": meta["h"], "d": meta.get("d", meta["w"])}


def zodiac(t, at, name, width, yaw=0, px=None, **kw):
    """A 3D shape (a zodiac animal from cine/zodiac3d.py or a showcase shape from cine/shapes3d.py) about `width`
    blocks across. `yaw` turns its nose toward the camera; `pitch` (nose up) and `roll` (bank) tilt it first."""
    file = f"shapes/{name}.json"
    meta = shape_meta(file)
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
    at, R = roto(keys, t, tref, u, v, r, dist=dist, **spec(use, kw))
    return shell(use, t, at, R, colors, **kw)


def Z_(keys, t, tref, u, v, r, dist, name, **kw):
    """A shaped shell standing in for one of the film's bursts (same time, place and size, never an extra one): it
    looks 2r of the frame width across at tref."""
    at, _ = roto(keys, t, tref, u, v, r, dist=dist)
    tx = basis(keys, tref)[4]
    return zodiac(t, at, name, 2 * r * 2 * dist * tx, px=2 * r * FRAME_W, **kw)


def screen(keys, t, X):
    """Where world point X sits on screen at t: (u, v, depth, half-width tangent, half-height tangent), or None."""
    p, f, rt, up, tx, ty = basis(keys, t)
    d = [X[j] - p[j] for j in range(3)]
    z = sum(d[j] * f[j] for j in range(3))
    if z <= 1:
        return None
    return (0.5 + sum(d[j] * rt[j] for j in range(3)) / (z * tx) / 2,
            0.5 - sum(d[j] * up[j] for j in range(3)) / (z * ty) / 2, z, tx, ty)


def horizon(keys, t):
    """Screen height (v) of the horizon at t: below it a shape is seen against the ground, as if stuck in the city."""
    p, f, _, _, _, _ = basis(keys, t)
    h = math.hypot(f[0], f[2])
    return screen(keys, t, [p[0] + f[0] / h * 1e6, p[1], p[2] + f[2] / h * 1e6])[1]


def boxes(keys, dur, fw):
    """A shaped shell's screen box (u0, u1, v0, v1) per film frame of its life, from 0.4 s after it bursts. Its width
    is the larger of the shape's width and depth, as it may be turned."""
    meta = shape_meta(fw["file"])
    hw, hh = fw["scale"] * max(meta["w"], meta["d"]) / 2, fw["scale"] * meta["h"] / 2
    # each star lives 10% longer or shorter than the shell's life, and fades over its last part: allow the longest
    t0, life = fw["t"], 1.15 * fw.get("life", SHELLS["figure"]["life"])
    out = {}
    for n in range(math.ceil((t0 + 0.4) * 24), math.ceil(min(t0 + life, dur) * 24)):
        q = screen(keys, n / 24, fw["at"])
        g = grow(n / 24 - t0, **spec("figure", fw))
        if n / 24 - t0 > 0.7 * life / 1.15:  # coming apart at the end: the stars trail as they drift, ~15% more room
            g *= 1 + 0.15 * min(1.0, (n / 24 - t0 - 0.7 * life / 1.15) / (0.45 * life / 1.15))
        if q:
            u, v, z, tx, ty = q
            du, dv = g * hw / (z * 2 * tx), g * hh / (z * 2 * ty)
            out[n] = (u - du, u + du, v - dv, v + dv)
        else:
            out[n] = None
    return out


def in_frame(keys, dur, fw, margin=0.015):
    """Share of a shaped shell's life (from 0.4 s after it bursts) that its whole box is on screen."""
    bx = boxes(keys, dur, fw)
    good = sum(1 for b in bx.values() if b and margin < b[0] and b[1] < 1 - margin and margin < b[2] and b[3] < 1 - margin)
    return good / max(1, len(bx))


def crowding(bx, others):
    """Share of these frames in which the box overlaps another live shape's box (more than a sliver)."""
    hit = 0
    for n, b in bx.items():
        if not b:
            continue
        for o in others:
            c = o.get(n)
            if not c:
                continue
            w = min(b[1], c[1]) - max(b[0], c[0])
            h = min(b[3], c[3]) - max(b[2], c[2])
            if w > 0 and h > 0 and w * h > 0.03 * min((b[1] - b[0]) * (b[3] - b[2]), (c[1] - c[0]) * (c[3] - c[2])):
                hit += 1
                break
    return hit / max(1, len(bx))


def tower_points(tx, tz, base=-63, height=333, foot=45):
    """Points along Tokyo Tower's axis with the tower's half-width there: shapes must not sit on it."""
    return [([tx, base + h, tz], foot * (1 - h / height) ** 1.6 + 4) for h in range(0, height + 1, 12)]


def building_points(x, z, half, top, base=-60):
    """Points up a building's axis with its half-width: shapes must not sit on it, in it or half behind it."""
    return [([x, y, z], half) for y in range(base, top + 1, 12)]


def hits(keys, bx, avoid):
    """Share of frames in which the screen box covers any of the `avoid` points (world point, radius)."""
    hit = 0
    for n, b in bx.items():
        if not b:
            continue
        for X, rad in avoid:
            q = screen(keys, n / 24, X)
            if not q:
                continue
            ru = rad / (q[2] * 2 * q[3])
            if b[0] - ru < q[0] < b[1] + ru and b[2] < q[1] < b[3]:
                hit += 1
                break
    return hit / max(1, len(bx))


def fit_shapes(shot, sky=True, min_y=None, max_y=None, avoid=(), rects=()):
    """Moves a shot's shaped shells as little as it can (on screen, then further out, then smaller) so that each one,
    for its whole life: stays wholly in frame; never grows past ~45% of the frame (a moving camera would fly into
    it); keeps clear of the other shaped shells (plain shells may overlap); and, with `sky`, stays above the horizon
    (below it, it is seen against the city as if stuck in the ground), above `min_y` (clear of the rooftops) and
    below `max_y` (under the clouds, which blot out what bursts inside them), and off the `avoid` points (a landmark
    such as Tokyo Tower: a shape over it looks stuck on it) and the screen `rects` (u0, u1, v0, v1: a building that
    stands up past the horizon).
    The largest are placed first."""
    keys, dur = shot["keys"], shot["duration"]
    hz = {}
    placed = []
    figs = sorted((f for f in shot["fireworks"] if "file" in f),
                  key=lambda f: -f["scale"] * max(shape_meta(f["file"])["w"], shape_meta(f["file"])["h"]))
    for fw in figs:
        meta = shape_meta(fw["file"])
        tref = fw["t"] + 0.6
        p, f, rt, up, tx, ty = basis(keys, tref)
        u0, v0, z0, _, _ = screen(keys, tref, fw["at"])
        best = None
        for shrink in (1.0, 0.85, 0.7, 0.55):
            for dm in (1.0, 1.3, 1.7, 2.2):
                for du in [x / 100 for x in range(-40, 41, 4)]:
                    for dv in [x / 100 for x in range(-40, 41, 4)]:
                        uu, vv = u0 + du, v0 + dv
                        if not (0.04 < uu < 0.96 and 0.04 < vv < 0.96):
                            continue
                        d = _norm([f[j] + rt[j] * (2 * uu - 1) * tx + up[j] * (1 - 2 * vv) * ty for j in range(3)])
                        z = z0 * dm
                        at = [p[j] + d[j] * z / sum(d[k] * f[k] for k in range(3)) for j in range(3)]
                        cand = dict(fw, at=[round(x, 1) for x in at], scale=round(fw["scale"] * dm * shrink, 3))
                        if min_y is not None and at[1] - cand["scale"] * meta["h"] / 2 < min_y:
                            continue
                        if max_y is not None and at[1] + cand["scale"] * meta["h"] / 2 > max_y:
                            continue
                        bx = boxes(keys, dur, cand)
                        good = 0
                        for n, b in bx.items():
                            if sky and n not in hz:
                                hz[n] = horizon(keys, n / 24)
                            good += bool(b and 0.015 < b[0] and b[1] < 0.985 and 0.015 < b[2] and b[3] < 0.985
                                         and b[1] - b[0] < 0.45 and (not sky or b[3] < hz[n] - 0.01))
                        score = good / max(1, len(bx)) - 3 * crowding(bx, placed)
                        if avoid and score > 0.5:
                            score -= hits(keys, bx, avoid)
                        if rects and score > 0.5:
                            score -= sum(1 for b in bx.values() if b and any(
                                b[0] < r[1] and r[0] < b[1] and b[2] < r[3] and r[2] < b[3] for r in rects)) / max(1, len(bx))
                        cost = math.hypot(du, dv * 0.6) + (1 - shrink) * 0.8 + (dm - 1) * 0.15
                        key = (round(min(score, 0.95), 2), -cost)
                        if best is None or key > best[0]:
                            best = (key, cand, bx)
                if best[0][0] >= 0.95:
                    break
            if best[0][0] >= 0.95:
                break
        if best[0][0] < 0.95:
            print(f"fit_shapes: {shot['name']} {fw['file']} only {best[0][0]:.2f}")
        fw.update(best[1])
        placed.append(best[2])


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
    Z_(K, 4.7, 5.0, 0.43, 0.25, 0.08, 160, "sun", pitch=14),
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
    # (monkey and tiger open in the quiet stretch after the fly-through: 8-11 s has no room left for them)
    Z_(K, 14.3, 14.9, 0.32, 0.30, 0.06, 450, "monkey", yaw=35),
    # cyan to the upper left and salmon pink above: both flown through
    P_(K, 10.0, 11.0, 0.05, 0.15, 0.35, 13.6, "pass", [CYAN, WHITE], life=4.6),
    P_(K, 10.3, 11.5, 0.60, 0.15, 0.18, 13.9, "pass", [SALMON, ORANGE], life=4.6),
    # their streaks still fill the top of the frame as the camera comes out (13-14 s)
    R_(K, 12.4, 13.5, 0.30, 0.20, 0.45, 70, "pass", [CYAN, WHITE], life=3.6),
    R_(K, 12.6, 13.5, 0.78, 0.18, 0.35, 80, "pass", [SALMON, ORANGE], life=3.6),
    Z_(K, 10.1, 10.5, 0.43, 0.50, 0.05, 600, "tokyo_tower", yaw=20),
    Z_(K, 14.9, 15.5, 0.70, 0.30, 0.06, 500, "tiger", yaw=160, pitch=10),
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
    Z_(K, 19.0, 19.5, 0.36, 0.25, 0.06, 320, "crane", yaw=200, pitch=8),
    Z_(K, 19.6, 20.2, 0.72, 0.40, 0.11, 230, "koi", pitch=30),
    P_(K, 19.7, 20.5, 0.20, 0.10, 0.40, 21.0, "pass", [MINT]),
    Z_(K, 20.4, 21.0, 0.30, 0.30, 0.09, 300, "galaxy", yaw=25, pitch=-20),
    R_(K, 21.1, 21.5, 0.45, 0.10, 0.15, 150, "chrys", [AMBER, GOLD]),
    R_(K, 21.7, 22.0, 0.55, 0.08, 0.06, 250, "small", [GOLD]),
    R_(K, 22.2, 23.0, 0.17, 0.25, 0.25, 120, "chrys", [AMBER, GOLD]),
    Z_(K, 22.0, 22.6, 0.50, 0.30, 0.14, 160, "ox", yaw=210),
]

# ---------------------------------------------------------------- B: the crowd at Jingu Stadium (4.8 s)
B_KEYS = [{"t": 0, "p": [-4515, -63.3, 700], "look": [-4560, -36, 830], "fov": 55},
          {"t": 4.8, "p": [-4515.5, -63.3, 700.5], "look": [-4560, -35, 830], "fov": 55}]
K = B_KEYS
B = [
    # the film's first four bursts, at their times, places and sizes, as our shaped shells
    # (a little smaller than the film's bursts, so all four fit side by side for their whole, longer life)
    Z_(K, 0.55, 2.0, 0.38, 0.28, 0.065, 320, "storm", yaw=20),
    Z_(K, 0.85, 2.0, 0.53, 0.13, 0.065, 340, "jellyfish", pitch=-15),
    Z_(K, 0.95, 2.0, 0.68, 0.24, 0.055, 340, "umbrella", pitch=20),
    Z_(K, 1.15, 2.0, 0.80, 0.16, 0.050, 360, "rainbow", yaw=15),
    # then the film's small coloured shells, to the left and in the middle
    R_(K, 2.6, 3.0, 0.17, 0.16, 0.035, 340, "small", [MINT, WHITE]),
    R_(K, 2.8, 3.0, 0.10, 0.28, 0.03, 340, "dots", [GOLD]),
    R_(K, 2.9, 3.2, 0.20, 0.32, 0.035, 340, "dots", [PINK]),
    R_(K, 3.1, 3.5, 0.23, 0.44, 0.035, 300, "small", [MINT]),
    R_(K, 3.4, 3.75, 0.48, 0.36, 0.03, 340, "small", [PINK, MAGENTA]),
    R_(K, 3.6, 3.75, 0.60, 0.24, 0.025, 340, "dots", [PALE]),
    R_(K, 3.85, 4.0, 0.62, 0.19, 0.035, 360, "dots", [LIME, GOLD]),
    R_(K, 3.9, 4.25, 0.67, 0.36, 0.035, 340, "small", [MAGENTA, PINK]),
]

# ---------------------------------------------------------------- C: telephoto close-up (3 s)
C_LOOK = [-4480, 520, 760]
C_KEYS = [{"t": 0, "p": [-3440, 182.5, 2290], "look": C_LOOK, "fov": 12},
          {"t": 3, "p": [-3440, 182.5, 2290], "look": [C_LOOK[0] - 2, C_LOOK[1] - 2, C_LOOK[2] - 2], "fov": 12}]
K = C_KEYS
# bursts kept within ~270 m: further out they sat in or behind the cloud layer (the camera looks up into it)
C = [
    # Saturn in the middle, magenta dots scattered around it, fat orange comets off to the lower right
    Z_(K, 0.05, 1.0, 0.50, 0.42, 0.20, 262, "planet", yaw=20, pitch=10),
    R_(K, -0.05, 1.0, 0.50, 0.42, 0.40, 262, "beads", [MAGENTA]),
    R_(K, 0.3, 1.25, 0.84, 0.70, 0.17, 259, "comet", [AMBER]),
    R_(K, 0.6, 1.25, 0.18, 0.72, 0.09, 252, "comet", [PALE, MINT]),
    R_(K, 1.3, 2.0, 0.90, 0.10, 0.12, 273, "comet", [AMBER]),
    R_(K, 1.4, 2.25, 0.15, 0.75, 0.15, 244, "comet", [AMBER, MINT]),
]

# ---------------------------------------------------------------- D: low on the helipad (7.7 s): one colour-changing shell
D_KEYS = [{"t": 0, "p": [-3426, 171.5, 2331], "look": [-4440, 230, 860], "fov": 30},
          {"t": 7.7, "p": [-3426, 171.5, 2331], "look": [-4440, 229, 860], "fov": 30}]
K = D_KEYS
HENKA_OUT = [[0, "#FFD0E8"], [0.2, "#7CF07A"], [1.75, "#5070F5"], [4.1, "#A860F0"], [4.7, "#F0508C"]]
HENKA_CORE = [[0, "#FFD0E8"], [0.2, "#7CF07A"], [1.75, "#5878F0"], [2.1, "#FFD27A"], [3.5, "#F0A070"],
              [4.1, "#A860F0"], [4.7, "#F0508C"]]
D = [
    # the film's one big shell, as a peacock in display of the same size
    Z_(K, 0.0, 5.0, 0.50, 0.30, 0.22, 1500, "peacock", life=6.8, rise=0.6, climb=60, twinkle=True),
    # once the peacock has fully spread (~2 s), two shells in its colours burst together, one either side
    R_(K, 2.2, 3.1, 0.17, 0.30, 0.10, 1500, "chrys", [CYAN, GOLD]),
    R_(K, 2.2, 3.1, 0.83, 0.27, 0.10, 1500, "chrys", [MINT, PALE]),
]

# ---------------------------------------------------------------- E: Mori Tower and the stadium (6.3 s)
E_KEYS = move_cam([-3088, 150, 2593], [-4744, 60, 373], 24, 6.3, FILM_MOTION["18"], 400)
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


# Each film shot from 39:23.5 to the end of the fireworks (41:16.7) has a shot here, in film order. City views are
# matched (as night shots with our own fireworks); character shots become our own scenes, neighbouring ones merged.
# Every shaped shell takes the place of a burst, and no shape is used twice in the film.
HC = [-3448, 166, 2309]  # the helipad on the Mori Tower roof (roof surface y = 166)
TT = (-1969, 2510)
DOCOMO = (-5798, -361, 32, 190)  # the Docomo tower at Yoyogi, ahead at the end of the aerial flight: x, z, half-width, top


def drift(p0, p1, look0, look1, fov0, dur, fov1=None):
    return [{"t": 0, "p": p0, "look": look0, "fov": fov0}, {"t": dur, "p": p1, "look": look1, "fov": fov1 or fov0}]


# ---------------------------------------------------------------- 01: Senso-ji, the pagoda with the Skytree behind (3.37 s)
K01 = drift([2520, -50, -3680], [2524, -49.6, -3678], [2700, -30, -3610], [2702, -29, -3609], 50, 3.37)
K = K01
S01 = [
    B_(K, 0.2, 0.72, 0.30, 0.07, 900, "chrys", [GOLD, PALE]),
    S_(K, 0.8, 0.36, 0.22, 0.10, 850, "star"),
    B_(K, 1.6, 0.85, 0.18, 0.05, 950, "small", [PINK]),
    B_(K, 2.3, 0.58, 0.12, 0.06, 950, "dots", [CYAN]),
]

# ---------------------------------------------------------------- 02: Shibuya, looking up past the towers (5.51 s)
K02 = drift([-6066, -60.5, 2404], [-6061, -60.2, 2408], [-5860, 40, 2530], [-5860, 50, 2530], 58, 5.51)
K = K02
S02 = [
    B_(K, 0.2, 0.55, 0.16, 0.06, 600, "small", [PINK]),
    B_(K, 0.6, 0.30, 0.12, 0.10, 650, "chrys", [GOLD, PALE]),
    S_(K, 1.2, 0.66, 0.24, 0.11, 520, "music_notes", yaw=-15),
    B_(K, 2.0, 0.84, 0.16, 0.05, 700, "small", [CYAN]),
    S_(K, 2.7, 0.28, 0.22, 0.11, 520, "heart", yaw=15, pitch=8),
    B_(K, 3.6, 0.55, 0.08, 0.09, 650, "chrys", [ORANGE, GOLD]),
    B_(K, 4.4, 0.80, 0.26, 0.05, 600, "dots", [MAGENTA]),
]

# ---------------------------------------------------------------- 03: the Shinjuku skyline from the roof (3.50 s)
K03 = move_cam([-3420, 190, 2262], [-6600, 30, -700], 20, 3.5, FILM_MOTION["03"], 600)
K = K03
S03 = [
    B_(K, 0.1, 0.25, 0.20, 0.05, 3000, "small", [GOLD]),
    S_(K, 0.6, 0.58, 0.24, 0.12, 2900, "mt_fuji"),
    B_(K, 1.3, 0.85, 0.22, 0.05, 3000, "chrys", [PINK, PALE]),
    B_(K, 2.2, 0.38, 0.12, 0.04, 3100, "dots", [CYAN]),
]

# ---------------------------------------------------------------- 04: Tokyo Station's red-brick front (2.50 s)
# the plaza in front of the red-brick Marunouchi building (its central entrance is at -106, -19; it faces WNW)
K04 = drift([-221, -58, -54], [-216, -57.7, -52.5], [-106, -38, -19], [-106, -37, -19], 55, 2.5)
K = K04
S04 = [
    B_(K, 0.0, 0.25, 0.18, 0.07, 500, "chrys", [AMBER, GOLD]),
    S_(K, 0.5, 0.60, 0.22, 0.14, 450, "shinkansen", yaw=-12, pitch=6),
    B_(K, 1.3, 0.85, 0.26, 0.05, 520, "small", [MINT]),
]

# ---------------------------------------------------------------- 05: over the roof toward the sunset side (6.01 s)
K05 = move_cam([-3395, 200, 2345], [-4400, 100, 1300], 42, 6.01, FILM_MOTION["05"], 500)
K = K05
S05 = [
    B_(K, 0.2, 0.30, 0.22, 0.08, 1100, "chrys", [ORANGE, GOLD]),
    S_(K, 0.8, 0.70, 0.18, 0.10, 1000, "crescent_moon", yaw=-10),
    B_(K, 1.6, 0.50, 0.30, 0.05, 1200, "small", [PALE]),
    S_(K, 2.4, 0.22, 0.20, 0.10, 1000, "hot_air_balloon", yaw=20),
    B_(K, 3.3, 0.80, 0.32, 0.06, 1200, "dots", [PINK]),
    S_(K, 4.0, 0.52, 0.16, 0.11, 1000, "swan", yaw=150),
    B_(K, 5.0, 0.35, 0.10, 0.07, 1150, "chrys", [CYAN, WHITE]),
]

# ---------------------------------------------------------------- 06: Mori Tower and Tokyo Tower from the air (6.50 s)
K06 = move_cam([-4001, 177, 1611], [-3925, 162, 1666], 20, 6.5, FILM_MOTION["06"], 300)
K = K06
# (keep bursts off the Mori Tower at the right: it is Distant Horizons scenery, which does not hide the sparks behind it)
S06 = [
    B_(K, 0.2, 0.45, 0.20, 0.05, 1600, "chrys", [GOLD, PALE]),
    S_(K, 0.7, 0.30, 0.18, 0.08, 1500, "earth", yaw=30),
    B_(K, 1.5, 0.73, 0.06, 0.04, 1600, "small", [MINT]),
    S_(K, 2.2, 0.62, 0.20, 0.08, 1400, "atom", pitch=15),
    B_(K, 3.0, 0.48, 0.12, 0.05, 1700, "dots", [PINK]),
    S_(K, 3.8, 0.42, 0.28, 0.07, 1500, "diamond", pitch=22),
    B_(K, 4.7, 0.22, 0.32, 0.05, 1600, "small", [ORANGE]),
    B_(K, 5.4, 0.85, 0.05, 0.05, 1600, "chrys", [CYAN, WHITE]),
]

# ---------------------------------------------------------------- 07: the National Stadium from the air (6.51 s)
# the film's helicopter shot: the ground turns about 20 degrees as the camera circles
K07 = orbit_cam([-4690, -63, 480], 168, 208, 480, 263, 6.51, 50)
K = K07
S07 = [
    B_(K, 0.2, 0.30, 0.18, 0.06, 500, "chrys", [AMBER, GOLD]),
    S_(K, 0.8, 0.72, 0.22, 0.09, 450, "maneki_neko", yaw=-20, pitch=-25),
    B_(K, 1.5, 0.52, 0.12, 0.05, 520, "small", [PINK]),
    S_(K, 2.2, 0.25, 0.36, 0.09, 420, "daruma", pitch=-25),
    B_(K, 3.0, 0.86, 0.40, 0.05, 480, "dots", [CYAN]),
    S_(K, 3.8, 0.55, 0.30, 0.09, 450, "owl", yaw=15, pitch=-25),
    B_(K, 4.7, 0.15, 0.12, 0.06, 520, "chrys", [MINT, WHITE]),
    B_(K, 5.5, 0.75, 0.10, 0.05, 520, "small", [GOLD]),
]

# ---------------------------------------------------------------- 10: Odaiba, Fuji TV and the Rainbow Bridge (3.46 s)
# tilted up so the fireworks clear the rooftops (they burst a kilometre out, behind the towers)
K10 = drift([960, -40, 6120], [954, -39.5, 6114], [400, 170, 5600], [398, 171, 5600], 50, 3.46)
K = K10
S10 = [
    B_(K, 0.1, 0.65, 0.15, 0.09, 1100, "chrys", [MINT, GOLD]),
    S_(K, 0.6, 0.22, 0.24, 0.10, 1000, "goldfish", yaw=20),
    # the whale (moved here from the bay, where four long-lived shapes had no room): breaching over the waterfront
    S_(K, 1.0, 0.50, 0.14, 0.10, 1000, "whale", yaw=-15, pitch=15),
    B_(K, 1.3, 0.86, 0.26, 0.05, 1200, "small", [ORANGE]),
    S_(K, 1.4, 0.80, 0.26, 0.09, 1000, "uchiwa", yaw=-15),
    B_(K, 2.7, 0.20, 0.12, 0.08, 1200, "chrys", [CYAN, WHITE]),
]

# ---------------------------------------------------------------- 12: the Sumida River, Skytree on the right (4.01 s)
K12 = drift([2600, -45, -2800], [2626, -44, -2843], [3500, 60, -3500], [3515, 63, -3528], 55, 4.01)
K = K12
S12 = [
    B_(K, 0.1, 0.20, 0.20, 0.08, 900, "chrys", [GOLD, PALE]),
    S_(K, 0.6, 0.42, 0.26, 0.11, 750, "pagoda", yaw=25),
    B_(K, 1.5, 0.62, 0.12, 0.05, 1000, "small", [CYAN]),
    S_(K, 1.7, 0.25, 0.22, 0.11, 750, "lanterns", yaw=10),
    B_(K, 3.1, 0.55, 0.30, 0.05, 900, "dots", [PINK]),
]

# ---------------------------------------------------------------- 13: Nijubashi, low across the palace moat (4.00 s)
K13 = drift([-1050, -77, 222], [-1053, -76.8, 219.5], [-1200, -60, 100], [-1202, -59.5, 99], 45, 4.0)
K = K13
S13 = [
    B_(K, 0.1, 0.30, 0.25, 0.07, 900, "chrys", [PINK, PALE]),
    S_(K, 0.7, 0.66, 0.24, 0.11, 850, "dragonfly", yaw=20, pitch=-15),
    B_(K, 1.6, 0.85, 0.30, 0.05, 950, "small", [GOLD]),
    S_(K, 1.9, 0.36, 0.22, 0.11, 850, "snowflake", pitch=15),
    B_(K, 3.3, 0.60, 0.14, 0.05, 950, "dots", [CYAN]),
]

# ---------------------------------------------------------------- 14: Tokyo Bay, low by Rainbow Bridge (6.51 s)
K14 = drift(orbit(-350, 4963, 137, 900, 12), orbit(-350, 4963, 133.4, 872, 14), [-520, 20, 4790], [-520, 23, 4790], 45, 6.51)
K = K14
S14 = [
    B_(K, 0.2, 0.62, 0.26, 0.10, 750, "chrys", [PALE, GOLD]),
    S_(K, 0.7, 0.40, 0.26, 0.13, 650, "sailboat", yaw=-20),
    B_(K, 1.5, 0.84, 0.32, 0.05, 800, "small", [MINT]),
    B_(K, 3.0, 0.50, 0.10, 0.05, 800, "dots", [BLUE]),
    S_(K, 3.6, 0.27, 0.30, 0.11, 700, "ferris_wheel", yaw=20),
    B_(K, 4.5, 0.55, 0.14, 0.05, 800, "small", [PINK]),
    S_(K, 4.3, 0.74, 0.24, 0.14, 700, "dolphins", yaw=15),
]

# ---------------------------------------------------------------- 15: the Diet, pushing in along its axis (8.01 s)
K15 = drift([-1640, -25, 586], [-1668, -27, 586], [-1997, 0, 586], [-1997, -1, 586], 45, 8.01)
K = K15
S15 = [
    B_(K, 0.2, 0.25, 0.17, 0.07, 900, "chrys", [AMBER, GOLD]),
    S_(K, 0.8, 0.62, 0.26, 0.10, 850, "rose", yaw=10),
    B_(K, 1.7, 0.85, 0.28, 0.05, 950, "small", [CYAN]),
    B_(K, 2.4, 0.57, 0.12, 0.05, 950, "dots", [PINK]),
    S_(K, 3.1, 0.40, 0.17, 0.10, 850, "lotus", pitch=25),  # clear of the glass tower on the left
    B_(K, 4.0, 0.75, 0.14, 0.07, 950, "chrys", [MINT, WHITE]),
    S_(K, 4.9, 0.68, 0.28, 0.11, 850, "sensu", pitch=-10),
    B_(K, 6.0, 0.18, 0.12, 0.05, 950, "small", [GOLD]),
    B_(K, 6.8, 0.82, 0.24, 0.05, 950, "dots", [MAGENTA]),
]

# ---------------------------------------------------------------- 16: Tokyo Tower from the northwest, slow orbit (7.51 s)
K16 = drift(orbit(*TT, 314, 460, 118), orbit(*TT, 322.6, 449, 123.5), [TT[0], 70, TT[1]], [TT[0], 81, TT[1]], 45, 7.51)
K = K16
S16 = [
    B_(K, 0.2, 0.60, 0.09, 0.07, 800, "chrys", [ORANGE, GOLD]),  # its gold rain falls between tower and wave
    B_(K, 0.8, 0.12, 0.10, 0.05, 900, "small", [PALE]),
    # the thumbnail moment (about 3-5 s): Hokusai's great wave curling in toward the tower, the bonsai on the other side
    S_(K, 1.9, 0.75, 0.26, 0.12, 750, "wave", yaw=180, life=3.4),
    S_(K, 2.2, 0.25, 0.26, 0.11, 750, "bonsai", yaw=-25, pitch=18, life=3.6),
    B_(K, 3.2, 0.40, 0.09, 0.04, 900, "dots", [MINT]),
    B_(K, 5.6, 0.30, 0.12, 0.10, 850, "chrys", [PINK, PALE]),
    S_(K, 5.4, 0.70, 0.30, 0.11, 750, "paper_plane", yaw=200, pitch=10),
    B_(K, 5.9, 0.14, 0.24, 0.05, 900, "small", [CYAN]),
    B_(K, 6.5, 0.58, 0.14, 0.05, 900, "dots", [GOLD]),
]

# ---------------------------------------------------------------- 19: the finale, pulling back from Tokyo Tower (14 s)
K19 = [{"t": 0, "p": orbit(*TT, 150, 330, 110), "look": [TT[0], 100, TT[1]], "fov": 50},
       {"t": 5, "p": orbit(*TT, 152.5, 385, 126), "look": [TT[0], 103, TT[1]], "fov": 50},
       {"t": 10, "p": orbit(*TT, 155, 422, 142), "look": [TT[0], 106, TT[1]], "fov": 50},
       # the pull-back eases out while the last sparks fade (gone by ~11 s), then three seconds of quiet sky. The
       # whole tower (~90 blocks wide at its feet) must stay inside the 32 chunks of real blocks: from ~475 blocks out
       # its far legs fall past 512 and Distant Horizons draws its solid stand-in, seen through the lattice as a
       # stripy column
       {"t": 14, "p": orbit(*TT, 156.5, 435, 150), "look": [TT[0], 108, TT[1]], "fov": 50}]
K = K19
HENKA_FIN = [[0, "#FFE8B0"], [0.3, "#F8C048"], [1.6, "#F07FB8"], [3.0, "#5A6CF0"], [4.2, "#F4F2FF"]]
# bursts kept low (about 60% of the distance), clear of the clouds that blot high bursts
S19 = [
    B_(K, 0.2, 0.28, 0.15, 0.10, 434, "chrys", [GOLD, PALE]),
    B_(K, 0.7, 0.72, 0.18, 0.10, 465, "chrys", [PINK, PALE]),
    S_(K, 1.2, 0.50, 0.22, 0.13, 465, "octopus", pitch=10),
    B_(K, 1.9, 0.15, 0.30, 0.05, 496, "small", [CYAN]),
    B_(K, 2.3, 0.86, 0.30, 0.05, 496, "small", [MINT]),
    S_(K, 2.8, 0.22, 0.24, 0.12, 465, "sea_turtle", pitch=40, yaw=20),
    B_(K, 3.5, 0.76, 0.12, 0.10, 496, "chrys", [AMBER, GOLD]),
    S_(K, 4.1, 0.80, 0.28, 0.13, 465, "skytree"),
    B_(K, 4.6, 0.45, 0.30, 0.05, 496, "dots", [MAGENTA]),
    S_(K, 5.0, 0.42, 0.34, 0.17, 465, "phoenix"),
    # the closing barrage across the sky, then one great colour-changing shell
    B_(K, 6.2, 0.10, 0.14, 0.10, 496, "chrys", [PINK, PALE]),
    B_(K, 6.35, 0.30, 0.08, 0.10, 496, "chrys", [GOLD]),
    B_(K, 6.5, 0.50, 0.12, 0.10, 496, "chrys", [CYAN, WHITE]),
    B_(K, 6.65, 0.70, 0.08, 0.10, 496, "chrys", [AMBER, GOLD]),
    B_(K, 6.8, 0.90, 0.14, 0.10, 496, "chrys", [MINT, GOLD]),
    # (far behind the tower, ~1000 blocks: it bursts ~0.5 of its distance wide, and at 527 its front half swept
    # through the tower and streaked across it)
    B_(K, 7.3, 0.50, 0.18, 0.30, 1000, "chrys", [PALE, GOLD], stars=900, star=1.2, streak=26, streak_life=10,
       life=5.0, drag=0.95, gravity=0.4, henka=HENKA_FIN),
    B_(K, 8.4, 0.30, 0.20, 0.05, 496, "dots", [GOLD]),
    B_(K, 8.6, 0.70, 0.20, 0.05, 496, "dots", [GOLD]),
]

# helipad on the Mori Tower roof (roof surface y = 166), on the camera's line toward the fireworks
HC = [-3448, 166, 2309]
# The Mori Tower roof is hand-built now (tokyo-mc), with its own raised helipad deck (top y 172, centre -3431, 2309):
# the old painted helipad and the clear box that went with it would cut into it.
# Rainbow Bridge: only the hand-built part between the anchorages has lamps. The anchorages and the approaches beyond
# (city data) get floodlights off their faces and a row of lamps along the deck edges. Paths run along the middle of the
# deck (x, z); y is where the lights start (the sea is y -96).
DRESS = [
    # Daiba: the anchorage, then the curve over the water to the shore
    {"op": "floodlight", "y": [-92, -28], "half": 34, "shots": ["10_odaiba", "14_bay"],
     "path": [[8, 5103], [70, 5122], [130, 5145], [200, 5150], [260, 5145], [320, 5125], [400, 5090], [500, 5040]]},
    {"op": "floodlight", "y": [-86, -28], "half": 48, "shots": ["10_odaiba", "14_bay"],
     "path": [[500, 5040], [600, 5002], [700, 4992], [800, 5015], [880, 5080], [950, 5170]]},
    # Shibaura: the anchorage, the loop and the expressway north
    {"op": "floodlight", "y": [-82, -28], "half": 24, "shots": ["10_odaiba", "14_bay"],
     "path": [[-728, 4813], [-800, 4785], [-880, 4755], [-980, 4735], [-1060, 4760], [-1110, 4820], [-1122, 4880],
              [-1105, 4945], [-1060, 4990], [-985, 5012], [-910, 4990], [-860, 4940], [-845, 4880], [-845, 4800]]},
    {"op": "floodlight", "y": [-82, -28], "half": 24, "shots": ["10_odaiba", "14_bay"],
     "path": [[-728, 4813], [-780, 4775], [-820, 4720], [-845, 4660], [-848, 4560], [-848, 4420]]},
    # the Azabudai Hills tower, left of Tokyo Tower: lights behind nearly every bay ran together into one glowing sheet.
    # Keep a third of the bays, dimmer: scattered lit windows. Its crown and the strips up its faces are lamps, and stay
    {"op": "dim", "a": [-2454, -90, 2200], "b": [-2338, 270, 2316], "keep": 0.35, "level": 8,
     "shots": ["05_sunset", "06_towers", "15_diet", "16_tower", "18_skyline", "19_finale"]},
    # the Diet: full-strength lights at odd spots by its walls made bright pools with dim wall between. An even wash
    # instead: the wings and the front, then the tower, a little brighter
    {"op": "wash", "a": [-2082, -70, 482], "b": [-1950, -51, 700], "level": [11, 10], "shots": ["15_diet"]},
    {"op": "wash", "a": [-2022, -50, 562], "b": [-1974, -4, 610], "level": [12, 11], "shots": ["15_diet"]},
]


NIGHT = 14300  # just after dusk; the moon phase is set per shot below (day 4 of the cycle is a new moon)
MOONLESS = 4 * 24000 + NIGHT
shots = [
    {"name": "01_asakusa", "duration": 3.37, "time": MOONLESS, "max_px": 7, "stills": [1.0, 2.8], "keys": K01, "fireworks": S01},
    {"name": "02_shibuya", "duration": 5.51, "time": MOONLESS, "max_px": 7, "stills": [1.8, 3.3, 5.0], "keys": K02, "fireworks": S02},
    {"name": "03_shinjuku", "duration": 3.5, "time": MOONLESS, "min_px": 2.5, "max_px": 6, "stills": [1.2, 2.9], "keys": K03, "fireworks": S03},
    {"name": "04_station", "duration": 2.5, "time": MOONLESS, "max_px": 7, "stills": [1.1, 2.2], "keys": K04, "fireworks": S04},
    {"name": "05_sunset", "duration": 6.01, "time": MOONLESS, "max_px": 7, "stills": [1.4, 3.0, 4.6, 5.8], "keys": K05, "fireworks": S05},
    {"name": "06_towers", "duration": 6.5, "time": MOONLESS, "min_px": 2.5, "max_px": 6, "stills": [1.3, 2.8, 4.4, 6.2], "keys": K06, "fireworks": S06},
    {"name": "07_stadium", "duration": 6.51, "time": MOONLESS, "max_px": 7, "stills": [1.4, 2.8, 4.4, 6.0], "keys": K07, "fireworks": S07},
    {"name": "08_aerial", "duration": 24.0, "time": 13800, "max_px": 7,
     "stills": [2.5, 4.0, 6.5, 9.0, 11.0, 13.5, 16.5, 17.5, 20.5, 23.0], "keys": A_KEYS, "fireworks": A},
    {"name": "09_crowd", "duration": 4.8, "time": 14000, "max_px": 6, "stills": [1.0, 2.0, 3.0, 4.0],
     "keys": B_KEYS, "fireworks": B},
    {"name": "10_odaiba", "duration": 3.46, "time": MOONLESS, "max_px": 7, "stills": [1.2, 2.5, 3.3], "keys": K10, "fireworks": S10},
    {"name": "11_reach", "duration": 3.0, "time": NIGHT, "min_px": 4, "max_px": 34, "proxy_beyond": 350,
     "stills": [0.5, 1.5, 2.5], "keys": C_KEYS, "fireworks": C},
    {"name": "12_sumida", "duration": 4.01, "time": MOONLESS, "max_px": 7, "stills": [1.2, 2.8, 3.8], "keys": K12, "fireworks": S12},
    {"name": "13_nijubashi", "duration": 4.0, "time": MOONLESS, "max_px": 7, "stills": [1.3, 3.0], "keys": K13, "fireworks": S13},
    {"name": "14_bay", "duration": 6.51, "time": MOONLESS, "max_px": 7, "stills": [1.3, 2.9, 4.3, 5.9], "keys": K14, "fireworks": S14},
    {"name": "15_diet", "duration": 8.01, "time": MOONLESS, "max_px": 7, "stills": [1.4, 3.7, 5.5, 7.5], "keys": K15, "fireworks": S15},
    {"name": "16_tower", "duration": 7.51, "time": MOONLESS, "max_px": 7, "stills": [1.4, 3.0, 4.8, 6.0], "keys": K16, "fireworks": S16},
    {"name": "17_helipad", "duration": 7.7, "time": NIGHT, "min_px": 4.5, "max_px": 10, "proxy_beyond": 180,
     "stills": [0.5, 1.5, 2.5, 3.5, 4.5, 5.0, 6.5], "keys": D_KEYS, "fireworks": D},
    {"name": "18_skyline", "duration": 6.3, "time": NIGHT, "min_px": 2.5, "max_px": 6,
     "stills": [0.6, 2.1, 3.1, 4.1, 5.6], "keys": E_KEYS, "fireworks": E},
    # rendered at 4K and scaled down: at ~490 blocks Tokyo Tower's lattice is finer than a pixel and shimmers
    {"name": "19_finale", "duration": 14.0, "time": MOONLESS, "max_px": 7, "proxy_beyond": 1100, "supersample": 2,
     "stills": [1.8, 3.0, 4.7, 5.8, 7.0, 8.0, 9.5, 11.0, 12.5, 13.9], "keys": K19, "fireworks": S19},
]

def burst_early(shot):
    """Moves late shaped shells earlier, so the cut does not take them half-made: in a short shot none bursts after
    its middle; in a long one, none so late that it cannot live out its life. Clamped ones keep their order, 0.4 s
    apart."""
    dur = shot["duration"]
    figs = sorted((f for f in shot["fireworks"] if "file" in f), key=lambda f: f["t"])
    life = max(f.get("life", SHELLS["figure"]["life"]) for f in figs)
    limit = dur / 2 if dur < 2 * life else dur - 0.9 * life
    late = [f for f in figs if f["t"] > limit]
    for i, f in enumerate(late):
        f["t"] = round(max(0.0, limit - 0.4 * (len(late) - 1 - i)), 2)


# shaped shells: in frame, clear of each other, and (where the camera is not looking down on the city by design)
# above the horizon; the aerial flight's also clear of the rooftops
for s_ in shots:
    if s_["name"] == "08_aerial":
        # the flight carries a shape out of the frame in about 4 s whatever its life
        for f in s_["fireworks"]:
            if "file" in f:
                f.setdefault("life", 4.0)
    if any("file" in f for f in s_["fireworks"]):
        burst_early(s_)
        fit_shapes(s_, sky=s_["name"] not in ("06_towers", "07_stadium", "18_skyline"),
                   min_y={"08_aerial": 60, "14_bay": 45}.get(s_["name"]),  # rooftops; Rainbow Bridge's towers
                   max_y=220 if s_["name"] == "08_aerial" else None,
                   avoid=(tower_points(*TT) if s_["name"] in ("06_towers", "16_tower", "19_finale")
                          else building_points(*DOCOMO) if s_["name"] == "08_aerial" else ()),
                   # the pale tower left of Tokyo Tower in the finale (its top at v ~0.37 to 0.42 as the camera pulls back)
                   rects={"19_finale": [(0.23, 0.37, 0.33, 1.0)],
                          "09_crowd": [(0.82, 1.0, 0.25, 1.0)]}.get(s_["name"], ()))  # the hotel right of the stands


# every shape at most once
_used = [f["file"] for s_ in shots for f in s_["fireworks"] if "file" in f]
_dup = sorted({u for u in _used if _used.count(u) > 1})
assert not _dup, f"shapes used twice: {_dup}"
print(f"{len(_used)} shaped shells of {sum(len(s_['fireworks']) for s_ in shots)}")

# Render distance each shot last managed without running the GPU out of memory (film12/13), so a reshoot starts there;
# 08's flight stutters at 112 while it loads terrain. render_all.sh still falls back to 96, then 80.
RD_MAX = {n: 32 for n in ("01_asakusa", "02_shibuya", "03_shinjuku", "04_station", "05_sunset", "06_towers",
                          "07_stadium", "08_aerial", "09_crowd", "11_reach", "13_nijubashi", "15_diet", "16_tower",
                          "17_helipad", "18_skyline", "19_finale")}
# past 32 chunks a flat seam opens between the real chunks and Distant Horizons in long city views, so only the
# bridge shots (where DH smears gaps under the decks into curtains) film further out
RD_MAX.update({"10_odaiba": 112, "12_sumida": 96, "14_bay": 112})
for s_ in shots:
    if s_["name"] in RD_MAX:
        s_["rd_max"] = RD_MAX[s_["name"]]

root = {"world": "tokyo23-cine", "fps": 24, "tps": 1, "settle": 22, "min_px": 2.2, "max_px": 8, "proxy_beyond": 800,
        "clear_trees": [[-4600, -66, 670, -4455, -35, 815]], "dress": DRESS, "shells": SHELLS, "shots": shots}
with open(os.path.join(HERE, "wwy.json"), "w") as fh:
    json.dump(root, fh, indent=1)
print("shells per shot:", {s["name"]: len(s["fireworks"]) for s in shots})
