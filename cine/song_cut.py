"""A 90-second cut of the film to a song ("Fireworks Festival" from 1:04): scenes 04 to 14 and an ending at Tokyo Tower, every cut on a beat and
every burst on a beat or half beat. Writes a shot list of its own; wwy.json is only read.

Run: python cine/song_cut.py <shots out.json>
then: python cine/preview.py <out.mp4> --shots <shots out.json> --music <song> --music-from 64
Needs numpy, and ffmpeg on PATH.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from preview import camera  # noqa: E402

SONG = os.environ.get("SONG", "D:/tokyo-mc-data/cinegame/music/fireworks_festival.mp3")
FROM, LENGTH, FPS = 64.0, 90.0, 24
# measured in the song: 142 beats a minute; the drop, on the first beat of a bar, 6.522 s into the cut
BEAT, DROP = 60 / 142, 6.522
# where each scene starts, in bars of four beats from the drop (its camera move is stretched or squeezed to fit)
SCENES = [("04_station", None),                      # the quiet build
          ("05_sunset", 0),                          # the drop
          ("06_towers", 4), ("07_stadium", 8), ("08_aerial", 12), ("09_crowd", 26), ("10_odaiba", 29.5), ("11_reach", 31.5),
          ("12_sumida", 33.5),                       # the band stops; a quiet piano to the end
          ("13_nijubashi", 36.5), ("14_bay", 39.5), ("16_tower", 44)]
# The last scene, Tokyo Tower from the north with a view of its own, spells 2027 round the tower, a numeral at a time, two beats apart; once it stands, coloured shells go off behind it, and
# from FADE (s) it all burns out, dark as the song ends. What the
# film fires in 15_diet opens the video instead: (its number in 15_diet, half beats before the drop, where on screen it goes, size against there)
YEAR, YEAR_AT, YEAR_STEP = "2027", (44, 0.275), 2  # first burst in bars from the drop, screen height; beats between
YEAR_ACROSS, YEAR_HIGH = (0.135, 0.325, 0.675, 0.865), 0.36  # where across the screen; how high, in frame heights
YEAR_VIEW = {"supersample": 2, "rd_max": 40, "proxy_beyond": 1100,  # (the tower's lattice shimmers at 1080p, as in the finale)
             "keys": [{"t": 0, "p": [-1969, 62, 1955], "look": [-1969, 108, 2510], "fov": 47},
                      {"t": 1, "p": [-1969, 74, 2005], "look": [-1969, 112, 2510], "fov": 47}]}
OPENING = [(2, 25, 0.41, 0.26, 1.2),                    # the rose
           (3, 22, 0.90, 0.10, 1), (5, 18, 0.115, 0.345, 0.72),  # a blue shell; the lotus
           (4, 16, 0.775, 0.10, 1), (6, 14, 0.50, 0.09, 1),
           (7, 12, 0.29, 0.40, 0.8),                    # the fan
           (9, 10, 0.535, 0.40, 1), (1, 8, 0.24, 0.17, 1), (8, 4, 0.80, 0.11, 1)]
OPENED = [(1, 30), (2, 28), (3, 20)]                # 04's own three (chrysanthemum, bullet train, green shell)
FADE = 87.6
RED, CYAN, MINT, MAGENTA, VIOLET, BLUE, PINK, LIME, GOLD, WHITE = (
    "#F2505A", "#6AD6F2", "#5FE3A1", "#E060D0", "#9A7BFF", "#4F8CFF", "#F07FB8", "#A8E85A", "#F6C86E", "#F4F2FF")
# shells: (half beats after the 2027 stands / after the drop, where on screen, radius in frame widths, colours)
WAIT = 6  # half beats more before any of them: the last numeral has to have grown (2 s for 85% of its size)
BEHIND = [(4, 0.50, 0.22, 0.15, [BLUE, CYAN]), (4, 0.16, 0.18, 0.12, [RED, PINK]), (4, 0.84, 0.18, 0.12, [MAGENTA, PINK]),
          (6, 0.32, 0.12, 0.10, [MINT]), (6, 0.68, 0.12, 0.10, [VIOLET]),
          (8, 0.06, 0.38, 0.09, [PINK]), (8, 0.94, 0.38, 0.09, [CYAN]),
          (10, 0.41, 0.36, 0.11, [VIOLET, WHITE]), (10, 0.77, 0.32, 0.11, [LIME]), (10, 0.24, 0.33, 0.11, [MAGENTA]),
          (12, 0.59, 0.30, 0.11, [CYAN, PINK]), (12, 0.09, 0.14, 0.10, [BLUE]), (12, 0.91, 0.13, 0.10, [RED, WHITE]),
          (13, 0.36, 0.22, 0.11, [LIME, MINT]), (13, 0.66, 0.24, 0.11, [RED, PINK])]
VOLLEY = [(0, 0.50, 0.13, 0.15, [CYAN, WHITE]), (0, 0.12, 0.16, 0.12, [RED, GOLD]), (0, 0.88, 0.15, 0.12, [MAGENTA, WHITE]),
          (0, 0.70, 0.27, 0.09, [MINT]), (0, 0.19, 0.345, 0.07, [VIOLET])]
SHAPE = 16 / 9  # of the frame (cine/vertical.py sets its own)
LEAD = 0.05  # a shell bursts this much before its beat: it takes a moment to open


def onsets():
    """How strongly something starts in the song at a time (s) in the cut."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(FROM), "-t", str(LENGTH + 1), "-i", SONG, "-ac", "1", "-ar", "22050",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    n, hop = 1024, 128
    s = np.log1p(20 * np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n), axis=1)))
    rise = np.r_[np.zeros(3), np.maximum(0, s[3:] - s[:-3]).mean(1)]
    rise /= np.convolve(rise, np.ones(700) / 700, "same") + 0.02  # against the 4 s around it
    t = (np.arange(len(rise)) * hop + n / 2) / 22050
    return lambda at: float(rise[(t > at - 0.05) & (t < at + 0.05)].max(initial=0))


def fit(times, start, end, on):
    """A beat or half beat for each burst (times in order), near where it was, on the strong ones where there is a choice."""
    first = int(np.ceil((start - DROP) / BEAT * 2 - 0.05))
    grid = []
    for k in range(first, first + 400):
        at = DROP + k * BEAT / 2
        if at > end - 0.35:
            break
        grid.append((at, min(3.0, on(at)) * 0.5 + (0.5 if k % 8 == 0 else 0.25 if k % 4 == 0 else 0) - (0.45 if k % 2 else 0)
                     + (5 if k % 64 == 0 and k >= 0 else 0)))  # a new section of the song, every eight bars
    best = [{} for _ in times]  # burst -> beat -> (cost, beat before)
    for i, t in enumerate(times):
        for j, (at, good) in enumerate(grid):
            if i == 0 and t - start < 0.35 and j:  # a scene that opens with a burst opens on the cut's own beat
                break
            cost = ((at - t) / 0.22) ** 2 - good
            if i:
                together = times[i] - times[i - 1] < 0.06
                before = [(c + (0 if together else 1.2) * (p == j), p) for p, (c, _) in best[i - 1].items() if p <= j]
                if not before:
                    continue
                c, p = min(before)
                best[i][j] = (c + cost, p)
            else:
                best[i][j] = (cost, None)
    out, j = [], min(best[-1], key=lambda j: best[-1][j][0])
    for i in range(len(times) - 1, -1, -1):
        out.append(grid[j][0])
        j = best[i][j][1]
    return out[::-1]


def towards(keys, t, u, v):
    """The camera's place, the unit way through screen point (u, v) at t, how far along the view that way goes, and
    the frame's half width a block away."""
    p, look, fov = camera(keys, t)
    p, f = np.array(p, float), np.subtract(look, p).astype(float)
    f /= np.linalg.norm(f)
    right = np.array([-f[2], 0, f[0]]) / math.hypot(f[0], f[2])
    ty = math.tan(math.radians(fov) / 2)
    d = f + right * (2 * u - 1) * ty * SHAPE + np.cross(right, f) * (1 - 2 * v) * ty
    n = np.linalg.norm(d)
    return p, d / n, 1 / n, ty * SHAPE


def ball(keys, t, u, v, radius, colours, far, life=4.4):
    """A big chrysanthemum shell, `radius` of the frame's width a second after it bursts at screen point (u, v)."""
    p, d, along, tx = towards(keys, t + 1, u, v)
    size = radius * 2 * far * tx / 0.88  # (it has covered 88% of its way by then)
    r = max(4, min(120, round(size)))
    sink = 0.05 * size / 20
    return {"use": "chrys", "t": t, "at": [round(float(x), 1) for x in p + d * far / along], "r": r, "scale": round(size / r, 3),
            "colors": colours, "life": round(life, 2), "sink_max": round(sink, 4), "gravity": round(sink / 20 / 0.004, 3)}


def opening(first, last, dur):
    """The film's fireworks of 15_diet, set in the first one's sky as large as they looked, by OPENING."""
    moved = []
    for number, half, u, v, size in OPENING:
        f = dict(last["fireworks"][number - 1])
        p, look, fov = camera(last["keys"], f["t"])
        away = np.linalg.norm(np.subtract(f["at"], p)) * math.tan(math.radians(fov) / 2)
        f["t"] = DROP - half * BEAT / 2
        p, d, _, tx = towards(first["keys"], min(dur, f["t"]), u, v)
        far = 480 if "file" in f else 540
        k = far * tx * 9 / 16 / away * size
        f["at"] = [round(float(x), 1) for x in p + d * far]
        for key in ("scale", "star", "sink_max", "gravity"):
            if key in f:
                f[key] = round(f[key] * k, 4)
        moved.append(f)
    for number, half in OPENED:
        first["fireworks"][number - 1]["t"] = DROP - half * BEAT / 2
    first["fireworks"] += moved


def year(shot, start, dur):
    """The numerals of YEAR side by side, as they stand at the end of the shot: YEAR_HIGH of the frame high. They
    move as the film's shapes do, and as those keep growing, each is sized to match the others when they start to go
    out, all at once. The coloured shells burst behind them, and burn out by the end."""
    out = []
    share = lambda n: math.log((n - 0.5 + 1 / 3) / (1.5 + 1 / 3)) / math.log(1 + 3 * 30)  # of a star's way, n ticks on
    for i, c in enumerate(YEAR):
        file = f"shapes/digit_{c}.json"
        with open(os.path.join(HERE, file)) as fh:
            h = json.load(fh)["h"]
        p, d, along, tx = towards(shot["keys"], dur, YEAR_ACROSS[i], YEAR_AT[1])
        far = 800
        high = YEAR_HIGH * 2 * far * tx / SHAPE
        turn = -math.degrees(math.atan((2 * YEAR_ACROSS[i] - 1) * tx))  # a shell faces the camera from where it is: square to the frame
        t = DROP + (YEAR_AT[0] * 4 + i * YEAR_STEP) * BEAT - start
        burn = FADE - start - t
        out.append({"use": "figure", "t": t, "shape": "image", "file": file, "at": [round(float(x), 1) for x in p + d * far / along],
                    "scale": round(high / h / share(burn * 20), 4), "yaw": round(turn, 2), "cells": 62, "star": round(0.36 * high / 62, 3),
                    "life": round(burn / 0.7, 3), "dissolve_at": 0.7})
    up = out[-1]["t"]
    for half, u, v, radius, colours in BEHIND:
        t = up + (half + WAIT) * BEAT / 2
        out.append(ball(shot["keys"], t, u, v, radius, colours, 1250, min(3.6, (dur - t) / 1.28)))
    shot["fireworks"] = out


def main():
    with open(os.path.join(HERE, "wwy.json")) as fh:
        root = json.load(fh)
    film = {s["name"]: s for s in root["shots"]}
    on = onsets()
    cuts = [0.0 if b is None else DROP + b * 4 * BEAT for _, b in SCENES] + [LENGTH]
    shots = []
    for (name, _), a, b in zip(SCENES, cuts, cuts[1:]):
        s = json.loads(json.dumps(film[name]))
        if name == "11_reach":  # its highest shell burst behind a cloud, black: all of it nearer and smaller, the same on screen
            eye, near = np.array(s["keys"][0]["p"], float), 0.5
            for f in s["fireworks"]:
                f["at"] = [round(float(x), 1) for x in eye + near * (np.array(f["at"], float) - eye)]
                for key in ("scale", "star", "sink_max", "gravity"):
                    if key in f:
                        f[key] = round(f[key] * near, 4)
        if name == "08_aerial":  # the stadium's far stands are 580 blocks off: past 512 they would be distant scenery, which has
            s["rd_max"] = 48     # nothing under its roof, and pop up a block of seats at a time as the camera nears
        begin, frames = round(a * FPS), round(b * FPS) - round(a * FPS)  # whole frames, counted from the start: no drift
        start, dur = begin / FPS, frames / FPS
        if name == SCENES[-1][0]:
            s.update(json.loads(json.dumps(YEAR_VIEW)), duration=1)
        k = dur / s["duration"]
        for key in s["keys"]:
            key["t"] = round(key["t"] * k, 4)
        order = sorted(s["fireworks"], key=lambda f: f["t"])  # (the list keeps its order, and so its numbers in the test video)
        if name == SCENES[-1][0] or name == SCENES[0][0] and OPENING:  # placed on the beat by hand
            if name == SCENES[0][0]:
                opening(s, film["15_diet"], dur)
            else:
                year(s, start, dur)
            order, k = sorted(s["fireworks"], key=lambda f: f["t"]), 1
            beats = [start + f["t"] for f in order]
        else:
            beats = fit([start + f["t"] * k for f in order], a, b, on)
        moved = [abs(x - start - f["t"] * k) for x, f in zip(beats, order)]
        for f, x in zip(order, beats):
            f["t"] = round(x - LEAD - start, 3)
        if name == "05_sunset":
            for half, u, v, radius, colours in VOLLEY:
                s["fireworks"].append(ball(s["keys"], round(DROP + half * BEAT / 2 - LEAD - start, 3), u, v, radius, colours, 1100))
        s["stills"] = []
        print(f"{name}: {start:6.2f} to {start + dur:6.2f} s, {dur:5.2f} s (film {s['duration']:.2f}), {len(beats)} bursts moved "
              f"{np.mean(moved):.2f} s on average, {max(moved):.2f} at most; at " + " ".join(f"{x:.2f}" for x in beats))
        s["duration"] = dur
        shots.append(s)
    root["shots"] = shots
    root["particle_cap"] = 700_000  # (the year alone, coming apart, passes the usual 250,000, and what is over is not drawn)
    with open(sys.argv[1], "w") as fh:
        json.dump(root, fh, indent=1)


if __name__ == "__main__":
    main()
