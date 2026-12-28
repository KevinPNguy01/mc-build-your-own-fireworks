"""The whole film, all 19 scenes in 2:07, to the last 2:07 of the song: it ends as the song does. Everything about how a
scene is put on the beat is song_cut.py's; here are the plan and the finale, which gathers the film's last fireworks
round Tokyo Tower and then spells 2027: a numeral on each of the song's last bars, all the colours on its last chord,
burning out as that rings away.

Run: python cine/song_full.py <shots out.json>
then: python cine/preview.py <out.mp4> --shots <shots out.json> --music <song> --music-from 53.621
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import song_cut as cut  # noqa: E402

BAR = 4 * cut.BEAT
BEFORE, AFTER = 10, 65               # bars from the song's drop (70.522 s in): where the film starts and ends
cut.FROM = 70.522 - BEFORE * BAR
cut.DROP, cut.LENGTH = BEFORE * BAR, (BEFORE + AFTER) * BAR
cut.SCENES = [("01_asakusa", None), ("02_shibuya", -8), ("03_shinjuku", -4.5), ("04_station", -2),
              ("05_sunset", 0),                                                       # the drop
              ("06_towers", 4), ("07_stadium", 8), ("08_aerial", 11), ("09_crowd", 24), ("10_odaiba", 27), ("11_reach", 29),
              ("12_sumida", 31), ("13_nijubashi", 33.5),                              # the band stops; piano to the end
              ("14_bay", 35.5), ("15_diet", 38.5), ("16_tower", 42.5), ("17_helipad", 46), ("18_skyline", 50),
              ("19_finale", 53)]
cut.OPENING = []                     # (15_diet keeps its own fireworks here)
cut.YEAR_AT, cut.YEAR_STEP = (58, cut.YEAR_AT[1]), 4
cut.YEAR_VIEW["rd_max"] = 48         # (the camera starts further from the tower)
cut.YEAR_VIEW["keys"][0].update(p=[-1969, 50, 1890], look=[-1969, 104, 2510])
CHORD = 8.28                         # the last chord, half beats after the last numeral (the player slows: 0.06 s late)
cut.WAIT = 0  # (here they wait for the last chord)
cut.BEHIND = [(CHORD + max(0, n - 6), *rest) for n, *rest in cut.BEHIND]  # five at once on it, the rest hard after
cut.FADE = 62 * BAR + cut.DROP + 2.0
YEAR = cut.year


def finale(shot, start, dur):
    """The film's own last fireworks as they stood round the tower, seen from the new side, then the year."""
    with open(os.path.join(HERE, "wwy.json")) as fh:
        old = next(s for s in json.load(fh)["shots"] if s["name"] == shot["name"])
    fires = sorted(old["fireworks"], key=lambda f: f["t"])
    squeeze = 0.8
    beats = cut.fit([start + f["t"] * squeeze for f in fires], start, start + 7.2, cut.onsets())
    big = beats[max(range(len(fires)), key=lambda i: fires[i].get("r", 0) * fires[i]["scale"])] - start
    own = []
    for f, at in zip(fires, beats):
        p, d, along, tx = cut.towards(old["keys"], f["t"] + 0.6, 0.5, 0.5)
        look = np.subtract(f["at"], p)
        q, right = look @ d, np.array([-d[2], 0, d[0]]) / math.hypot(d[0], d[2])
        u, v = 0.5 + look @ right / q / tx / 2, 0.5 - look @ np.cross(right, d) / q / tx * cut.SHAPE / 2
        f["t"] = at - start
        u, v = 0.5 + (u - 0.5) * 0.84, v + 0.02  # (the camera moves in, which would push the outer ones off the picture)
        if f["use"] == "dots" and at - start > big:  # the last two, low beside the tower: the shapes are still in their old places
            u, v = 0.37 if u < 0.5 else 0.63, 0.47
        p, d, along, new = cut.towards(shot["keys"], f["t"] + 0.6, float(u), float(v))
        f["at"] = [round(float(x), 1) for x in p + d * q / along]
        for key in ("scale", "star", "sink_max", "gravity"):
            if key in f:
                f[key] = round(f[key] * new / tx, 4)
        if "file" in f:  # the shapes all stay for the biggest shell, then go out together, as the year does later
            f.update(dissolve_at=0.7, life=round((big + 0.25 - f["t"]) / 0.7, 3))
        else:
            f["life"] = min(4.0, (58 * BAR + cut.DROP - start - f["t"]) / 1.05)  # the sky is clear for the year
        own.append(f)
    YEAR(shot, start, dur)
    shot["fireworks"] = own + shot["fireworks"]


cut.year = finale

if __name__ == "__main__":
    cut.main()
