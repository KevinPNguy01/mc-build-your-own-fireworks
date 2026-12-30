"""What comes before the wide version's first scene: the mod itself, played in first person (00_demo), then the rocket it made, seen
from the air (00_fox). Writes cine/song_demo.json (00_demo as it is played and filmed) and cine/song_demo_cut.json (as retime.py makes it,
and 00_fox, to film from there), for the world copy tokyo23-demo with the showcase in it (cine/showcase.py).

The song: a first hit at 42.90 s (the rocket is put down), the kick at 43.06, bar lines at 53.621 - n * 4 beats. The aerial scene
is the last 23 beats before the wide version starts. Run: python cine/song_demo.py <blocks.bin>
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import song_cut  # noqa: E402
from song_cut import BEAT, CYAN, GOLD, PINK, VIOLET, WHITE  # noqa: E402
from player import EYE, Player  # noqa: E402
from retime import clock  # noqa: E402
from vertical import WIDE, look, seen  # noqa: E402

FIRST = 53.621                                  # the wide version's first scene, in the song
HIT = 42.90                                     # the rocket goes down
FOX = round(23 * BEAT * 24) / 24                # the aerial scene
GIVE = {"0": "fireworkwand:firework_wand", "12": "minecraft:paper", "15": "minecraft:gunpowder"}
CUT = FIRST - FOX                               # a second later the film cuts to the air
FLOOR = -91                                     # the plaza, underfoot
LOW, TOP = (21, -91, 4000), (180, 9, 4049)      # two opposite corners of the fox's box: a glowing block each, to click on
OLD = (21, 9, 4049), (180, -91, 4000), (21, -91, 4049), (180, 9, 4000)  # (where they stood before)
WALK = 120                                      # blocks of the way up without running (it is as high as it is long)
SEED = 16
FILMED = 72                                     # frames a second to film the demo at: what is sped up is blurred from them
CLIMB, BACK = 7.4, 5.0                          # how many times as fast the way up and the way back go in the cut
PAD, TABLE = np.array([100.5, -91, 3940.5]), (103, -91, 3938)  # (on the middle line of the fox and the whole stage)


def middle(b):
    return b[0] + 0.5, b[1] + 0.5, b[2] + 0.5


def play():
    """The demo, as somebody would play it. Returns the player, when the rocket goes down, and the stretches to speed up."""
    low, top = middle(LOW), middle(TOP)
    here, past = (18.3, 3997.3), (18.8, 3998.1)
    way = np.array([here[0] - 6.3, here[1] - 3993.0])
    way = way / np.hypot(*way) * 0.6
    me = Player((6.3, -88.6, 3993.0), -math.degrees(math.atan2(way[0], way[1])) + 4, 5, FLOOR, seed=SEED, speed=(way[0], 0, way[1]))
    me.keys = {"w"}
    # in over the plaza, empty-handed, to the fox's lower corner; the wand comes out on the way in
    me.pace = 1.4
    at = (LOW[0] + 0.2, LOW[1] + 0.8, LOW[2] + 0.2)
    me.go(*here, -89.7, near=1.5, early=8.5, look=lambda: (21.6, -89.4, 4000.5), loose=2.5)
    me.event("hotbar", n=1)
    me.reach(at, *past, far=4.7, loose=3)  # (still flying in as it clicks)
    me.click(at, "attack", within=6, pause=0.03, still=4)
    me.wait(0.3, 4)
    me.event("hotbar", n=2)
    me.wait(0.15, 4)
    me.event("attack")
    a = me.t
    me.wait(0.15, 4)
    # past its front, and over it to the other corner, all a hundred blocks up (sped up in the cut)
    me.pace, me.high = 1.4, 8.2

    def rise(p):
        far = max(8.0, float(np.hypot(TOP[0] - me.p[0], TOP[2] - me.p[2])))
        slope = float(np.clip((TOP[1] - me.p[1] - EYE) / far, -0.1, 0.27))
        return p[0], me.eye[1] + slope * float(np.hypot(p[0] - me.p[0], p[1] - me.p[2])), p[1]
    there = (177.8, 4046.6)
    me.follow([(18, 3998), (60, 3997), (100, 3994), (130, 4003), (155, 4021), there], 24, rise, early=16, walk=WALK)
    me.go(*there, 8.2, near=0.8, early=7, look=lambda: top, loose=1.5)
    me.pace = 1.0
    me.event("hotbar", n=1)
    me.go(*there, 8.2, near=0.8, early=2.5, look=lambda: top, loose=1.5)
    b = me.t
    at_top = (TOP[0] + 0.2, TOP[1] + 0.5, TOP[2] + 0.2)
    me.reach(at_top, *there, far=4.75, loose=3)
    me.click(at_top, "use", within=4, pause=0.1, still=4)
    me.wait(0.3, 4)
    me.event("hotbar", n=2)
    me.wait(0.15, 4)
    me.event("attack")
    c = me.t
    me.wait(0.15, 4)
    # back over it toward the launch pad, and round to see it all in its box
    face = (100, -42, 4022)
    stand = (100.8, 3935.1)
    me.event("hotbar", n=1)
    me.pace = 1.2

    def pad():  # (eyes on where it is going, though never far down)
        far = float(np.hypot(PAD[0] - me.p[0], PAD[2] - me.p[2]))
        return PAD[0], me.eye[1] - min(far * 0.6, me.eye[1] - PAD[1]), PAD[2]
    me.go(*stand, 8.2, near=0.8, early=75, look=pad, loose=2)
    me.go(*stand, -13, near=1.2, early=27, look=pad, loose=2)
    me.go(*stand, -13, near=1.2, early=4, look=lambda: face, loose=2)  # (turning while it still glides, then backing off a little)
    d = me.t
    me.click(face, "command", within=5, pause=0.05, text="fireworkstar 1", until=0.8, enter=1.0)
    me.steady(1.35)
    # down it drops, still looking at the fox; the crafting table is somewhere to the right of the pad: a look round, and there it is
    me.fall()
    me.want, me.near = stand, 0.6
    me.pace = 1.6

    def ahead():
        far = 74.0
        return 98, max(FLOOR + 6, me.eye[1] - far * math.tan(math.radians(17))), me.p[2] + far
    me.aim = ahead
    me.until(lambda: me.ground, 3, most=5)
    me.want = None
    me.wait(0.2, 6)
    table = (TABLE[0] + 0.35, TABLE[1] + 0.75, TABLE[2] + 0.3)
    me.pace = 1.15
    me.aim = lambda: (PAD[0] + 1.6, FLOOR + 0.4, PAD[2] + 0.6)
    me.until(lambda: me.off(me.aim()) < 9, 3)
    me.pace = 1.0
    me.click(table, "use", within=4, pause=0.12, still=3)
    e = me.t
    # (one of each, shift-clicked in, and the rockets out)
    craft = [(0.55, {"item": "paper", "quick": True}), (0.45, {"item": "gunpowder", "quick": True}), (0.45, {"item": "firework_star", "quick": True}),
             (0.65, {"slot": 0, "quick": True})]
    for after, o in craft:
        me.steady(after)
        me.event("click", **o)
    f = me.t
    me.steady(0.3)
    me.event("close")
    # and up it goes
    me.want = None
    me.steady(0.25)
    me.event("hotbar", n=9)
    me.pace = 0.75
    me.click(PAD - (0, 0, 0.6), "use", within=5, pause=0.2)
    hit = me.t
    up = lambda: (PAD[0], PAD[1] + 0.3 + 0.05 * 20 * (me.t - hit) + 0.02 * (20 * (me.t - hit) + 3) ** 2, PAD[2])
    me.wait(0.05)
    me.pace = 0.8
    me.aim = up
    me.wait(CUT - HIT + 0.2, 2)
    # how fast it all goes: as it is until the first corner is done, then sped up, most in the long flights, and slower again
    # once the rockets are made: as it is again when the crafting table closes, before the rocket is in the hand
    speed = [(0, 1), (a, 1), (a + 0.5, 1), (a + 3.1, CLIMB), (b - 1.6, CLIMB), (b, 1.6), (c, 1.6), (c + 1.2, BACK), (d - 1.8, BACK), (d - 0.3, 1.8), (e, 1.8), (f, 1.6), (f + 0.3, 1), (hit, 1), (hit + 9, 1)]
    return me, hit, speed


# straight in front of the stage, on its middle line: rising and drawing back a little
MID = float(PAD[0])
AIR = [(0, (MID, 10, 3660), (MID, 58, 3990)), (4.5, (MID, 26, 3630), (MID, 70, 3990)), (FOX, (MID, 46, 3596), (MID, 78, 3990))]


def keys(path, fov):
    return [{"t": round(t, 3), "p": [round(float(x), 3) for x in p], "look": [round(float(x), 3) for x in q], "fov": fov} for t, p, q in path]


def clear(at, r, climb, boxes, spare=10):
    """Whether a firework of radius r and its way up keep clear of every build and terrace."""
    lo, hi = boxes[:, :3] - spare, boxes[:, 3:] + spare
    p = np.array(at)
    if (np.linalg.norm(np.maximum(0, np.maximum(lo - p, p - hi)), axis=1) < r).any(): return False
    beside = (lo[:, 0] < p[0]) & (p[0] < hi[:, 0]) & (lo[:, 2] < p[2]) & (p[2] < hi[:, 2])
    return not (beside & (hi[:, 1] > p[1] - climb)).any()


def main():
    with open(os.path.join(HERE, "song_wide.json")) as fh:
        root = json.load(fh)
    with open(os.path.join(HERE, "showcase.json")) as fh:
        stands = json.load(fh)
    boxes = [[*b["a"], *b["b"]] for b in stands["builds"].values()]
    x0, _, x1, _ = stands["platform"]
    boxes += [[x0, FLOOR - 9, 4090 + 92 * i, x1, FLOOR - 1 + 20 * (i + 1), 4090 + 92 * (i + 1)] for i in range(stands["rows"])]
    boxes = np.array(boxes, float)

    me, hit, speed = play()
    long = math.ceil((hit + CUT - HIT) * 20) / 20

    def cut(k):
        """With the speeding up k times as strong: the speeds, the clock, and how long the cut is, from its start to the cut to the air."""
        fast = [[round(t, 3), round(float(r ** k), 4)] for t, r in speed]
        c, o = clock(long, fast)
        return fast, c, o, float(np.interp(hit, o, c)) + CUT - HIT
    # it begins on a bar line of the song: the one nearest to how fast it was meant
    bar = 4 * BEAT
    begin = FIRST - round((FIRST - (CUT - cut(1)[3])) / bar) * bar
    lo, hi = 0.5, 1.6
    for _ in range(40):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if cut(k)[3] > CUT - begin else (lo, k)
    fast, cut_t, own_t, short = cut(k)
    short = round(short * 24) / 24
    print(f"speeds to the power {k:.3f}")
    then = lambda t: round(float(np.interp(t, own_t, cut_t)), 3)
    start = CUT - short
    path = [(i / 20, np.add(me.ticks[i]["p"], (0, EYE, 0))) for i in range(0, len(me.ticks), 6) if i / 20 < long]
    turn = np.array(me.view)

    def ahead(t, p):
        i = np.searchsorted(turn[:, 0], t)
        y, x = np.radians(turn[min(i, len(turn) - 1), 1:])
        return p + 20 * np.array([-math.sin(y) * math.cos(x), -math.sin(x), math.cos(y) * math.cos(x)])

    breaks = [e for i, e in enumerate(me.events) if e["do"] == "attack" and me.events[i - 1]["do"] == "hotbar" and me.events[i - 1]["n"] > 1]
    # no lamps of their own round the corners, only the floor's
    gold = [[c[0] + x, c[1] + y, c[2] + z, *(["minecraft:light", 6] if c[1] + y == FLOOR else ["minecraft:air"])]
            for c in (*OLD, TOP, LOW) for x, y, z in ((0, 0, 0), (-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1))]
    gold += [[*c, "minecraft:ochre_froglight"] for c in (TOP, LOW)]
    demo = {"name": "00_demo", "duration": long, "speed": fast, "time": 110300, "rd_max": 80, "keys": keys([(t, p, ahead(t, p)) for t, p in path], 70), "fireworks": [], "launches": [round(hit, 3)],
            "sounds": [[e["t"], f"block/froglight/break{1 + i}", 1.2, -9] for i, e in enumerate(breaks)],
            "demo": {"give": GIVE, "blocks": gold, "events": me.events, "ticks": me.ticks, "view": [[t, round(a, 3), round(b, 3)] for t, a, b in me.view]}}
    air = keys(AIR, 50)
    fire = []

    def place(t, u, v, size, climb, name):
        """The farthest place at that spot of the picture where a firework `size(its distance)` in radius touches nothing."""
        p, side, up, ahead, th = look(air, t + 0.8)
        for far in range(700, 140, -10):
            at = p + far * (ahead + (2 * u - 1) * th * WIDE * side + (1 - 2 * v) * th * up)
            if clear(at, size(far, th), climb, boxes):
                print(f"{t:5.2f} s {name:10} {far} blocks off, radius {size(far, th):.0f}, at {[round(float(x)) for x in at]}")
                return [round(float(x), 1) for x in at], far, th
        raise SystemExit(f"no room for {name} at {u}, {v}")

    def shape(name, beats, u, v, high, life, climb=140, **more):
        """`beats` after the cut; `high`: of the picture's height."""
        t = beats * BEAT
        with open(os.path.join(HERE, "shapes", name + ".json")) as fh:
            d = json.load(fh)
        half = math.sqrt(d["w"] ** 2 + d["h"] ** 2 + d["d"] ** 2) / 2 / d["h"]
        where, far, th = place(t, u, v, lambda far, th: high * far * th * 2 * half, climb, name)
        scale = high * far * th * 2 / d["h"]
        fire.append({"use": "figure", "t": round(t, 3), "shape": "image", "file": f"shapes/{name}.json", "at": where, "scale": round(scale, 4),
                     "star": round(0.6 * scale, 4), "life": life, "climb": climb, **more})

    def ball(beats, u, v, radius, colours):
        t = beats * BEAT
        _, far, _ = place(t, u, v, lambda far, th: radius * 2 * far * th * WIDE * 1.1, 140, "round")
        fire.append(song_cut.ball(air, t, u, v, radius, colours, far, min(3.8, max(1.6, (FOX - t) / 1.05))))

    # the rocket that was put down, nine blocks up at the cut, bursts on the bar line
    p, side, up, ahead_, th = look(air, 3 * BEAT + 0.8)
    f = PAD - p
    f = f + (up * ((0.64 * th * np.linalg.norm(f)) - f @ up))
    at = [PAD[0], round(float(p[1] + f[1] + 2), 1), PAD[2]]
    print("the fox bursts at", at, "seen at", seen(air, 3 * BEAT + 0.8, at, WIDE))
    with open(os.path.join(HERE, "shapes", "kitsune.json")) as fh:
        tall = json.load(fh)["h"]
    scale = 0.40 * np.linalg.norm(np.subtract(at, p)) * th * 2 / tall
    assert clear(at, 0.55 * 160 * scale, 0, boxes), "the fox touches a build"
    fire.append({"use": "figure", "t": round(3 * BEAT, 3), "shape": "image", "file": "shapes/kitsune.json", "at": at, "scale": round(float(scale), 4),
                 "star": round(float(0.6 * scale), 4), "life": 10.5, "from": [PAD[0], PAD[1] + 11, PAD[2]], "rise": round(3 * BEAT + 0.2, 3)})  # (put down in the shot before: heard there)
    ball(5, 0.31, 0.10, 0.10, [PINK, WHITE])
    ball(5, 0.69, 0.10, 0.10, [PINK, WHITE])
    shape("foxfire", 7, 0.20, 0.36, 0.17, 5.0)
    shape("foxfire", 7.5, 0.80, 0.36, 0.17, 4.8)
    shape("blossom", 8, 0.11, 0.17, 0.24, 6.0, yaw=20, roll=-12)
    shape("blossom", 9, 0.89, 0.17, 0.24, 5.6, yaw=-20, roll=14)
    for u, c in ((0.03, [CYAN, WHITE]), (0.97, [CYAN, WHITE])): ball(11, u, 0.27, 0.11, c)
    for u in (0.30, 0.70): ball(13, u, 0.10, 0.15, [GOLD, WHITE])
    for u in (0.03, 0.97): ball(15, u, 0.08, 0.15, [VIOLET, PINK])
    for u in (0.26, 0.74): ball(17, u, 0.19, 0.09, [CYAN, WHITE])
    for u in (0.36, 0.64): ball(19, u, 0.07, 0.17, [GOLD, WHITE])
    fox = {"name": "00_fox", "duration": FOX, "time": 110300, "rd_max": 96, "max_px": 7, "keys": air, "fireworks": sorted(fire, key=lambda f: f["t"])}
    root.update(world="tokyo23-demo", fps=24, shots=[demo, fox], clear_trees=[],
                dress=[{"op": "blocks", "file": sys.argv[1]}] + [{**d, "shots": ["00_demo", "00_fox"]} for d in root["dress"] if "10_odaiba" in d.get("shots", [])])
    with open(os.path.join(HERE, "song_demo.json"), "w") as fh:
        json.dump({**root, "fps": FILMED, "shots": [demo]}, fh)
    # the same as it is after retime.py: for the sound and the song
    played = {**demo, "duration": short, "launches": [then(t) for t in demo["launches"]], "sounds": [[then(t), *r] for t, *r in demo["sounds"]]}
    for k in ("demo", "speed"): del played[k]
    with open(os.path.join(HERE, "song_demo_cut.json"), "w") as fh:
        json.dump({**root, "shots": [played, fox]}, fh)
    for e in me.events: print(f"  {then(e['t']):6.2f} s in the cut ({e['t']:6.2f} played)", {k: v for k, v in e.items() if k != "t"})
    print(f"{long:.3f} s played, {short:.3f} + {FOX:.3f} s cut; from {start:.3f} s of the song, the rocket down at {start + then(hit):.3f}, the cut at {CUT:.3f}")


if __name__ == "__main__":
    main()
