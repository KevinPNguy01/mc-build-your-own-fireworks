"""Quick test videos of shots, without the game: the city as plain coloured blocks, the camera and the fireworks as in
the shot list. For trying out camera moves, firework placement and timing; not for judging light, smoke or detail.

Run: python cine/preview.py <out.mp4> [shot ...] [options]        (no shots named: all of them)
    --shots FILE     another shot list than cine/wwy.json (to try a version without touching the film's)
    --plain          no numbers or times on the picture
    --height N       picture height (default 720; 1280 for a vertical shot list)
    --still T        a PNG at T seconds instead of a video
    --music FILE --music-from S   a song from S seconds in, with the fireworks quietly under it (see song_cut.py)
    --minecraft / --silent   sound made with the game's own sounds, or none (default: the real recordings)
On the picture: the shot, the time in it, and each firework's number (its place in the shot's list, from 1).
Needs PyOpenGL, pygame, numpy, Pillow, and ffmpeg on PATH. The first look at a part of the city converts it
(preview_tiles.py, about 5 s per 512 blocks square); after that a shot takes a few seconds.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview_tiles as tiles  # noqa: E402

ASPECT = 16 / 9    # width / height; a shot list with an "aspect" of its own (9 / 16: cine/vertical.py) changes it
NEAR, FAR = 0.5, 9000.0
CELL_PX = 2.2       # a cell of the city may look this many pixels wide at 720p before a finer tile is used
REACH = 6000        # blocks

# ---------------------------------------------------------------- camera (the same interpolation as Cine.poseAt)


def _cr(a, b, c, d, u):
    return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)


def camera(keys, t):
    i = 0
    if len(keys) == 1 or t <= keys[0]["t"]:
        k = keys[0]
        return np.array(k["p"], float), np.array(k["look"], float), float(k.get("fov", 50))
    if t >= keys[-1]["t"]:
        k = keys[-1]
        return np.array(k["p"], float), np.array(k["look"], float), float(k.get("fov", 50))
    while keys[i + 1]["t"] < t:
        i += 1
    ks = keys[max(0, i - 1)], keys[i], keys[i + 1], keys[min(len(keys) - 1, i + 2)]
    u = (t - ks[1]["t"]) / (ks[2]["t"] - ks[1]["t"])
    p, look = (_cr(*(np.array(k[n], float) for k in ks), u) for n in ("p", "look"))
    return p, look, float(_cr(*(k.get("fov", 50) for k in ks), u))


class View:
    """Where the camera is at a moment, and its view-projection matrix (world positions taken relative to the camera)."""

    def __init__(self, keys, t):
        self.p, look, self.fov = camera(keys, t)
        f = look - self.p
        f /= np.linalg.norm(f)
        r = np.array([-f[2], 0, f[0]])
        r /= np.linalg.norm(r)
        up = np.cross(r, f)
        self.f, self.r, self.up = f, r, up
        self.th = math.tan(math.radians(self.fov) / 2)
        a, b = -(FAR + NEAR) / (FAR - NEAR), -2 * FAR * NEAR / (FAR - NEAR)
        proj = np.array([[1 / self.th / ASPECT, 0, 0, 0], [0, 1 / self.th, 0, 0], [0, 0, a, b], [0, 0, -1, 0]])
        rot = np.eye(4)
        rot[0, :3], rot[1, :3], rot[2, :3] = r, up, -f
        self.m = proj @ rot

    def screen(self, at):
        """(u, v, distance ahead) of a world position; u and v run 0..1 from the top left."""
        d = np.asarray(at, float) - self.p
        z = d @ self.f
        if z <= 0:
            return None
        return 0.5 + d @ self.r / z / self.th / ASPECT / 2, 0.5 - d @ self.up / z / self.th / 2, z

    def sees(self, lo, hi):
        """Whether a box may be in the picture."""
        c = np.array([[(lo, hi)[i >> j & 1][j] for j in range(3)] for i in range(8)]) - self.p
        q = np.c_[c, np.ones(8)] @ self.m.T
        x, y, w = q[:, 0], q[:, 1], q[:, 3]
        return not ((x < -w).all() or (x > w).all() or (y < -w).all() or (y > w).all() or (w <= 0).all())


# ---------------------------------------------------------------- which tiles of the city a shot needs


def pick_tiles(shot, height):
    """Tiles (level, x, z) for the whole shot: each as fine as its nearest moment on the way asks for."""
    dur = shot["duration"]
    views = [View(shot["keys"], dur * i / 12) for i in range(13)]
    px = [2 * v.th / height for v in views]  # blocks per pixel at one block's distance
    out = []

    def visit(level, tx, tz):
        size = level * 128
        lo, hi = np.array([tx * size, tiles.Y0, tz * size]), np.array([(tx + 1) * size, tiles.Y0 + tiles.HEIGHT, (tz + 1) * size])
        want = 99.0
        for v, k in zip(views, px):
            d = np.linalg.norm(np.maximum(0, np.maximum(lo - v.p, v.p - hi)))
            if d < REACH and v.sees(lo, hi):
                want = min(want, d * k * CELL_PX * height * min(1, ASPECT) / 720)
        if want == 99.0:
            return
        if level > 1 and level > want:
            for i in range(4):
                visit(level // 2, tx * 2 + (i & 1), tz * 2 + (i >> 1))
        else:
            out.append((level, tx, tz))

    c = views[0].p
    for tx in range(math.floor((c[0] - REACH) / 2048), math.floor((c[0] + REACH) / 2048) + 1):
        for tz in range(math.floor((c[2] - REACH) / 2048), math.floor((c[2] + REACH) / 2048) + 1):
            visit(16, tx, tz)
    return out


def fetch(picked):
    """The tiles' faces, converting parts of the city not converted yet."""
    todo = {}
    for level, tx, tz in picked:
        if level <= 4:
            per = 4 // level
            r = tx // per, tz // per
            if tiles.done_level(*r) > level and os.path.exists(os.path.join(tiles.REGIONS, f"r.{r[0]}.{r[1]}.mca")):
                todo[r] = min(level, todo.get(r, 9))
    if todo:
        print(f"converting {len(todo)} more parts of the city", flush=True)
        with ProcessPoolExecutor(min(10, len(todo))) as ex:
            list(ex.map(tiles.build_region, [(x, z, lv) for (x, z), lv in todo.items()]))
    out = {}
    for key in picked:
        path = tiles.tile_path(*key)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                data = fh.read()
        else:
            data = tiles.build_coarse(*key) if key[0] >= 8 else b""
        if data:
            out[key] = data
    return out


# ---------------------------------------------------------------- fireworks


def _hex(c):
    return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] if c.startswith("#") else [0.9, 0.9, 0.9]


def sphere(r, n):
    i = np.arange(n)
    y = 1 - 2 * (i + 0.5) / n
    ring, a = np.sqrt(1 - y * y), math.pi * (3 - math.sqrt(5)) * i
    return np.c_[r * ring * np.cos(a), r * y, r * ring * np.sin(a)]


def model(f):
    """A shape file's stars as Shapes.image turns and resamples them: offsets (right, up, away) in blocks, colours."""
    with open(os.path.join(HERE, f["file"])) as fh:
        j = json.load(fh)
    pts = np.array(j["points"], float)
    if pts.shape[1] == 3:
        pts = np.insert(pts, 2, 0, axis=1)
    p, c = pts[:, :3] - pts[:, :3].mean(0), pts[:, 3].astype(int)
    cy, sy = math.cos(math.radians(f.get("yaw", 0))), math.sin(math.radians(f.get("yaw", 0)))
    cp, sp = math.cos(math.radians(f.get("pitch", 0))), math.sin(math.radians(f.get("pitch", 0)))
    cr, sr = math.cos(math.radians(f.get("roll", 0))), math.sin(math.radians(f.get("roll", 0)))
    x, y, z = p.T
    y1, z1 = y * cr - z * sr, y * sr + z * cr
    x2, y2 = x * cp - y1 * sp, x * sp + y1 * cp
    p = np.c_[x2 * cy + z1 * sy, y2, -x2 * sy + z1 * cy]
    ext = max(1, np.abs(p).max() * 2)
    fine = min(2.0, 250 / ext) if any(f.get(k, 0) for k in ("yaw", "pitch", "roll")) else 1
    if f.get("cells"):
        fine = min(250 / ext, f["cells"] / ext)
    cells, first = np.unique(np.floor(p * fine + 0.5), axis=0, return_index=True)
    cells -= (cells.min(0) + cells.max(0)) / 2
    cols = f.get("colors") or j["colors"]
    return cells * f["scale"] / fine, np.array([_hex(cols[k % len(cols)]) for k in c[first]])


class Burst:
    def __init__(self, f, shells, keys, seed, beyond=800):
        d = {**shells[f["use"]], **f}
        self.d, self.t, self.at = d, d["t"], np.array(d["at"], float)
        self.rise = d.get("rise", 2.5)
        self.start = np.array(d["from"], float) if "from" in d else self.at - [0, d.get("climb", 180), 0]
        self.life = d.get("life", 2.5) * 20
        self.going = min(self.life, d.get("dissolve_over", 4.8) * 20)  # as in Cine.java: how long a shape takes to come apart
        self.ends = d["dissolve_at"] * self.life + 0.48 * self.going if d.get("dissolve_at") else self.life * 1.28
        if d["shape"] == "image":
            off, col = model(d)
        else:
            cols = [_hex(c) for c in d["colors"]]
            n = d.get("stars", 400)
            off, col = sphere(d["r"], n), np.tile(cols[0], (n, 1))
            if len(cols) > 1:
                m = max(12, n // 4)
                off, col = np.r_[off, sphere(d["r"] * 0.42, m)], np.r_[col, np.tile(cols[1], (m, 1))]
            off = off * d["scale"]
        # further off than `beyond` the game draws it as a smaller copy that near, on the line of sight as it bursts
        eye = camera(keys, self.t)[0]
        pull = min(1.0, beyond / max(1e-3, np.linalg.norm(self.at - eye)))
        self.at, self.start, off = eye + (self.at - eye) * pull, eye + (self.start - eye) * pull, off * pull
        d["star"] = d.get("star", 0.6) * pull
        # its front faces where the camera is as it bursts
        a = self.at - camera(keys, self.t)[0]
        a = np.array([a[0], a[2]]) / max(1e-3, math.hypot(a[0], a[2]))
        world = np.c_[-a[1] * off[:, 0] + a[0] * off[:, 2], off[:, 1], a[0] * off[:, 0] + a[1] * off[:, 2]]
        rnd = np.random.default_rng(seed).random((len(off), 2))
        self.stars = np.c_[world, col, rnd].astype(np.float32)
        self.rocket = _hex(d["rocket"]) if "rocket" in d else [1, 0.75, 0.38]

    def tint(self, age):
        """A colour every star turns to on a schedule ("henka"), or None."""
        h = self.d.get("henka")
        if not h or isinstance(h[0][0], list):
            return None
        i = max(k for k, (t, _) in enumerate(h) if t <= age or k == 0)
        return _hex(h[i][1])


# ---------------------------------------------------------------- drawing

CITY_V = """#version 330 core
layout(location=0) in uvec2 face;
uniform mat4 view; uniform vec3 origin; uniform float cell; uniform sampler2D palette; uniform float fogAt;
out vec3 colour;
const vec3 SKY = vec3(%s);
void main() {
  vec3 p = vec3(face.x & 127u, ((face.x >> 14) & 511u) + ((face.x >> 26) << 9), (face.x >> 7) & 127u);
  uint side = (face.x >> 23) & 7u, c = face.y & 255u;
  float w = float((face.y >> 8) & 127u) + 1.0, h = float((face.y >> 15) & 127u) + 1.0;
  if (face.y >> 22 != 0u) h += float(face.y >> 22) * 128.0;
  vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * vec2(w, h);
  vec3 n;
  if (side < 2u) { n = vec3(0, side == 0u ? 1 : -1, 0); p += vec3(q.x, side == 0u ? 1 : 0, q.y); }
  else if (side < 4u) { n = vec3(side == 2u ? -1 : 1, 0, 0); p += vec3(side == 2u ? 0 : 1, q.y, q.x); }
  else { n = vec3(0, 0, side == 4u ? -1 : 1); p += vec3(q.x, q.y, side == 4u ? 0 : 1); }
  vec3 at = origin + p * cell;
  if (dot(at, n) > 0.0) { gl_Position = vec4(2, 2, 2, 1); return; }
  vec3 base = pow(texelFetch(palette, ivec2(int(c), 0), 0).rgb, vec3(2.2));
  float light = side == 0u ? 0.16 : side == 1u ? 0.05 : side < 4u ? 0.12 : 0.085;
  vec3 lit = c >= 128u ? base * 1.5 : base * light * vec3(0.8, 0.88, 1.1);
  float fog = 1.0 - exp(-pow(length(at) / fogAt, 1.5));
  colour = pow(mix(lit, SKY, fog), vec3(1.0 / 2.2));
  gl_Position = view * vec4(at, 1);
}""" % "0.0045, 0.0055, 0.0100"
CITY_F = """#version 330 core
in vec3 colour; out vec4 o; void main() { o = vec4(colour, 1); }"""

STAR_V = """#version 330 core
layout(location=0) in vec3 way; layout(location=1) in vec3 col; layout(location=2) in vec2 rnd;
uniform mat4 view; uniform vec3 at; uniform float age, life, coast, coastTicks, drag, gravity, sinkMax, sinkAfter, dissolve, going, star,
  pxPerBlock, minPx, maxPx, trail; uniform int steps; uniform bool twinkle; uniform vec4 tint;
out vec4 colour;
void main() {
  // a shape comes apart from `dissolve` of its life: its stars let go over a fifth of `going`, each burning a quarter of it more
  float mine = dissolve > 0.0 ? dissolve * life + going * (0.2 * rnd.y + 0.25) : life * (1.0 + 0.28 * rnd.x); // (as measured in the film)
  float k = float(gl_VertexID) / float(steps), n = age - k * trail;
  if (n < 0.0 || age > mine) { gl_Position = vec4(2, 2, 2, 1); gl_PointSize = 1.0; return; }
  float g, drop = 0.0, pull = 0.04 * gravity;
  if (coast > 0.0) {
    // tick by tick, as filmed: v /= 1 + k v, twice before the first move (checked against film frames)
    g = n < 2.0 ? 0.0 : log((n - 0.5 + 1.0 / coast) / (1.5 + 1.0 / coast)) / log(1.0 + coast * coastTicks);
    float s = n - sinkAfter * life;
    if (s > 0.0 && pull > 0.0) { float r = sinkMax / pull; drop = s < r ? 0.5 * pull * s * s : sinkMax * (s - 0.5 * r); }
  } else {
    g = 1.0 - pow(drag, n);
    drop = pull / (1.0 - drag) * (n - g / (1.0 - drag));
  }
  vec3 p = at + way * g - vec3(0, drop, 0);
  gl_Position = view * vec4(p, 1);
  float a = smoothstep(0.0, 0.12, 1.0 - age / mine);
  if (twinkle && age > mine / 3.0 && mod(floor((age + floor(mine)) / 3.0), 2.0) > 0.5) a = 0.0;
  a *= gl_VertexID == 0 ? 1.0 : 0.75 * (1.0 - 0.8 * k);
  float size = clamp(2.0 * star * pxPerBlock / max(gl_Position.w, 0.1), minPx, maxPx);
  gl_PointSize = max(1.6, size * (trail > 0.0 ? 2.1 - 0.7 * k : 1.25));
  colour = vec4(mix(col, tint.rgb, tint.a), a);
}"""
STAR_F = """#version 330 core
in vec4 colour; out vec4 o; uniform bool solid;
void main() { float d = 2.0 * length(gl_PointCoord - 0.5); if (d > 1.0) discard;
  if (solid) { if (colour.a < 0.12) discard; o = vec4(colour.rgb * mix(0.6, 1.0, colour.a), 1); return; }
  o = vec4(colour.rgb * colour.a * min(1.0, 1.6 * (1.0 - d * d)), 1); }"""


class Painter:
    def __init__(self, height):
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        from OpenGL import GL
        self.gl, self.h, self.w = GL, height, round(height * ASPECT / 2) * 2
        pygame.display.init()
        for k, v in ((pygame.GL_CONTEXT_MAJOR_VERSION, 3), (pygame.GL_CONTEXT_MINOR_VERSION, 3),
                     (pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)):
            pygame.display.gl_set_attribute(k, v)
        pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)
        self.city, self.star = self.program(CITY_V, CITY_F), self.program(STAR_V, STAR_F)
        self.smooth, self.flat = self.target(4), self.target(0)
        pal = np.array(tiles.palette()["colours"], np.uint8)
        tex = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
        GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGB8, 256, 1, 0, GL.GL_RGB, GL.GL_UNSIGNED_BYTE, pal.tobytes())
        for p in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, p, GL.GL_NEAREST)
        GL.glEnable(GL.GL_PROGRAM_POINT_SIZE)
        GL.glDepthFunc(GL.GL_LEQUAL)
        self.made = []

    def program(self, vert, frag):
        GL, p = self.gl, self.gl.glCreateProgram()
        for kind, src in ((GL.GL_VERTEX_SHADER, vert), (GL.GL_FRAGMENT_SHADER, frag)):
            s = GL.glCreateShader(kind)
            GL.glShaderSource(s, src)
            GL.glCompileShader(s)
            if not GL.glGetShaderiv(s, GL.GL_COMPILE_STATUS):
                raise RuntimeError(GL.glGetShaderInfoLog(s).decode())
            GL.glAttachShader(p, s)
        GL.glLinkProgram(p)
        if not GL.glGetProgramiv(p, GL.GL_LINK_STATUS):
            raise RuntimeError(GL.glGetProgramInfoLog(p).decode())
        return p, {}

    def use(self, prog, **values):
        GL, (p, places) = self.gl, prog
        GL.glUseProgram(p)
        for k, v in values.items():
            if k not in places:
                places[k] = GL.glGetUniformLocation(p, k)
            at = places[k]
            if isinstance(v, (bool, int)):
                GL.glUniform1i(at, int(v))
            elif isinstance(v, float):
                GL.glUniform1f(at, v)
            elif np.shape(v) == (4, 4):
                GL.glUniformMatrix4fv(at, 1, GL.GL_TRUE, np.asarray(v, np.float32))
            elif len(v) == 4:
                GL.glUniform4f(at, *map(float, v))
            else:
                GL.glUniform3f(at, *map(float, v))

    def target(self, samples):
        GL, fb = self.gl, self.gl.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fb)
        for fmt, at in ((GL.GL_RGBA8, GL.GL_COLOR_ATTACHMENT0), (GL.GL_DEPTH_COMPONENT32F, GL.GL_DEPTH_ATTACHMENT)):
            rb = GL.glGenRenderbuffers(1)
            GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, rb)
            GL.glRenderbufferStorageMultisample(GL.GL_RENDERBUFFER, samples, fmt, self.w, self.h)
            GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, at, GL.GL_RENDERBUFFER, rb)
        assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        return fb

    def load(self, data, layout):
        """Uploads instance data; layout: (location, parts, offset, whole numbers?) with the bytes per instance last."""
        import ctypes
        GL = self.gl
        vao, vbo = GL.glGenVertexArrays(1), GL.glGenBuffers(1)
        GL.glBindVertexArray(vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, vbo)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, len(data), data, GL.GL_STATIC_DRAW)
        *parts, stride = layout
        for loc, n, off, whole in parts:
            GL.glEnableVertexAttribArray(loc)
            if whole:
                GL.glVertexAttribIPointer(loc, n, GL.GL_UNSIGNED_INT, stride, ctypes.c_void_p(off))
            else:
                GL.glVertexAttribPointer(loc, n, GL.GL_FLOAT, False, stride, ctypes.c_void_p(off))
            GL.glVertexAttribDivisor(loc, 1)
        self.made.append((vao, vbo))
        return vao, len(data) // stride

    def forget(self):
        for vao, vbo in self.made:
            self.gl.glDeleteVertexArrays(1, [vao])
            self.gl.glDeleteBuffers(1, [vbo])
        self.made = []

    def scene(self, shot, shells):
        faces = fetch(pick_tiles(shot, self.h))
        self.tiles = [(k, *self.load(d, ((0, 2, 0, True), 8))) for k, d in faces.items()]
        self.bursts = [Burst(f, shells, shot["keys"], i, shot.get("proxy_beyond", 800)) for i, f in enumerate(shot["fireworks"])]
        stars = ((0, 3, 0, False), (1, 3, 12, False), (2, 2, 24, False), 32)
        self.fires = [(b, *self.load(b.stars.tobytes(), stars)) for b in self.bursts]
        head = np.zeros((1, 8), np.float32)
        self.dot = self.load(head.tobytes(), stars)
        return sum(len(d) // 8 for d in faces.values())

    def frame(self, shot, t, min_px, max_px):
        GL, v = self.gl, View(shot["keys"], t)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.smooth)
        GL.glViewport(0, 0, self.w, self.h)
        GL.glClearColor(0.085, 0.095, 0.125, 1)
        GL.glDepthMask(True)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glDisable(GL.GL_BLEND)
        self.use(self.city, view=v.m, fogAt=5200.0, palette=0)
        for (level, tx, tz), vao, n in self.tiles:
            size = level * 128
            self.use(self.city, cell=float(level), origin=np.array([tx * size, tiles.Y0, tz * size]) - v.p)
            GL.glBindVertexArray(vao)
            GL.glDrawArraysInstanced(GL.GL_TRIANGLE_STRIP, 0, 4, n)
        GL.glDepthMask(False)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendEquation(GL.GL_MAX)  # the brighter of the two: packed stars keep their colour
        px = self.h / 1080
        shared = dict(view=v.m, pxPerBlock=self.h / 2 / v.th, minPx=float(min_px * px), maxPx=float(max_px * px))
        for b, vao, n in self.fires:
            age, d = (t - b.t) * 20, b.d
            if 0 <= age <= b.ends:
                trail = float(d.get("streak_life", 10)) if d.get("streak") and age < d["streak"] + d.get("streak_life", 10) else 0.0
                tint = b.tint(t - b.t)
                self.use(self.star, **shared, at=b.at - v.p, age=float(age), life=float(b.life), coast=float(d.get("coast", 0)),
                         coastTicks=float(d.get("coast_ticks", 30)), drag=float(d.get("drag") or 0.91), gravity=float(d.get("gravity", 1)),
                         sinkMax=float(d.get("sink_max", 1)), sinkAfter=float(d.get("sink_after", 0)), dissolve=float(d.get("dissolve_at", 0)), going=float(b.going),
                         star=float(d.get("star", 0.6)), trail=trail, steps=12 if trail else 1, twinkle=bool(d.get("twinkle")),
                         tint=(*tint, 1) if tint else (0, 0, 0, 0))
                solid = d["shape"] == "image" and not trail  # a shape's stars hide what is behind them: black ones are its pupils
                self.use(self.star, solid=solid)
                (GL.glDisable if solid else GL.glEnable)(GL.GL_BLEND)
                GL.glDepthMask(solid)
                GL.glBindVertexArray(vao)
                GL.glDrawArraysInstanced(GL.GL_POINTS, 0, 12 if trail else 1, n)
                GL.glEnable(GL.GL_BLEND)
                GL.glDepthMask(False)
            elif -b.rise <= t - b.t < 0:
                # the rocket: a bright head and what it left in the last few ticks, slowing down toward the burst
                vao, n = self.dot
                GL.glBindVertexArray(vao)
                back = d.get("tail", 4)
                for i in range(back * 2 + 1):
                    u = (t - i / 40 - b.t + b.rise) / b.rise
                    if u < 0:
                        break
                    at = b.start + (b.at - b.start) * (1 - (1 - u) ** 2)
                    self.use(self.star, **shared, at=at - v.p, age=0.0, life=1e6, coast=0.0, drag=0.9, gravity=0.0, dissolve=0.0, going=0.0,
                             star=float(d.get("rocket_size", 0.5)), trail=0.0, steps=1, twinkle=False, solid=False,
                             tint=(*[c * (1 - i / (back * 2 + 1)) for c in b.rocket], 1))
                    GL.glDrawArraysInstanced(GL.GL_POINTS, 0, 1, n)
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, self.smooth)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, self.flat)
        GL.glBlitFramebuffer(0, 0, self.w, self.h, 0, 0, self.w, self.h, GL.GL_COLOR_BUFFER_BIT, GL.GL_NEAREST)
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, self.flat)
        raw = GL.glReadPixels(0, 0, self.w, self.h, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
        return np.frombuffer(raw, np.uint8).reshape(self.h, self.w, 3)[::-1], v


def label(img, shot, t, view, bursts, fonts):
    """The shot and time, and each firework's number: beside its rocket's target from launch, on the burst after."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    big, small = fonts
    w, h = im.size
    dr.text((w * 0.015, h * 0.02), f"{shot['name']}   {t:4.1f} s", font=big, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for i, b in enumerate(bursts, 1):
        if not -b.rise <= t - b.t <= b.life / 20 * 0.85:
            continue
        s = view.screen(b.at)
        if s and -0.05 < s[0] < 1.05 and -0.05 < s[1] < 1.05:
            x, y = min(max(s[0] * w, 12), w - 12), min(max(s[1] * h, 12), h - 12)
            dr.text((x, y), str(i), font=small, anchor="mm", fill=(255, 255, 255) if t >= b.t else (255, 200, 90), stroke_width=2, stroke_fill=(0, 0, 0))
    return np.asarray(im)


def together(a, shots, out):
    """Many shots: four runs of this script draw them side by side, a shot at a time, and the parts are joined."""
    from concurrent.futures import ThreadPoolExecutor
    # what is missing of the city first, once, rather than by several runs at the same time
    need = {k for s in shots for k in pick_tiles(s, a.height)}
    fetch(sorted(need))
    with tempfile.TemporaryDirectory() as tmp:
        def one(s):
            part = os.path.join(tmp, s["name"] + ".mp4")
            subprocess.run([sys.executable, os.path.abspath(__file__), part, s["name"], "--shots", a.shots, "--height", str(a.height), "--silent",
                            *(["--plain"] if a.plain else [])], check=True)
            return part
        with ThreadPoolExecutor(4) as ex:  # (the longest first; joined in the film's order)
            jobs = {s["name"]: ex.submit(one, s) for s in sorted(shots, key=lambda s: -s["duration"])}
            parts = [jobs[s["name"]].result() for s in shots]
        listing = os.path.join(tmp, "parts.txt")
        with open(listing, "w") as fh:
            fh.writelines(f"file '{p}'\n" for p in parts)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", "-movflags", "+faststart", out],
                       check=True)


def add_sound(a, shots, silent):
    """The fireworks' sound, alone or under a song."""
    import sound
    with tempfile.TemporaryDirectory() as tmp:
        wav, length = os.path.join(tmp, "sound.wav"), sum(round(s["duration"] * 24) / 24 for s in shots)
        sound.main(None, wav, a.minecraft, shots)
        sound.join(silent, wav, a.out, a.music, a.music_from, length)
    os.remove(silent)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("names", nargs="*")
    a.add_argument("--shots", default=os.path.join(HERE, "wwy.json"))
    a.add_argument("--plain", action="store_true")
    a.add_argument("--height", type=int)
    a.add_argument("--still", type=float)
    a.add_argument("--minecraft", action="store_true")
    a.add_argument("--silent", action="store_true")
    a.add_argument("--music")
    a.add_argument("--music-from", type=float, default=0)
    a = a.parse_args()
    with open(a.shots) as fh:
        root = json.load(fh)
    global ASPECT
    ASPECT = root.get("aspect", ASPECT)
    a.height = a.height or (720 if ASPECT > 1 else 1280)
    shots = [s for s in root["shots"] if not a.names or s["name"] in a.names or s["name"].split("_")[0] in a.names
             or s["name"].split("_", 1)[-1] in a.names]
    if not shots:
        sys.exit("no such shot; there are: " + ", ".join(s["name"] for s in root["shots"]))
    if len(shots) > 3 and a.still is None:
        silent = a.out if a.silent else a.out + ".silent.mp4"
        together(a, shots, silent)
        return a.silent or add_sound(a, shots, silent)
    from PIL import Image, ImageFont
    font = "C:/Windows/Fonts/segoeuib.ttf"
    fonts = [ImageFont.truetype(font, round(a.height * min(1, ASPECT * 1.2) * k)) for k in (0.032, 0.036)]
    paint, fps = Painter(a.height), root["fps"]
    pipe, silent = None, a.out if a.silent else a.out + ".silent.mp4"
    for s in shots:
        t0 = time.time()
        faces = paint.scene(s, root["shells"])
        t1 = time.time()
        times = [a.still] if a.still is not None else [i / fps for i in range(round(s["duration"] * fps))]
        for t in times:
            img, view = paint.frame(s, t, s.get("min_px", root["min_px"]), s.get("max_px", root["max_px"]))
            if not a.plain:
                img = label(img, s, t, view, paint.bursts, fonts)
            if a.still is not None:
                Image.fromarray(img).save(a.out if len(shots) == 1 else f"{a.out[:-4]}_{s['name']}.png")
                continue
            if pipe is None:
                pipe = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{paint.w}x{paint.h}",
                                         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "25",
                                         "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
            pipe.stdin.write(img.tobytes())
        paint.forget()
        print(f"{s['name']}: {len(times)} frames, {faces / 1e6:.1f} M faces, city {t1 - t0:.1f} s, drawing {time.time() - t1:.1f} s", flush=True)
    if pipe:
        pipe.stdin.close()
        if pipe.wait():
            sys.exit("ffmpeg failed")
        if not a.silent:
            add_sound(a, shots, silent)


if __name__ == "__main__":
    main()
