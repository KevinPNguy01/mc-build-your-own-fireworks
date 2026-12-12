# Cinematic renderer

Dev-only tools for filming the mod's fireworks: a scripted camera, timed shells and frame capture, run inside a
real Minecraft client. They are not part of the mod jar.

## Pieces

| Path | What it is |
| --- | --- |
| `src/cine` | The `fireworkwand_cine` dev mod: reads a shot list, flies the camera, fires shells and saves frames. |
| `cine/make_wwy.py` | Writes `wwy.json`, the shot list for the Tokyo fireworks scene (five shots). |
| `cine/sculpt.py` | A small signed-distance-field sculptor: blended ellipsoids, cones and tubes, sampled into a shell of stars. |
| `cine/zodiac3d.py` | The twelve zodiac animals as 3D shells (`shapes/<animal>.json`) plus preview sheets. |
| `cine/zodiac.py` | Flat shells: the zodiac kanji (`shapes/<animal>_kanji.json`) and flat emoji animals (`*_flat`). |
| `cine/assemble.py` | Joins the saved frames into one video, and optionally a side-by-side with a reference clip. |
| `cine/probe*.json` | Small shot lists used to find heights and test the time of day. |

## Running

```
./gradlew runCine -Pfwcine.shots=<path to wwy.json> -Pfwcine.rundir=<game folder> [-Pfwcine.mode=stills] [-Pfwcine.only=A_aerial,D_helipad] [-Pfwcine.out=<dir>]
```

- `rundir` is a game folder that holds the world named in the shot list, plus Iris, Sodium and a shader pack.
- `mode=stills` saves only the frames listed under each shot's `stills`. Otherwise every frame is saved at the shot list's
  `fps`, while the game runs in slow motion (`tps`) so heavy shells keep up.
- The run ends by itself after the last shot (`FW-CINE DONE` in the log).

Then `python cine/assemble.py <out>/screenshots <video dir> [reference video]` (needs ffmpeg on PATH).

## Shot list

Top level: `world`, `fps`, `tps`, `settle` (ticks to wait after teleporting), `min_px` (smallest star size on screen),
`proxy_beyond` (shells further than this are drawn as scaled copies on the same line of sight, so they stay inside
the far plane), `clear_trees` and `dress` (block edits made to the world copy before filming), `shells` (templates a
firework names with `"use"`), and `shots`.

Each shot: `name`, `duration` (seconds), `time` (Minecraft time of day), `keys` (camera keys `t`, `p`, `look`, `fov`,
joined with Catmull-Rom curves), `fireworks` and `stills`. Per-shot `min_px` and `proxy_beyond` override the top level.

Each firework: `t` (burst time), `at`, `shape` and its size (`r`, `scale`, `stars`), `colors`, `fade`, `star` (star
size in blocks), `streak`/`streak_life` (tails on fast stars), `rise`/`climb` (the rocket), `trail`, `twinkle`.
`"shape": "image"` loads `file` (relative to the shot list) and takes `scale` in blocks per model cell and `yaw` in
degrees toward the camera.
