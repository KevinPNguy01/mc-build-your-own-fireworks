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
| `cine/assemble.py` | Joins the saved frames into one video with sound, and optionally a side-by-side with a reference clip. |
| `cine/sound.py` | Makes the soundtrack: a launch and an explosion per shell, timed to the picture, cut from two public-domain recordings of real displays (its docstring says which, and where they go), or with `minecraft` at the end, from the game's own sounds. |
| `cine/preview.py` | Quick test videos of shots without the game: camera, firework placement and timing over a plain blocky city, each firework numbered. |
| `cine/preview_tiles.py` | Turns the filming world into light 3D tiles for `preview.py` (once; again with `--redo` after the world changes). |
| `cine/song_cut.py` | A 90-second cut of scenes 04 to 14 to a song, cuts and bursts on its beat, ending on 2027 round Tokyo Tower: writes its own shot list for `preview.py --shots … --music …`. |
| `cine/song_full.py` | The whole film (19 scenes, 2:07) to the last 2:07 of the song, 2027 on its last notes: a shot list for `preview.py --shots … --music … --music-from 53.621`. |
| `cine/vertical.py` | A 9:16 version of a shot list: every scene framed afresh for a tall picture, its fireworks laid out again up the sky at the same times. |
| `cine/song_vertical.json` | The approved shot list of the vertical 90-second version (made by `song_cut.py`, then `vertical.py`). |
| `cine/probe*.json` | Small shot lists used to find heights and test the time of day. |

## Trying a shot

```
python cine/preview.py out.mp4 05_sunset 16_tower
```

takes seconds, with sound and no game. Stars move as filmed; light, smoke, clouds and fine detail are left out. Edit the
shot in `make_wwy.py` (or a copy of `wwy.json`, given with `--shots`), look, repeat, then film it. The number on a
firework is its place in the shot's list, from 1. Needs PyOpenGL, pygame, numpy, Pillow and ffmpeg on PATH.

## Running

```
./gradlew runCine -Pfwcine.shots=<path to wwy.json> -Pfwcine.rundir=<game folder> [-Pfwcine.mode=stills] [-Pfwcine.only=A_aerial,D_helipad] [-Pfwcine.out=<dir>]
```

- `rundir` is a game folder that holds the world named in the shot list, plus Iris, Sodium and a shader pack.
- `mode=stills` saves only the frames listed under each shot's `stills`. `mode=load` only loads each shot and logs how long that took. Otherwise every frame is saved at the shot list's
  `fps`, while the game runs in slow motion (`tps`) so heavy shells keep up.
- The run ends by itself after the last shot (`FW-CINE DONE` in the log).

Then `python cine/assemble.py <out>/screenshots <video dir> [reference video]` (needs ffmpeg on PATH and numpy).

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
