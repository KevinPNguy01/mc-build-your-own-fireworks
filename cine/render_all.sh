#!/bin/sh
# Renders every shot in cine/wwy.json, one game run per shot (shots after the first in one run lose stars), then
# builds the videos. Usage: sh cine/render_all.sh <out dir> [gradle wrapper, default ./gradlew]
cd "$(dirname "$0")/.." || exit 1
OUT=${1:-D:/tokyo-mc-data/cinegame/cine-out/film7}
GW=${2:-./gradlew}
FF=/c/Users/kevin/Minecraft/1.18/ffmpeg-5.0.1-essentials_build/bin
mkdir -p "$OUT/logs"
for s in $(python -I -c "import json; print(' '.join(s['name'] for s in json.load(open('cine/wwy.json'))['shots']))"); do
  if [ -f "$OUT/logs/$s.done" ]; then echo "skip $s"; continue; fi
  "$GW" runCine "-Pfwcine.shots=$(pwd -W)/cine/wwy.json" "-Pfwcine.rundir=D:/tokyo-mc-data/cinegame" \
    "-Pfwcine.mode=video" "-Pfwcine.settle=40" "-Pfwcine.only=$s" "-Pfwcine.out=$OUT" > "$OUT/logs/$s.log" 2>&1
  if grep -aq "FW-CINE INFO shot $s done" "$OUT/logs/$s.log"; then
    grep -a "FW-CINE INFO shot $s done" "$OUT/logs/$s.log"; touch "$OUT/logs/$s.done"
  else
    echo "FAILED $s"
  fi
done
export PATH="$FF:$PATH"
python -I cine/assemble.py "$OUT/screenshots" "$OUT/video" "D:/JellyFin/Anime/Weathering.With.You.mkv" | tail -2
cd "$OUT/video" || exit 1
ffmpeg -v error -y -i tokyo_fireworks.mp4 -vf scale=1280:720 -c:v libx264 -preset medium -b:v 1550k -maxrate 1800k \
  -bufsize 3600k -pix_fmt yuv420p -movflags +faststart tokyo_fireworks_720p.mp4
ffmpeg -v error -y -i side_by_side.mp4 -vf scale=1280:-2 -c:v libx264 -preset medium -b:v 3500k -maxrate 4000k \
  -bufsize 8000k -pix_fmt yuv420p -movflags +faststart side_by_side_720p.mp4
ls -la *.mp4 | awk '{print $5, $9}'
echo ALL DONE
