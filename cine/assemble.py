"""Joins rendered shot frames into a video, plus an optional side-by-side with the film for checking camera work.

Usage: python cine/assemble.py <frames dir (…/screenshots)> <out dir> [film.mkv]
Needs ffmpeg on PATH. Shots are joined in name order (01_…, 02_…, …) at 24 fps. The side-by-side covers only the
shots that follow the film (FILM below: every shot up to 41:16.7, our own scenes standing in for the
character shots); the finale after it is ours alone.
"""
import os
import subprocess
import sys

frames, out = sys.argv[1], sys.argv[2]
film = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
FPS = 24
# where each shot starts in the film (seconds) and how long it runs
FILM = {"01_asakusa": (2363.50, 3.37), "02_shibuya": (2366.87, 5.51), "03_shinjuku": (2372.38, 3.50),
        "04_station": (2375.88, 2.50), "05_sunset": (2378.38, 6.01), "06_towers": (2384.39, 6.50),
        "07_stadium": (2390.89, 6.51), "08_aerial": (2397.40, 24.0), "09_crowd": (2421.42, 4.8),
        "10_odaiba": (2426.22, 3.46), "11_reach": (2429.68, 3.0), "12_sumida": (2432.68, 4.01),
        "13_nijubashi": (2436.69, 4.00), "14_bay": (2440.69, 6.51), "15_diet": (2447.20, 8.01),
        "16_tower": (2455.21, 7.51), "17_helipad": (2462.72, 7.7), "18_skyline": (2470.40, 6.3)}

shots = sorted(d for d in os.listdir(frames) if os.path.isfile(os.path.join(frames, d, "f_00001.png")))
clips = []
for s in shots:
    clip = os.path.join(out, f"{s}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(frames, s, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", clip], check=True)
    clips.append(clip)
    print("clip", clip)

listing = os.path.join(out, "clips.txt")
with open(listing, "w") as fh:
    for c in clips:
        fh.write(f"file '{os.path.abspath(c)}'\n")
final = os.path.join(out, "tokyo_fireworks.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", final], check=True)
print("video", final)

if film:
    sides = []
    for s, c in zip(shots, clips):
        if s not in FILM:
            continue
        st, dur = FILM[s]
        side = os.path.join(out, f"{s}_side.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", film, "-i", c,
                        "-filter_complex",
                        f"[0:v]fps={FPS},scale=960:540,setsar=1[a];[1:v]scale=960:540,setsar=1[b];[a][b]hstack=inputs=2[v]",
                        "-map", "[v]", "-an", "-sn", "-dn", "-map_chapters", "-1", "-map_metadata", "-1",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", side], check=True)
        sides.append(side)
    with open(listing, "w") as fh:
        for c in sides:
            fh.write(f"file '{os.path.abspath(c)}'\n")
    final2 = os.path.join(out, "side_by_side.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", final2], check=True)
    print("side by side", final2)
