"""The showcase in the opening of the wide version: every shape of its fireworks as a build of real blocks, on lit terraces in
Tokyo Bay (north of Rainbow Bridge), the nine-tailed fox alone in front. Writes cine-out/showcase.bin for Cine.java's "blocks"
dressing, and cine/showcase.json: where everything stands. For the world copy tokyo23-demo only.

Run: python cine/showcase.py <out.bin>
All fronts face north (-z): whoever looks at them looks south, their right hand to the west, so a shape's x runs west.
"""
import json
import os
import re
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview_tiles  # noqa: E402

WATER = -96                      # the bay's surface (its top water block)
FLOOR = WATER + 4                # the plaza's floor
WEST, EAST = -560, 760           # the platform, across
NORTH, TERRACES = 3900, 4090     # the plaza's north edge, and where the first terrace starts
DEEP, STEP, GAP = 92, 20, 14     # a terrace: how deep, how much higher than the last; blocks between two builds
MID = (WEST + EAST) // 2
FOX_Z = 4000                     # the fox's front
PAD = (100, 3940)                # the middle of the launch pad
TABLE = (103, 3938)              # the crafting table
GLOW, HUSH = "light:11", "light:6"  # the lamps that touch a build, and those over the floor (white: Photon's BLOCKLIGHT_G and _B at 1.00)
MAX = 256                        # blocks a build may be long (BuildShape.MAX_AXIS)
SOLID = re.compile(r"(white|orange|magenta|light_blue|yellow|lime|pink|gray|light_gray|cyan|purple|blue|brown|green|red|black)_(concrete|wool|terracotta)"
                   r"|terracotta|gold_block|quartz_block|snow_block|bone_block|honeycomb_block|smooth_sandstone|calcite|deepslate|"
                   r"(oak|spruce|birch|jungle|acacia|dark_oak|mangrove|cherry|bamboo|crimson|warped)_planks|lapis_block|emerald_block|"
                   r"diamond_block|nether_wart_block|warped_wart_block|smooth_stone|packed_ice|prismarine|dark_prismarine|coal_block")


def lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def blocks():
    tex = preview_tiles.texture_colours()
    with zipfile.ZipFile(preview_tiles.JAR) as z:
        names = [m[1] for m in (re.fullmatch(r"assets/minecraft/blockstates/([a-z0-9_]+)\.json", n) for n in z.namelist()) if m]
    names = [n for n in names if SOLID.fullmatch(n)]
    return names, lab([preview_tiles.block_colour(n, tex) for n in names])


OWN = {"kitsune": {"#C7B28D": "quartz_block", "#8B7C62": "bone_block"}}  # (the nearest to its cream, birch planks, looks khaki in white light)


def shape(name, names, colours):
    """A shape's blocks as (x, y, z, block number), from its front lower left corner as its viewer sees it."""
    import sculpt
    with open(os.path.join(HERE, "shapes", name + ".json")) as fh:
        d = json.load(fh)
    p = np.array([q[:3] for q in d["points"]], float)
    kinds = [d["colors"][q[3]] for q in d["points"]]
    size = np.array([d["w"], d["h"], d["d"]])
    if size.max() > MAX:
        p *= (MAX - 1) / (size.max() - 1)
    p = np.round(p).astype(int)
    p -= p.min(0)
    look = {}
    for c in set(kinds):
        want = lab([int(c[i:i + 2], 16) for i in (1, 3, 5)])
        look[c] = int(np.argmin(((colours - want) ** 2).sum(-1)))
        if c in OWN.get(name, {}): look[c] = names.index(OWN[name][c])
    out = np.column_stack([p, [look[c] for c in kinds]])
    _, first = np.unique(out[:, :3], axis=0, return_index=True)
    return out[first]


def grown(v):
    """The filled cells and all that touch one of their faces."""
    out = v.copy()
    out[1:] |= v[:-1]
    out[:-1] |= v[1:]
    out[:, 1:] |= v[:, :-1]
    out[:, :-1] |= v[:, 1:]
    out[:, :, 1:] |= v[:, :, :-1]
    out[:, :, :-1] |= v[:, :, 1:]
    return out


def main():
    with open(os.path.join(HERE, "song_wide.json")) as fh:
        used = sorted({f["file"][7:-5] for s in json.load(fh)["shots"] for f in s["fireworks"] if f.get("file")})
    names, colours = blocks()
    builds = {n: shape(n, names, colours) for n in used + ["blossom", "foxfire", "kitsune"]}
    extra = ["black_concrete", "sea_lantern", "gray_concrete", "light_gray_concrete", "crafting_table", "air", GLOW, HUSH]
    table = names + ["@" + e for e in extra]
    B = {e: len(names) + i for i, e in enumerate(extra)}
    out, places = [], {}

    def put(name, east, floor, front):
        """`east`: the x of its left edge as seen (the shape's x runs west from there)."""
        q = builds[name]
        w, h, d = q[:, :3].max(0) + 1
        at = np.column_stack([east - q[:, 0], floor + 1 + q[:, 1], front + q[:, 2], q[:, 3]])
        out.append(at)
        places[name] = {"a": [int(east - w + 1), floor + 1, front], "b": [int(east), int(floor + h), int(front + d - 1)], "blocks": len(q)}
        # an invisible lamp in every empty block that touches it: all of it equally light, with no pools of light
        pad = 2
        box = np.zeros((h + 2 * pad, d + 2 * pad, w + 2 * pad), bool)
        low = at[:, :3].min(0) - pad
        box[tuple((at[:, :3] - low)[:, i] for i in (1, 2, 0))] = True
        y, z, x = np.nonzero(grown(box) & ~box)
        lamps = np.column_stack([x, y, z]) + low
        lamps = lamps[lamps[:, 1] > floor]
        out.append(np.column_stack([lamps, np.full(len(lamps), B[GLOW])]))

    def slab(x0, x1, y, z0, z1):
        X, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(z0, z1 + 1), indexing="ij")
        X, Z = X.ravel(), Z.ravel()
        lamp = ((Z == z0) | (X == x0) | (X == x1)) & ((X + Z) % 6 == 0)
        grid = ((X - MID) % 12 == 0) | ((Z - NORTH) % 12 == 0)
        out.append(np.column_stack([X, np.full(len(X), y), Z, np.where(lamp, B["sea_lantern"], np.where(grid, B["light_gray_concrete"], B["gray_concrete"]))]))
        if y == FLOOR:
            out.append(np.column_stack([X, np.full(len(X), y + 1), Z, np.full(len(X), B[HUSH])]))

    # rows from the front: small ones first, each row filled up to the platform's width
    left = sorted((n for n in builds if n != "kitsune"), key=lambda n: builds[n][:, 1].max())
    rows, wide = [], EAST - WEST - 20
    while left:
        row, room = [], wide
        for n in list(left):
            w = builds[n][:, 0].max() + 1 + GAP
            if w <= room:
                row.append(n)
                room -= w
                left.remove(n)
        rows.append((row, room + GAP))
    slab(WEST, EAST, FLOOR, NORTH, TERRACES - 1)
    for i, (row, room) in enumerate(rows):
        floor, z0 = FLOOR + STEP * (i + 1), TERRACES + DEEP * i
        deep = int(max(builds[n][:, 2].max() for n in row)) + 1
        slab(WEST, EAST, floor, z0, z0 + DEEP - 1)
        X, Y = np.meshgrid(np.arange(WEST, EAST + 1), np.arange(floor - STEP + 1, floor), indexing="ij")
        out.append(np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z0), np.full(X.size, B["black_concrete"])]))
        row = row[::2] + row[1::2][::-1]  # the widest in the middle
        gap, x = room / (len(row) + 1), EAST - 10
        for n in row:
            x -= gap
            put(n, int(x), floor, z0 + 5)
            x -= builds[n][:, 0].max() + 1 + GAP
        print(f"row {i + 1}: {len(row)} builds, {deep} deep, floor {floor}: {' '.join(row)}")
    w = builds["kitsune"][:, 0].max() + 1
    put("kitsune", MID + int(w) // 2, FLOOR, FOX_Z)
    a, b = places["kitsune"]["a"], places["kitsune"]["b"]
    # the launch pad, let into the floor
    X, Z = (v.ravel() for v in np.meshgrid(np.arange(-3, 4), np.arange(-3, 4), indexing="ij"))
    edge = np.maximum(abs(X), abs(Z)) == 3
    out.insert(0, np.column_stack([X + PAD[0], np.full(X.size, FLOOR), Z + PAD[1], np.where(edge, B["sea_lantern"], B["light_gray_concrete"])]))
    out.insert(0, np.array([(TABLE[0], FLOOR + 1, TABLE[1], B["crafting_table"])]))
    # two opposite corners of the fox's box: free here, Demo.java puts a glowing block there to click with the wand
    corners = [tuple(a), tuple(b)]
    have = {tuple(q) for q in out[-2][:, :3]}
    print("corners free:", [c not in have for c in corners])
    out.append(np.array([(*c, B["air"]) for c in corners]))
    q = np.concatenate(out).astype("<i4")
    q = q[np.argsort(np.maximum(q[:, 3], B["air"]), kind="stable")]  # lamps only where no block stands
    q = q[np.sort(np.unique(q[:, :3], axis=0, return_index=True)[1])]
    order = np.lexsort((q[:, 1], q[:, 2] >> 4, q[:, 0] >> 4))  # (chunk by chunk)
    q = q[order]
    with open(sys.argv[1], "wb") as fh:
        text = "\n".join(t.lstrip("@") for t in table).encode()
        fh.write(struct.pack("<ii", len(text), len(q)) + text + q.tobytes())
    with open(os.path.join(HERE, "showcase.json"), "w") as fh:
        json.dump({"floor": FLOOR, "platform": [WEST, NORTH, EAST, TERRACES + DEEP * len(rows) - 1], "rows": len(rows),
                   "corners": [list(map(int, c)) for c in corners], "builds": places}, fh, indent=1)
    print(f"{len(builds)} builds, {sum(len(v) for v in builds.values())} blocks of theirs, {len(q)} in all; {len(names)} kinds of block to choose from")


if __name__ == "__main__":
    main()
