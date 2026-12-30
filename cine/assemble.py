"""Joins rendered shot frames into a video, plus an optional side-by-side with the film for checking camera work.

Usage: python cine/assemble.py <frames dir (…/screenshots)> <out dir> [film.mkv]
   or: … <frames dir> <out dir> --shots <shot list> --music <song> --music-from <s>   (another shot list, to a song)
Needs ffmpeg on PATH. Shots are joined in name order (01_…, 02_…, …) at 24 fps, with the soundtrack sound.py makes. The side-by-side covers only the
shots that follow the film (FILM below: every shot up to 41:16.7, our own scenes standing in for the
character shots); the finale after it is ours alone.
"""
import json
import os
import subprocess
import sys

frames, out = sys.argv[1], sys.argv[2]
rest = sys.argv[3:]
opts = dict(zip(rest[::2], rest[1::2])) if rest and rest[0].startswith("--") else {}
film = rest[0] if rest and not opts else None
os.makedirs(out, exist_ok=True)
FPS = 24
# where each shot starts in the film (seconds) and how long it runs
FILM = {"01_asakusa": (2363.50, 3.37), "02_shibuya": (2366.87, 5.51), "03_shinjuku": (2372.38, 3.50),
        "04_station": (2375.88, 2.50), "05_sunset": (2378.38, 6.01), "06_towers": (2384.39, 6.50),
        "07_stadium": (2390.89, 6.51), "08_aerial": (2397.40, 24.0), "09_crowd": (2421.42, 4.8),
        "10_odaiba": (2426.22, 3.46), "11_reach": (2429.68, 3.0), "12_sumida": (2432.68, 4.01),
        "13_nijubashi": (2436.69, 4.00), "14_bay": (2440.69, 6.51), "15_diet": (2447.20, 8.01),
        "16_tower": (2455.21, 7.51), "17_helipad": (2462.72, 7.7), "18_skyline": (2470.40, 6.3)}



def encode(clip, source, *args):
    """Encodes a clip, unless there is one already made after its source (refilming one shot then only redoes that one)."""
    if os.path.isfile(clip) and os.path.getmtime(clip) > os.path.getmtime(source):
        return
    part = clip[:-4] + ".part.mp4"  # (renamed when whole: a cut that is stopped leaves no broken clip behind)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, part], check=True)
    os.replace(part, clip)


shots = sorted(d for d in os.listdir(frames) if os.path.isfile(os.path.join(frames, d, "f_00001.png")))
clips = []
for s in shots:
    clip = os.path.join(out, f"{s}.mp4")
    newest = max((e.path for e in os.scandir(os.path.join(frames, s)) if e.name.endswith(".png")), key=os.path.getmtime)
    encode(clip, newest, "-framerate", str(FPS), "-i", os.path.join(frames, s, "f_%05d.png"),
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p")
    clips.append(clip)
    print("clip", clip)

listing = os.path.join(out, "clips.txt")
with open(listing, "w") as fh:
    for c in clips:
        fh.write(f"file '{os.path.abspath(c)}'\n")
final = os.path.join(out, "tokyo_fireworks.mp4")
wav = os.path.join(out, "sound.wav")
if opts:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sound  # noqa: E402
    with open(opts["--shots"], encoding="utf-8") as fh:
        plan = json.load(fh)
    plan, fade = plan["shots"], plan.get("music_fade")
    count = {s: sum(e.name.startswith("f_") for e in os.scandir(os.path.join(frames, s))) for s in shots}
    want = {s["name"]: round(s["duration"] * FPS) for s in plan}
    if list(want.items()) != list(count.items()):  # (one frame out and every cut after it would be off the beat)
        sys.exit(f"not the frames of this shot list: {count} instead of {want}")
    silent = os.path.join(out, "silent.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", silent], check=True)
    sound.main(None, wav, only=plan)
    sound.join(silent, wav, final, opts["--music"], opts["--music-from"], sum(count.values()) / FPS, "256k", fade)
    os.remove(silent)
    print("video", final)
    sys.exit()
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sound.py"), frames, wav], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-i", wav, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", final], check=True)
print("video", final)

if film:
    sides = []
    for s, c in zip(shots, clips):
        if s not in FILM:
            continue
        st, dur = FILM[s]
        side = os.path.join(out, f"{s}_side.mp4")
        encode(side, c, "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", film, "-i", c, "-filter_complex",
               f"[0:v]fps={FPS},scale=960:540,setsar=1[a];[1:v]scale=960:540,setsar=1[b];[a][b]hstack=inputs=2[v]",
               "-map", "[v]", "-an", "-sn", "-dn", "-map_chapters", "-1", "-map_metadata", "-1",
               "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p")
        sides.append(side)
    with open(listing, "w") as fh:
        for c in sides:
            fh.write(f"file '{os.path.abspath(c)}'\n")
    final2 = os.path.join(out, "side_by_side.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", final2], check=True)
    print("side by side", final2)
