"""Speeds a filmed shot up: python cine/retime.py <shots.json> <cut.json> <screenshots dir> <out dir>

A shot with "speed" ([[time, how many times as fast], ...], in the shot's own time) was filmed at the real speed, at the shot list's "fps".
This writes the frames of the cut, 24 a second: a frame of a fast stretch is the mean of the frames it passes over, as in a camera whose
shutter is open for that long. Shots of the cut that are not in the first list are left out.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

FPS = 24


def clock(long, speed, n=20000):
    """For a shot of `long` seconds: times in the cut, and the shot's own times they show. Between two points the speed changes softly."""
    own = np.linspace(0, long, n)
    t, r = np.array(speed or [[0, 1]], float).T
    i = np.clip(np.searchsorted(t, own) - 1, 0, max(len(t) - 2, 0))
    j = np.minimum(i + 1, len(t) - 1)
    u = np.clip((own - t[i]) / np.maximum(t[j] - t[i], 1e-9), 0, 1)
    rate = np.exp(np.log(r[i]) + (np.log(r[j]) - np.log(r[i])) * u * u * (3 - 2 * u))
    return np.concatenate([[0], np.cumsum((1 / rate[1:] + 1 / rate[:-1]) / 2 * np.diff(own))]), own


def main():
    shots, cuts, frames, out = sys.argv[1:5]
    from PIL import Image
    with open(shots) as fh: root = json.load(fh)
    shots, per = {s["name"]: s for s in root["shots"]}, root.get("fps", FPS)
    with open(cuts) as fh: cuts = json.load(fh)["shots"]
    for c in cuts:
        if c["name"] not in shots: continue
        s, src, dst = shots[c["name"]], os.path.join(frames, c["name"]), os.path.join(out, c["name"])
        shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(dst)
        cut, own = clock(s["duration"], s.get("speed"))
        have, n = round(s["duration"] * per), round(c["duration"] * FPS)
        at = np.interp(np.arange(n + 1) / FPS, cut, own) * per

        def frame(i):
            a = min(int(round(at[i])), have - 1)
            step = at[i + 1] - at[i]
            open_ = round(step * 0.75 * min(1.0, max(0.0, step * FPS / per - 1)))  # (no blur at the real speed: the game has none)
            pick = range(a, min(a + open_, have))
            if len(pick) < 2:
                shutil.copyfile(os.path.join(src, f"f_{a:05d}.png"), os.path.join(dst, f"f_{i:05d}.png"))
                return
            m = np.mean([np.asarray(Image.open(os.path.join(src, f"f_{k:05d}.png")).convert("RGB"), np.float32) ** 2.2 for k in pick], axis=0)
            Image.fromarray((m ** (1 / 2.2) + 0.5).astype(np.uint8)).save(os.path.join(dst, f"f_{i:05d}.png"), compress_level=1)
        with ThreadPoolExecutor(8) as pool: list(pool.map(frame, range(n)))
        print(c["name"], have, "->", n, "frames")


if __name__ == "__main__":
    main()
