#!/bin/sh
# Renders every shot in cine/wwy.json (or SHOTS), then builds the videos.
# Usage: [RD=112] [HEAP=24G] [SETTLE=s] [DRAFT=1] sh cine/render_all.sh <out dir> [gradle wrapper, default ./gradlew]
# Shots that film at the same render distance (their "rd_max", capped by RD) share one game run, so the game starts and
# opens the world once per group instead of once per shot. A shot the group run did not finish (the GPU running out of
# memory past 32 chunks, a crash) is retried on its own, nearer (96, then 80 chunks).
# SETTLE is the longest wait for the world to load before each shot (it ends early once everything is in); by default
# 60 s at 32 chunks and 150 s further out. DRAFT=1 renders at half size (960x540) for a quick look (no supersampling).
# RD is the render distance in chunks: past 32 the cine mixins widen the server and client limits.
# SHOTS=cine/song_vertical.json films another shot list; its "aspect" (width / height) below 1 films upright, 1080x1920.
# SONG=<file> SONG_FROM=<s> puts that song under the fireworks, from that second of it, and leaves out the side by side.
# ONLY=<shot,shot> films just those and stops there; a later run films what is still missing and builds the video.
cd "$(dirname "$0")/.." || exit 1
OUT=${1:-D:/tokyo-mc-data/cinegame/cine-out/film7}
GW=${2:-./gradlew}
FF=/c/Users/kevin/Minecraft/1.18/ffmpeg-5.0.1-essentials_build/bin
SHOTS=${SHOTS:-cine/wwy.json}
mkdir -p "$OUT/logs"
set -- $(python -I -c 'import json, sys
print(*((1920, 1080) if json.load(open(sys.argv[1])).get("aspect", 2) > 1 else (1080, 1920)))' "$SHOTS" | tr -d '\r')
W=$1; H=$2

# run <log> <rd> <supersample> <shot,shot,...>: one game run; marks every shot it finished as done. A shot with
# "supersample": n (1.5, 2) renders at n times the size and its frames are scaled back down, which smooths detail finer
# than a pixel (Tokyo Tower's lattice shimmers at a distance otherwise)
DH=D:/tokyo-mc-data/cinegame/config/DistantHorizons.toml
# the distant city's settings as they were (also after a run that was cut off)
restore() { [ -f "$DH.full" ] && mv -f "$DH.full" "$DH"; }
trap restore EXIT
trap 'exit 130' INT TERM
restore
run() {
  settle=${SETTLE:-$([ "$2" -le 32 ] && echo 60 || echo 150)}
  ss=$3; [ -n "$DRAFT" ] && ss=1
  if [ -n "$DRAFT" ]; then size="-Pfwcine.width=$((W / 2)) -Pfwcine.height=$((H / 2))"
  else size=$(awk -v w="$W" -v h="$H" -v s="$ss" 'BEGIN {printf "-Pfwcine.width=%d -Pfwcine.height=%d", w * s, h * s}'); fi
  # a supersampled shot with a wide view of the city asked for 17.1 GB of graphics memory (the card has 16): it crawled, then crashed.
  # The distant city a step coarser, and no finer because the camera is zoomed in: 13.7 GB, and no difference to see
  if [ "$ss" != 1 ]; then
    cp "$DH" "$DH.full"
    sed -i 's/increaseQualityWhenZoomedIn = true/increaseQualityWhenZoomedIn = false/; s/horizontalQuality = "EXTREME"/horizontalQuality = "HIGH"/' "$DH"
  fi
  "$GW" runCine "-Pfwcine.shots=$(pwd -W)/$SHOTS" "-Pfwcine.rundir=D:/tokyo-mc-data/cinegame" \
    "-Pfwcine.mode=video" "-Pfwcine.settle=$settle" "-Pfwcine.rd=$2" "-Pfwcine.heap=${HEAP:-24G}" \
    $size "-Pfwcine.only=$4" "-Pfwcine.out=$OUT" > "$1" 2>&1
  restore
  grep -a "FW-CINE WARN" "$1" | sed 's/.*FW-CINE WARN/WARNING:/'  # (a hole in the city, a world that did not finish loading)
  for s in $(echo "$4" | tr , ' '); do
    if grep -aq "FW-CINE INFO shot $s done" "$1"; then
      if [ "$ss" != 1 ]; then
        python -I - "$OUT/screenshots/$s" "$W" "$H" <<'EOF'
import glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
size = int(sys.argv[2]), int(sys.argv[3])
def shrink(f):
    im = Image.open(f)
    if im.size != size:
        im.convert("RGB").resize(size, Image.LANCZOS).save(f + ".part", "PNG")
        im.close()
        for wait in (1, 1, 2, 4, 8, 0):  # (Windows refuses while another program is looking at the frame)
            try:
                return os.replace(f + ".part", f)
            except PermissionError:
                if not wait: raise
                time.sleep(wait)
with ThreadPoolExecutor(4) as ex:
    list(ex.map(shrink, glob.glob(os.path.join(sys.argv[1], "f_*.png"))))
EOF
      fi
      echo "$s at $2 chunks$([ "$ss" != 1 ] && echo ", ${ss}x supersampled"):$(grep -a "FW-CINE INFO shot $s done" "$1" | sed 's/.*done: //;s/ SQ.*//')"
      touch "$OUT/logs/$s.done"
    else
      rm -rf "$OUT/screenshots/$s"
    fi
  done
}

# "<rd> <supersample> <shot>": the distance each shot films at, and its supersampling
# (Python on Windows ends its lines with CR LF: strip the CR, or it sticks to the shot names)
python -I - "${RD:-112}" "$SHOTS" "$ONLY" <<'EOF' | tr -d '\r' > "$OUT/logs/plan.txt"
import json, sys
only = [n for n in sys.argv[3].split(",") if n]
for s in json.load(open(sys.argv[2]))["shots"]:
    if not only or s["name"] in only: print(min(int(sys.argv[1]), s.get("rd_max", 999)), s.get("supersample", 1), s["name"])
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

[ -n "$ONLY" ] && { echo "FILMED $ONLY"; exit; }
export PATH="$FF:$PATH"
if [ -n "$SONG" ]; then
  python -I cine/assemble.py "$OUT/screenshots" "$OUT/video" --shots "$SHOTS" --music "$SONG" --music-from "${SONG_FROM:-0}" > "$OUT/logs/assemble.log" 2>&1 \
    || { tail -5 "$OUT/logs/assemble.log"; echo "FAILED to put the video together"; exit 1; }
  tail -1 "$OUT/logs/assemble.log"
  cd "$OUT/video" || exit 1
  # full size to watch and share, and two thirds of it, under 30 MB, to send to a phone
  ffmpeg -v error -y -i tokyo_fireworks.mp4 -c:v libx264 -preset slow -crf 19 -maxrate 9M -bufsize 18M \
    -pix_fmt yuv420p -c:a copy -movflags +faststart tokyo_fireworks_share.mp4
  ffmpeg -v error -y -i tokyo_fireworks.mp4 -vf scale=$((W * 2 / 3)):$((H * 2 / 3)) -c:v libx264 -preset slow -b:v 2100k -maxrate 3000k \
    -bufsize 6000k -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart tokyo_fireworks_phone.mp4
  ls -la *.mp4 | awk '{print $5, $9}'
  echo ALL DONE
  exit
fi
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
    -bufsize 4000k -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart tokyo_fireworks_720p.mp4
  ffmpeg -v error -y -i side_by_side.mp4 -vf scale=1120:-2 -c:v libx264 -crf 24 -preset slow -c:a aac -b:a 128k \
    -movflags +faststart side_by_side_small.mp4
fi
# the film and ours side by side, 1920x540
ffmpeg -v error -y -i side_by_side.mp4 -c:v libx264 -preset slow -crf 22 -maxrate 6M -bufsize 12M \
  -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart side_by_side_share.mp4
ls -la *.mp4 | awk '{print $5, $9}'
echo ALL DONE
