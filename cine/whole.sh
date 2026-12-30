#!/bin/sh
# The whole wide video: the opening (song_demo.py) in front of the 19 wide scenes, with the song and all sounds.
# Usage: SONG=<file> sh cine/whole.sh <00_demo's folder> <00_fox's folder> <the filmed wide version> <out: its own scenes win>
# Frames and finished clips of the wide version are linked, not copied. Needs ffmpeg on PATH.
cd "$(dirname "$0")/.." || exit 1
DEMO=$1; FOX=$2; WIDE=$3; OUT=$4
mkdir -p "$OUT/screenshots" "$OUT/video"
for d in "$WIDE"/screenshots/*/; do
  s=$(basename "$d")
  [ -d "$OUT/screenshots/$s" ] && continue
  cp -rl "$WIDE/screenshots/$s" "$OUT/screenshots/$s"
  [ -f "$WIDE/video/$s.mp4" ] && cp -l "$WIDE/video/$s.mp4" "$OUT/video/$s.mp4"
done
python -B cine/retime.py cine/song_demo.json cine/song_demo_cut.json "$DEMO/screenshots" "$OUT/screenshots" || exit 1
[ -d "$OUT/screenshots/00_fox" ] || cp -rl "$FOX/screenshots/00_fox" "$OUT/screenshots/00_fox"
FROM=$(python -B - "$OUT/shots.json" <<'P' | tr -d '\r'
import json, sys
a, w = json.load(open("cine/song_demo_cut.json")), json.load(open("cine/song_wide.json"))
print(round(53.621 - sum(s["duration"] for s in a["shots"]), 3))
json.dump({**w, "shots": a["shots"] + w["shots"]}, open(sys.argv[1], "w"))
P
)
echo "from $FROM s of the song"
python -B cine/assemble.py "$OUT/screenshots" "$OUT/video" --shots "$OUT/shots.json" --music "$SONG" --music-from "$FROM" | tail -2 || exit 1
cd "$OUT/video" || exit 1
ffmpeg -v error -y -i tokyo_fireworks.mp4 -c:v libx264 -preset slow -crf 19 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -c:a copy -movflags +faststart tokyo_fireworks_share.mp4 &
ffmpeg -v error -y -i tokyo_fireworks.mp4 -vf scale=1280:720 -c:v libx264 -preset slow -b:v 1350k -maxrate 2400k -bufsize 4800k -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart tokyo_fireworks_phone.mp4 &
wait
ls -l tokyo_fireworks*.mp4 | awk '{print $5, $9}'
echo JOINED
