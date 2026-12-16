#!/bin/sh
# Renders every shot in cine/wwy.json, then builds the videos.
# Usage: [RD=112] [HEAP=24G] [SETTLE=s] [DRAFT=1] sh cine/render_all.sh <out dir> [gradle wrapper, default ./gradlew]
# Shots that film at the same render distance (their "rd_max", capped by RD) share one game run, so the game starts and
# opens the world once per group instead of once per shot. A shot the group run did not finish (the GPU running out of
# memory past 32 chunks, a crash) is retried on its own, nearer (96, then 80 chunks).
# SETTLE is the longest wait for the world to load before each shot (it ends early once everything is in); by default
# 60 s at 32 chunks and 150 s further out. DRAFT=1 renders at half size (960x540) for a quick look (no supersampling).
# RD is the render distance in chunks: past 32 the cine mixins widen the server and client limits.
cd "$(dirname "$0")/.." || exit 1
OUT=${1:-D:/tokyo-mc-data/cinegame/cine-out/film7}
GW=${2:-./gradlew}
FF=/c/Users/kevin/Minecraft/1.18/ffmpeg-5.0.1-essentials_build/bin
mkdir -p "$OUT/logs"

# run <log> <rd> <supersample> <shot,shot,...>: one game run; marks every shot it finished as done. A shot with
# "supersample": n renders at n times 1920x1080 and its frames are scaled down to 1080p, which smooths detail finer
# than a pixel (Tokyo Tower's lattice shimmers at a distance otherwise)
run() {
  settle=${SETTLE:-$([ "$2" -le 32 ] && echo 60 || echo 150)}
  ss=$3; [ -n "$DRAFT" ] && ss=1
  if [ -n "$DRAFT" ]; then size="-Pfwcine.width=960 -Pfwcine.height=540"
  else size="-Pfwcine.width=$((1920 * ss)) -Pfwcine.height=$((1080 * ss))"; fi
  "$GW" runCine "-Pfwcine.shots=$(pwd -W)/cine/wwy.json" "-Pfwcine.rundir=D:/tokyo-mc-data/cinegame" \
    "-Pfwcine.mode=video" "-Pfwcine.settle=$settle" "-Pfwcine.rd=$2" "-Pfwcine.heap=${HEAP:-24G}" \
    $size "-Pfwcine.only=$4" "-Pfwcine.out=$OUT" > "$1" 2>&1
  for s in $(echo "$4" | tr , ' '); do
    if grep -aq "FW-CINE INFO shot $s done" "$1"; then
      if [ "$ss" -gt 1 ]; then
        python -I - "$OUT/screenshots/$s" <<'EOF'
import glob, os, sys
from PIL import Image
for f in glob.glob(os.path.join(sys.argv[1], "f_*.png")):
    im = Image.open(f)
    if im.size != (1920, 1080):
        im.convert("RGB").resize((1920, 1080), Image.LANCZOS).save(f)
EOF
      fi
      echo "$s at $2 chunks$([ "$ss" -gt 1 ] && echo ", ${ss}x supersampled"):$(grep -a "FW-CINE INFO shot $s done" "$1" | sed 's/.*done: //;s/ SQ.*//')"
      touch "$OUT/logs/$s.done"
    else
      rm -rf "$OUT/screenshots/$s"
    fi
  done
}

# "<rd> <supersample> <shot>": the distance each shot films at, and its supersampling
# (Python on Windows ends its lines with CR LF: strip the CR, or it sticks to the shot names)
python -I - "${RD:-112}" <<'EOF' | tr -d '\r' > "$OUT/logs/plan.txt"
import json, sys
for s in json.load(open("cine/wwy.json"))["shots"]:
    print(min(int(sys.argv[1]), s.get("rd_max", 999)), s.get("supersample", 1), s["name"])
EOF
for g in $(awk '{print $1 ":" $2}' "$OUT/logs/plan.txt" | sort -u -t: -k1,1n -k2,2n); do
  rd=${g%:*}; ss=${g#*:}
  todo=$(awk -v r="$rd" -v x="$ss" '$1 == r && $2 == x {print $3}' "$OUT/logs/plan.txt" | while read -r s; do [ -f "$OUT/logs/$s.done" ] || echo "$s"; done | paste -sd, -)
  [ -n "$todo" ] && run "$OUT/logs/group_rd${rd}_x$ss.log" "$rd" "$ss" "$todo"
done
# whatever a group left unfinished: alone, then nearer
while read -r top ss s; do
  [ -f "$OUT/logs/$s.done" ] && continue
  for rd in $(for r in $top 96 80; do [ "$r" -le "$top" ] && echo $r; done | awk '!seen[$0]++'); do
    # (stdin from /dev/null: the game would otherwise read the rest of plan.txt, ending this loop early)
    run "$OUT/logs/$s.rd$rd.log" "$rd" "$ss" "$s" < /dev/null
    [ -f "$OUT/logs/$s.done" ] && break
    [ "$top" -le 32 ] && break
  done
  [ -f "$OUT/logs/$s.done" ] || echo "FAILED $s"
done < "$OUT/logs/plan.txt"

# two frames in a row that are byte-identical mean the game stalled for a frame
python -I - "$OUT/screenshots" <<'EOF'
import glob, hashlib, os, sys
bad = {}
for d in sorted(os.listdir(sys.argv[1])):
    h = [hashlib.md5(open(f, "rb").read()).hexdigest() for f in sorted(glob.glob(os.path.join(sys.argv[1], d, "f_*.png")))]
    r = [i for i in range(1, len(h)) if h[i] == h[i - 1]]
    if r: bad[d] = r
print("repeated frames:", bad or "none")
EOF

export PATH="$FF:$PATH"
python -I cine/assemble.py "$OUT/screenshots" "$OUT/video" "D:/JellyFin/Anime/Weathering.With.You.mkv" | tail -2
cd "$OUT/video" || exit 1
if [ -n "$DRAFT" ]; then
  ffmpeg -v error -y -i tokyo_fireworks.mp4 -c:v libx264 -preset medium -crf 23 -pix_fmt yuv420p -movflags +faststart tokyo_fireworks_draft.mp4
else
  # 1080p to watch and share (the full-quality master is tokyo_fireworks.mp4)
  ffmpeg -v error -y -i tokyo_fireworks.mp4 -c:v libx264 -preset slow -crf 19 -maxrate 9M -bufsize 18M \
    -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart tokyo_fireworks_1080p.mp4
  # 720p and a small side by side, under 30 MB to send to a phone
  ffmpeg -v error -y -i tokyo_fireworks.mp4 -vf scale=1280:720 -c:v libx264 -preset slow -b:v 1600k -maxrate 2000k \
    -bufsize 4000k -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart tokyo_fireworks_720p.mp4
  ffmpeg -v error -y -i side_by_side.mp4 -vf scale=1120:-2 -c:v libx264 -crf 24 -preset slow -c:a aac -b:a 128k \
    -movflags +faststart side_by_side_small.mp4
fi
# the film and ours side by side, 1920x540
ffmpeg -v error -y -i side_by_side.mp4 -c:v libx264 -preset slow -crf 22 -maxrate 6M -bufsize 12M \
  -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart side_by_side_share.mp4
ls -la *.mp4 | awk '{print $5, $9}'
echo ALL DONE
