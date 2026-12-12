# Overnight progress: extending the Tokyo fireworks film to ~2:10

Request (2026-12-12, user asleep): add new fireworks clips at scenic Tokyo locations so the film runs about 2:10
(it was 46 s). Choose shapes, locations and camera paths without asking. If usage runs out, continue after reset.

## Done
- Zodiac animals: 15-17k stars, lit/shaded colours, eyes, details (cine/zodiac3d.py).
- 15 shapes from the user's picks + 12 new ones (cine/shapes3d.py): phoenix, whale, wave, maneki_neko, lanterns,
  ferris_wheel, knot, kiku, dragonfly, snowflake, sensu, heart. Previews: cine/shapes/preview_shapes_*.png.
- Harness: shapes take yaw, pitch, roll (Shapes.image, Cine.shell).
- Film-matched shots (cine/make_wwy.py): every special replaces one film burst (27 of them), none added.
- Cine world D:/tokyo-mc-data/cinegame/saves/tokyo23-cine now has all 3440 regions (copied, missing only, from
  D:/tokyo-mc-data/game/saves/tokyo23).

## Landmarks (block x, z; street level about y -63)
Tokyo Tower -1969, 2510 (top ~270) | Skytree 3945, -3200 (top ~540) | Rainbow Bridge -350, 4963 |
Odaiba 745, 6106 | Asakusa Sensoji 2678, -3722 | Imperial Palace -1296, -441 | Tokyo Station -150, 0 |
Shibuya crossing -6034, 2405 | West Shinjuku (Tocho) -6826, -913 | Roppongi Hills -3381, 2264.
(`tokyo-mc/target/release/tmc.exe inspect <lat> <lon>` converts.)

## Plan for the new clips (~84 s)
F Shibuya street, G Shinjuku rise, H Tokyo Tower, I Rainbow Bridge / bay, J Sumida river + Skytree,
K finale aerial. Render each shot in its own game run (shots after the first in one run lose stars).

## Next steps / status
- [x] fixed: shape files' hex colours now load via the stand-in table (Cine.shell)
- [x] scouted all locations (cameras above ~y 200 go grey with haze: keep them low)
- [x] new scenes written in cine/make_wwy.py: F_shibuya 10 s, G_shinjuku 12, H_bay 14, I_tower 14, J_sumida 14,
      K_finale 20 (names sort in playing order); cine/assemble.py now includes them in the main video
- [x] user (before sleeping): balance detail vs size. Shapes are resampled to about one star per 3.5 px of their
      on-screen width ("cells" in the shot file, Shapes.image), stars ~half a cell (make_wwy.zodiac SPACING_PX).
- Usage: 5-hour window resets 04:40 local; session wake-ups set at 04:47 and 05:53 (CronCreate, one-shot).
  Pause at ~85% used.
- [x] stills of new scenes (st8): F fixed (camera started inside a wall), G dragonfly moved off Tocho, H ok,
      I ok, J crane lowered. K_finale: dark cloud-shaped holes in high bursts and the phoenix's wings missing;
      testing with scratchpad ptest.json (phoenix with/without cells, same shells at half distance). Theory: Photon
      clouds sit much lower than 1200 (CLOUDS_SCALE?) so bursts above ~y 200 are inside them.
- Harness: cine lifts the mod's 9000-spark sampling for filmed shapes (BuildFireworkStarterMixin.fwcine$budget).
- [x] stills of every shot (cine-out/st8) all checked; film shots A/B/C/E fine with the swapped specials.
- [x] phoenix test: wings were simply above the frame (tall shapes need vertical room). Lowered maneki, snowflake,
      dragonfly, kiku, jellyfish, phoenix, sun. Dark holes did not reproduce (likely stills-mode artefact of a
      moving camera): CHECK the final K_finale frames around 2 s and 13.5 s for dark blots.
- [x] full render done 02:22 (film7): 129.8 s, all 11 shots. First cut copied to cine-out/film7/v1 and SENT
      (tokyo_fireworks_720p.mp4). Dark cloud blots confirmed in K_finale (2 s, 13.5 s, 15.5 s).
- [x] DONE 02:50: K_finale fixed (no blots), final cut sent (film7/video/tokyo_fireworks_720p.mp4 and
      side_by_side_720p.mp4). Wake-ups cancelled. Nothing committed yet; ask the user.
- (old) K_finale re-render RUNNING since ~02:27 with its bursts at 62% distance (lower, under the clouds); the script
      then rebuilds all videos in film7/video. NEXT: check K frames 48, 120, 250, 324, 372 (f_000NN.png) for blots;
      if clean, send film7/video/tokyo_fireworks_720p.mp4 as the fixed cut; if not, say so and keep v1.
- (old) full render RUNNING since ~01:55: `sh cine/render_all.sh D:/tokyo-mc-data/cinegame/cine-out/film7 <gw.sh>`
      (resumable: skips shots with logs/<shot>.done; ends with "ALL DONE" and the 720p copies).
- [ ] then: check frames (contact sheet), send tokyo_fireworks_720p.mp4 (+ side_by_side_720p.mp4) with
      SendUserFile, summarise for the user, mark the plan done, delete leftover wake-ups (CronList/CronDelete).
