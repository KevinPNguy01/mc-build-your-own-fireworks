"""Turns the filming world into light 3D tiles for the test videos (cine/preview.py).

Each tile is 128 cells square; a cell is 1, 2, 4, 8 or 16 blocks (its level). A test video draws fine tiles near the
camera and coarse ones far away. Tiles are lists of flat-coloured faces, 8 bytes each:

    word 0: x (7 bits) | z (7) | y (9) | face (3) | y again (1, its top bit)   cell position; faces: 0 top 1 bottom 2 west 3 east 4 north 5 south
    word 1: colour (8) | width-1 (7) | height-1 (9)      a run of equal faces is one face

Run: python cine/preview_tiles.py            every region the shots in wwy.json look at (about 5 minutes, once)
     python cine/preview_tiles.py --redo     the same, from scratch (after the world changed)
Env: PREVIEW_CACHE (default D:/tokyo-mc-data/cinegame/preview-cache), CINE_WORLD (the world's region folder).
"""
import io
import json
import math
import os
import re
import struct
import sys
import time
import zipfile
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("PREVIEW_CACHE", "D:/tokyo-mc-data/cinegame/preview-cache")
REGIONS = os.environ.get("CINE_WORLD", "D:/tokyo-mc-data/cinegame/saves/tokyo23-cine/dimensions/minecraft/overworld/region")
JAR = os.environ.get("MINECRAFT_JAR", os.path.expanduser("~/.gradle/caches/fabric-loom/26.4/minecraft-client.jar"))
Y0, HEIGHT = -160, 768          # the lowest block kept, and how many up from there
LEVELS = (1, 2, 4, 8, 16)
GLOW = 128                      # colours from here up give off light

# ---------------------------------------------------------------- colours

EMISSIVE = re.compile(r"lantern|glowstone|shroomlight|froglight|torch|_light$|^light$|end_rod|magma|lava$|beacon|"
                      r"campfire|candle|copper_bulb|redstone_lamp|jack_o")
SKIP = re.compile(r"air$|^light$|barrier|structure_void|rail$|tripwire|_carpet$|button|pressure_plate|short_grass|"
                  r"tall_grass|fern|flower|sapling|vine$|_sign$|snow$|ladder|dandelion|poppy|tulip|bush$|petals|litter")


def texture_colours():
    """Average colour of every block texture in the local Minecraft jar, by texture name."""
    from PIL import Image
    out = {}
    with zipfile.ZipFile(JAR) as z:
        for n in z.namelist():
            m = re.fullmatch(r"assets/minecraft/textures/block/([a-z0-9_]+)\.png", n)
            if m:
                a = np.asarray(Image.open(io.BytesIO(z.read(n))).convert("RGBA"), float)
                w = a[..., 3:] / 255
                if w.sum() > 0:
                    out[m[1]] = tuple((a[..., :3] * w).sum((0, 1)) / w.sum())
    return out


def block_colour(name, tex):
    tint = None
    if "leaves" in name or name in ("grass_block", "short_grass"):
        tint = (0.45, 0.62, 0.32)
    if name == "water":
        return (38, 62, 120)
    if name == "lava":
        return (230, 110, 30)
    base = re.sub(r"^waxed_|^infested_|^petrified_", "", name)
    stem = re.sub(r"_(slab|stairs|wall|fence|fence_gate|pane|trapdoor|door|bars|grate|chain)$", "", base)
    tries = [base]
    for s in (stem, stem + "s", stem + "_planks", stem + "_block", stem.replace("smooth_", ""), stem.replace("_wood", "_log")):
        tries += [s, s + "_top", s + "_side", s + "_bottom", s + "_block_side", s + "_front", s + "_on"]
    if "quartz" in stem:
        tries.insert(0, "quartz_block_bottom")
    if name == "grass_block":
        tries.insert(0, "grass_block_top")
    for t in tries:
        if t in tex:
            c = tex[t]
            return tuple(a * b for a, b in zip(c, tint)) if tint else c
    return (128, 128, 128)


def palette():
    """256 colours: 1-127 plain, 128-255 glowing, picked to cover every block's own colour. Saved in the cache."""
    path = os.path.join(CACHE, "palette.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    tex = texture_colours()
    with zipfile.ZipFile(JAR) as z:
        names = [m[1] for m in (re.fullmatch(r"assets/minecraft/blockstates/([a-z0-9_]+)\.json", n) for n in z.namelist()) if m]
    ids, groups = {}, {False: [], True: []}
    for n in names:
        if SKIP.search(n) and not (EMISSIVE.search(n) and n != "light"):
            ids[n] = 0
        else:
            groups[bool(EMISSIVE.search(n))].append((n, block_colour(n, tex)))
    colours = [[0, 0, 0]] * 256
    for glow, items in groups.items():
        first, room = (GLOW, 128) if glow else (1, 127)
        a = np.array([c for _, c in items])
        # k-means with a fixed start: the same colours every time
        rng = np.random.default_rng(1)
        k = min(room, len(np.unique(a.round(), axis=0)))
        cen = np.unique(a.round(), axis=0)[rng.permutation(len(np.unique(a.round(), axis=0)))[:k]]
        for _ in range(25):
            lab = ((a[:, None] - cen[None]) ** 2).sum(2).argmin(1)
            cen = np.array([a[lab == i].mean(0) if (lab == i).any() else cen[i] for i in range(k)])
        lab = ((a[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for i in range(k):
            colours[first + i] = [int(round(v)) for v in cen[i]]
        for (n, _), i in zip(items, lab):
            ids[n] = first + int(i)
    p = {"colours": colours, "ids": ids}
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(p, fh)
    return p


# ---------------------------------------------------------------- world files

_SIZES = {1: 1, 2: 2, 3: 4, 4: 8, 5: 4, 6: 8}


def _nbt(b):
    """Just enough NBT: compounds to dicts, long arrays to numpy, other arrays skipped."""
    p = 0
    u16, i32 = struct.Struct(">H").unpack_from, struct.Struct(">i").unpack_from

    def text():
        nonlocal p
        n = u16(b, p)[0]
        v = b[p + 2:p + 2 + n]
        p += 2 + n
        return v

    def value(t):
        nonlocal p
        if t in _SIZES:
            v = int.from_bytes(b[p:p + _SIZES[t]], "big", signed=True) if t < 5 else None
            p += _SIZES[t]
            return v
        if t == 8:
            return text()
        if t in (7, 11, 12):
            n = i32(b, p)[0]
            w = {7: 1, 11: 4, 12: 8}[t]
            v = np.frombuffer(b, ">u8", n, p + 4) if t == 12 else None
            p += 4 + n * w
            return v
        if t == 9:
            e, n = b[p], i32(b, p + 1)[0]
            p += 5
            return [value(e) for _ in range(n)]
        d = {}
        while True:
            e = b[p]
            p += 1
            if e == 0:
                return d
            k = text()
            d[k] = value(e)

    t = b[0]
    p = 1
    text()
    return value(t)


def _name(entry):
    if isinstance(entry, dict):
        entry = entry.get(b"") or entry.get(b"id") or entry.get(b"Name") or b""
    return entry.decode().removeprefix("minecraft:")


def region_blocks(rx, rz, ids):
    """The region's blocks as colour numbers, [y][z][x], or None if it has none."""
    path = os.path.join(REGIONS, f"r.{rx}.{rz}.mca")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        d = fh.read()
    vol = np.zeros((HEIGHT, 512, 512), np.uint8)
    for i in range(1024):
        at = int.from_bytes(d[i * 4:i * 4 + 3], "big") * 4096
        if not at:
            continue
        size, kind = int.from_bytes(d[at:at + 4], "big"), d[at + 4]
        raw = d[at + 5:at + 4 + size]
        try:
            root = _nbt(zlib.decompress(raw) if kind == 2 else zlib.decompress(raw, 31) if kind == 1 else raw)
        except Exception:  # a chunk being written, or an unknown packing: leave a gap
            continue
        cx, cz = i % 32 * 16, i // 32 * 16
        for s in root.get(b"sections", ()):
            y = s.get(b"Y")
            bs = s.get(b"block_states")
            if y is None or not bs:
                continue
            y = (y - 256 if y > 127 else y) * 16 - Y0
            if y < 0 or y >= HEIGHT:
                continue
            pal = np.array([ids.get(_name(e), 1) for e in bs[b"palette"]], np.uint8)
            if not pal.any():
                continue
            data = bs.get(b"data")
            if data is None:
                vol[y:y + 16, cz:cz + 16, cx:cx + 16] = pal[0]
                continue
            bits = max(4, int(len(pal) - 1).bit_length())
            per = 64 // bits
            idx = ((data.astype(np.uint64)[:, None] >> (np.arange(per, dtype=np.uint64) * np.uint64(bits)))
                   & np.uint64((1 << bits) - 1)).reshape(-1)[:4096].astype(np.intp)
            vol[y:y + 16, cz:cz + 16, cx:cx + 16] = pal[np.minimum(idx, len(pal) - 1)].reshape(16, 16, 16)
    return vol if vol.any() else None


def halve(v):
    """Half the resolution. A cell is filled if any of its eight blocks is, so thin things survive; it takes a glowing
    colour if there is one (highest number), else the colour of its highest block (roofs over the walls under them)."""
    h, d, w = v.shape
    p = v.reshape(h // 2, 2, d // 2, 2, w // 2, 2).transpose(0, 2, 4, 1, 3, 5).reshape(h // 2, d // 2, w // 2, 8)
    top, low = p[..., 4:], p[..., :4]
    t = top.max(3)
    out = np.where(t > 0, t, low.max(3))
    glow = p.max(3)
    return np.where(glow >= GLOW, glow, out).astype(np.uint8)


# ---------------------------------------------------------------- faces


def mesh(v):
    """The visible faces of a tile's cells ([y][z][x]), runs of the same colour joined."""
    ys = np.flatnonzero(v.any((1, 2)))
    if not len(ys):
        return b""
    lo, hi = ys[0], ys[-1] + 1
    v = v[lo:hi]
    h, d, w = v.shape
    pad = np.zeros((h + 2, d + 2, w + 2), bool)
    pad[1:-1, 1:-1, 1:-1] = v > 0
    solid = pad[1:-1, 1:-1, 1:-1]
    seen = [~pad[2:, 1:-1, 1:-1], ~pad[:-2, 1:-1, 1:-1], ~pad[1:-1, 1:-1, :-2], ~pad[1:-1, 1:-1, 2:], ~pad[1:-1, :-2, 1:-1], ~pad[1:-1, 2:, 1:-1]]
    seen[1][0] = False  # the underside of the world
    out = []
    for face in range(6):
        c = np.where(solid & seen[face], v, 0)
        # runs go along x on flat faces and north/south walls, along z on east/west walls; then equal runs are stacked
        # (along z on flat faces, along y on walls). Bring both to [layer][stack][run].
        if face < 2:
            g = c  # y, z, x
        elif face < 4:
            g = c.transpose(2, 0, 1)  # x, y, z
        else:
            g = c.transpose(1, 0, 2)  # z, y, x
        left = np.zeros_like(g)
        left[..., 1:] = g[..., :-1]
        start = (g > 0) & (g != left)
        right = np.zeros_like(g)
        right[..., :-1] = g[..., 1:]
        end = (g > 0) & (g != right)
        a, b, r0 = np.nonzero(start)
        if not len(a):
            continue
        r1 = np.nonzero(end)[2]
        col = g[a, b, r0]
        # stack: the same run (start, length, colour) on the next row
        key = np.lexsort((b, r1, r0, a))
        a, b, r0, r1, col = a[key], b[key], r0[key], r1[key], col[key]
        new = np.ones(len(a), bool)
        new[1:] = ~((a[1:] == a[:-1]) & (r0[1:] == r0[:-1]) & (r1[1:] == r1[:-1]) & (col[1:] == col[:-1]) & (b[1:] == b[:-1] + 1))
        first = np.flatnonzero(new)
        tall = np.diff(np.append(first, len(a)))
        a, b, r0, wide, col = a[first], b[first], r0[first], (r1 - r0 + 1)[first], col[first]
        if face < 2:
            y, z, x = a, b, r0
        elif face < 4:
            x, y, z = a, b, r0
        else:
            z, y, x = a, b, r0
        w0 = x.astype(np.uint32) | z.astype(np.uint32) << 7 | ((y + lo) & 511).astype(np.uint32) << 14 | np.uint32(face) << 23 | ((y + lo) >> 9).astype(np.uint32) << 26
        w1 = col.astype(np.uint32) | (wide - 1).astype(np.uint32) << 8 | (tall - 1).astype(np.uint32) << 15
        out.append(np.stack((w0, w1), 1))
    return np.concatenate(out).astype("<u4").tobytes() if out else b""


def tile_path(level, tx, tz):
    return os.path.join(CACHE, str(level), f"{tx}.{tz}.bin")


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def build_region(job):
    """All tiles of a region down to 4-block cells, and its coarse blocks for the bigger tiles."""
    rx, rz, finest = job
    ids = palette()["ids"]
    vol = region_blocks(rx, rz, ids)
    n = 0
    for level in (1, 2, 4):
        if vol is not None and level >= finest:
            per = 4 // level  # tiles along the region's side
            for i in range(per):
                for j in range(per):
                    data = mesh(vol[:, j * 128:(j + 1) * 128, i * 128:(i + 1) * 128])
                    _save(tile_path(level, rx * per + i, rz * per + j), data)
                    n += len(data) // 8
        if vol is not None:
            vol = halve(vol)
    buf = io.BytesIO()
    np.savez_compressed(buf, v=vol if vol is not None else np.zeros((0, 0, 0), np.uint8))  # 8-block cells
    _save(os.path.join(CACHE, "coarse", f"{rx}.{rz}.npz"), buf.getvalue())
    _save(os.path.join(CACHE, "done", f"{rx}.{rz}"), str(finest).encode())
    return rx, rz, n


def build_coarse(level, tx, tz):
    """A tile of 8- or 16-block cells, joined from its regions."""
    side = level // 4                 # regions along the tile's side
    cells = 128 // side
    v = np.zeros((HEIGHT // level, 128, 128), np.uint8)
    for i in range(side):
        for j in range(side):
            p = os.path.join(CACHE, "coarse", f"{tx * side + i}.{tz * side + j}.npz")
            if os.path.exists(p):
                c = np.load(p)["v"]
                if c.size:
                    if level == 16:
                        c = halve(c)
                    v[:len(c), j * cells:(j + 1) * cells, i * cells:(i + 1) * cells] = c
    data = mesh(v)
    _save(tile_path(level, tx, tz), data)
    return data


def wanted():
    """Regions the shots look at, with the finest level each needs: {(rx, rz): level}. Near the camera (or far down a
    long lens) single blocks; out to 4,000 blocks at least the coarse ones."""
    with open(os.path.join(HERE, "wwy.json")) as fh:
        shots = json.load(fh)["shots"]
    need = {}
    for s in shots:
        for k in s["keys"]:
            px, pz = k["p"][0], k["p"][2]
            aim = math.atan2(k["look"][2] - pz, k["look"][0] - px)
            half = math.degrees(math.atan(math.tan(math.radians(k["fov"]) / 2) * 16 / 9)) + 12
            zoom = math.tan(math.radians(25)) / math.tan(math.radians(k["fov"]) / 2)
            r = 9
            for rx in range(math.floor(px / 512) - r, math.floor(px / 512) + r + 1):
                for rz in range(math.floor(pz / 512) - r, math.floor(pz / 512) + r + 1):
                    dx, dz = rx * 512 + 256 - px, rz * 512 + 256 - pz
                    dist = max(0.0, math.hypot(dx, dz) - 362)
                    if dist > 4000:
                        continue
                    off = abs((math.degrees(math.atan2(dz, dx) - aim) + 180) % 360 - 180)
                    seen = dist < 200 or off < half + math.degrees(math.atan2(362, max(1, math.hypot(dx, dz))))
                    d = dist / zoom if seen else dist * 1.5
                    if not seen and dist > 1500:
                        continue
                    level = 1 if d < 450 else 2 if d < 1000 else 4
                    need[rx, rz] = min(level, need.get((rx, rz), 9))
    return need


def done_level(rx, rz):
    try:
        with open(os.path.join(CACHE, "done", f"{rx}.{rz}")) as fh:
            return int(fh.read())
    except (OSError, ValueError):
        return 99


def main():
    redo = "--redo" in sys.argv
    palette()
    jobs = [(rx, rz, lv) for (rx, rz), lv in wanted().items() if redo or done_level(rx, rz) > lv]
    jobs.sort(key=lambda j: j[2])
    print(f"{len(jobs)} regions to convert", flush=True)
    t0, faces = time.time(), 0
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", min(12, os.cpu_count() or 4)))) as ex:
        for i, f in enumerate(as_completed([ex.submit(build_region, j) for j in jobs]), 1):
            faces += f.result()[2]
            if i % 25 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} regions, {faces / 1e6:.0f} M faces, {time.time() - t0:.0f} s", flush=True)
    if jobs:  # the big tiles are joined again from the new regions when a test video next needs them
        for level in (8, 16):
            d = os.path.join(CACHE, str(level))
            for f in os.listdir(d) if os.path.isdir(d) else ():
                os.remove(os.path.join(d, f))


if __name__ == "__main__":
    main()
