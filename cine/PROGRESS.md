# Progress: following the film from 39:23.5 (round 2, started 2026-12-12 07:10 PST, user away)

(Round 1, the overnight 2:10 cut with scenes A-K, is committed as 5872704.)

## The user's requests (2026-12-12 morning)
1. Every scene has at least one shaped firework; each shape is used only once in the whole video.
2. About a third of all bursts are shaped. Every shaped one REPLACES a burst, never an extra one.
3. Fix: dark stars at ~29 s (C_reach); wave shape not recognisable; Tokyo Tower needs four legs; the shot at ~46 s
   (F_shibuya) starts in or against a wall.
4. Follow the film shot by shot from 39:23.5 (2363.5 s) to the end of the fireworks (2476.7 s, rain starts).
   City views are matched (as night shots with our fireworks); character shots get our own shots, neighbouring
   character shots merged into one. Then 10 s of our own (finale). Total about 2:03.
5. Sky: like the film's fireworks shots (dark blue-grey, clouds just visible), no moonlit clouds. New scenes looked
   like daytime because they face east toward a full moon (day 0 = full moon). Plan: new moon (day 4) = time
   4*24000 + 14300 for the new shots (MOONLESS in make_wwy.py); A-E keep 13800-14300.
6. Answered already: time is frozen (gamerule advance_time false).

## Shot list (cine/make_wwy.py, names sort in playing order; assemble.py FILM has the film times)
01_roof 3.37 (match) | 02_shibuya 5.51 (custom) | 03_shinjuku 3.50 (match, telephoto from Mori roof) |
04_station 2.50 (custom, Tokyo Station) | 05_sunset 6.01 (match) | 06_towers 6.50 (match, Mori + Tokyo Tower) |
07_stadium 6.51 (match, National Stadium aerial) | 08_aerial 24 (A) | 09_crowd 4.8 (B) | 10_shinjuku_rise 3.46
(custom) | 11_reach 3.0 (C) | 12_sumida 4.01 | 13_roof_wide 4.0 (match) | 14_bay 6.51 | 15_roof_wide2 8.01 (match) |
16_tower 7.51 | 17_helipad 7.7 (D, its shell is now the kiku shape) | 18_skyline 6.3 (E) | 19_finale 10.
62 shaped of 180 bursts; make_wwy.py asserts no shape is used twice.

## Shapes (cine/shapes3d.py)
- tokyo_tower rebuilt with four legs and arches; wave rebuilt (woodblock curl, barrel, foam claws).
- 23 new: mt_fuji pagoda skytree shinkansen daruma goldfish uchiwa owl octopus sea_turtle seahorse rose lotus star
  crescent_moon atom music_notes hot_air_balloon paper_plane diamond bonsai swan earth (previews 1-3, 9).

## Findings
- Dark stars at 29 s did NOT reproduce (stills and video of C are clean now). Likely the overnight render shared the
  GPU with the Tokyo session's Blender renders. Avoid heavy CPU/GPU work while rendering; check all shots' frames.
- Scouting: new moon (MOONLESS) gives a dark blue starry sky like the film. Cameras fixed from scout2/scout3.
- Roof steel frame for 01 is set dressing (DRESS += ...) on the roof's NE corner, out of the other roof shots.

- 07:57 user: "turn off the moon completely". Shader (D:/tokyo-mc-data/cinegame/shaderpacks): MOON_I=0.00 in
  photon_v1.4_fw.txt (backup .before_moon_off) and the moon disc disabled in photon_v1.4_fw/shaders/include/sky/
  sky.glsl (backup sky.glsl.orig). film8 render stopped after 07; every shot gets re-rendered with the new sky
  (render to a fresh dir, film9). Test stills: cine-out/moon0.

- Moon fully off = pitch-black sky (rejected). Final: MOON_I back to 1.80, moon disc off (sky.glsl), and moonlight
  scattered evenly at night: atmosphere_mie_phase_moon isotropic (include/sky/atmosphere.glsl, .orig backup) and
  clouds_phase_single/multi isotropic when sunAngle >= 0.5 (include/sky/clouds/common.glsl, .orig backup).
  No halo, sky and clouds still lit. Test: cine-out/nohalo. Sent to user.
- 09:40 full re-render to cine-out/film9 (Blender from the Tokyo session is running at the same time: check
  every shot for dark spokes).

- 09:54 user: sky "a little less blue and more black": sky.glsl draw_sky desaturates 50% and darkens to 0.65
  (fw-cine comment). Test: cine-out/blacker. film9 stopped (incomplete; re-render everything to film10).
- 09:56 user: swan wings and the bullet train "could use some work": both rebuilt (layered wing feathers; two-car
  train, long flat nose, green roof, pink stripe, windows).
- GOTCHA: TaskStop on a background render_all.sh does NOT stop its loop (the next shot still launches). Kill the
  sh.exe render_all process (and its gradle/java children) by PID too.

- DONE 10:44: film10 rendered (darker sky, new swan and train), all 19 shots checked clean, videos sent
  (cine-out/film10/video). Nothing committed yet.

## Round 3 (user feedback after film10)
- Removed the roof steel frame (looked odd; also floated in other shots). 01 reframed (low on the roof, looking SW).
- Camera motion measured from the film with optical flow (scratchpad motion.py -> FILM_MOTION in make_wwy.py):
  film_cam() turns/zooms matched cameras like the film (01, 03, 05, 06, 18); 07 orbits the stadium (the ground
  turns ~20 deg like the film's helicopter); 13 and 15 static. A and C not measurable (fly-through / hand).
- Sky: visible sky only (not deferred0's sky map, which lights the city) -> sat 0.35, x0.38; STARS_INTENSITY 1.0,
  STARS_COVERAGE 0.65 (photon_v1.4_fw.txt).
- Shapes: peacock replaces the kiku in 17_helipad (the 1:42 burst); bonsai rebuilt with needle tufts.
- Chunks: Cine settle now visits the camera path (first half of the settle), render_all settle 50.
- Test stills: cine-out/frames11 checked OK (near-black sky with stars, cameras, peacock).
- User: use the updated Tokyo world. Copied the 208 landmark regions (list = D:/tokyo-mc-data/backup-landmarks)
  from game/saves/tokyo23 into the cine save (old ones + DH sqlite backed up in cinegame/backup-before-landmarks),
  deleted their ChunkHash rows and the FullData LOD sections over them so DH rebuilds them. Warm-up run
  (cine/_t_warm.json, settle 90, stills to cine-out/warm) then full render to film11. Delete cine/_t_warm.json.

- DONE 22:25: film11 rendered (all 19, 0 repeated except 08 (5) and 19 (2)); 04 re-aimed at the new red-brick
  station (camera on the Marunouchi plaza). Camera motion re-measured: 01/03/05/06/18 match the film within ~10-20 %,
  07 rotates 23.6 deg vs 19.6, 13/15 static. Sent tokyo_fireworks_720p.mp4 and side_by_side_small.mp4 (12 MB).
  Shape previews not yet regenerated. Nothing committed.

## Round 4 (user: replace 01/10/13/15 with Senso-ji, Odaiba/Fuji TV, Nijubashi, Diet; film at max detail)
- DH artifacting (curtains under the Rainbow Bridge) = DH LOD merging gaps at ~900 m. Fix: vanilla chunks far out.
- Render distance past 32 (dev-only mixins): OptionInstanceAccessor (set value without range check) +
  broadcastOptions; ChunkMapMixin (server view distance clamp 32); DistanceManagerMixin (player ticket tracker 32,
  bytes so <=120); ChunkTaskPriorityQueueMixin (priorities past the 46-entry list). -Pfwcine.rd, -Pfwcine.heap.
- Tests (bay/towers): rd 96 = 30k chunks, heap 14 GB; rd 112 = 41k, heap 18 GB; rd 120 = 47k, heap 23 GB of 24.
  VRAM reads ~15.9 GB at 96 and 112 alike (driver fills it). 112 video at tps 4: 80/156 repeated (2.4 fps) ->
  tps 1 now (needs 1.2 fps). render_all: RD=112 HEAP=24G SETTLE=150 defaults. DH: verticalQuality PIXEL_ART,
  horizontalQuality EXTREME (backup DistantHorizons.toml.before_quality).
- Shibuya 109 tile (regions x -16..-13, z 4..7) copied from the main save (backup cinegame/backup-before-109), DH
  cache over it cleared.
- 112 chunks crashed some shots with VK_ERROR_OUT_OF_DEVICE_MEMORY (Sodium buffer upload). render_all now retries a
  failed shot at 96, then 80. A 20-tick preroll after the tick-rate switch removes the start-of-shot stall.
- New scenes: 01_asakusa (pagoda + Skytree), 10_odaiba (Fuji TV + Rainbow Bridge), 13_nijubashi (moat, lit bridge),
  15_diet (push-in on the axis). Shapes kept from the old 01/10/13/15.
- DONE 07:05 Dec 13: film12. Distances: 112 for 02, 04, 07, 08, 09, 10, 14; 80 for 16 and 19; 96 for the rest.
  Repeated frames: 04 (1), 07 (3), 08 (8), 15 (2), 19 (2), the rest 0. Sent 720p + side_by_side_small.

## Round 5 (user feedback on film12)
- Clipping: 10_odaiba fireworks burst ~1 km out, behind Fuji TV/tower tops -> camera tilted up (look y 170);
  15_diet lotus behind the glass tower -> raised (v 0.17, u 0.40).
- Stutter ~0:34 = 08_aerial repeated frames 7-8, 29-32, 91-92 (no fireworks then; terrain uploads while flying,
  GPU nearly full at 112). Re-render at 96.
- New shapes: sailboat (yacht, rainbow spinnaker) and dolphins (two leaping) replace wave and seahorse in 14_bay.
- Tokyo session batch: Shibuya 109 (copied), Tokyo Tower floodlights r.-4..-1 x 4..7 (installed, not copied yet),
  Mori Tower rebuilt (helipad now a raised deck, top y 172, centre -3431,2309 -> 17_helipad camera must move),
  Azabudai Hills, National Stadium, Jingu Stadium seats, Shibuya towers: installing in 1-2 h; it will message the
  region list. Notes: side-session-notes/.../tokyo-mc-landmarks-for-film.md. Then copy all, re-aim roof cameras,
  reshoot all 19 (film14).
- film13 = film12 + re-rendered 08/10/14/15 (test of the fixes).

## Round 6 (user feedback on film14/film15, 2026-12-13)
- Unloaded chunks / grey areas (film14 0:55, 1:32, 1:47; film15 0:40): moving cameras outran chunk streaming.
  The server ran at the slow-motion tick rate (1 tps), so it sent chunks 20x slower than normal. Fix: frame-locked
  shots get slow motion from the film clock only (DeltaTrackerTimerMixin), so the server runs at 20 tps while
  rolling. Each frame also waits (step -3, film time held, frame not saved) until every chunk within render
  distance - 2 of the camera is on the client and Sodium has built it, for at most 30 s per shot.
- DH overdrawPrevention 0.7 (tried to hide the vanilla/DH seam) made the grey band worse: back to -1 (auto).
  Past 32 chunks the seam still opens in long city views, so only the bridge shots film further out
  (RD_MAX: 10/14 at 112, 12 at 96, the rest 32).
- Black lines on the bay = water saved at stepped levels; the Tokyo session levelled sea/rivers/moats (128 tiles
  copied, backup cinegame/backup-before-water). 50 m helipad: r.-8..-5 x r.4..7 (backup-before-helipad50).
  DH cache: delete only FullData levels 0-3 over copied tiles (coarse levels rebuild slowly, see round 5).
- 11_reach: bursts at ~270 m instead of ~550 m (they sat in the cloud layer when looking up).
- Zoom shots 03/05/06/18 now move (make_wwy move_cam: the film's pan/tilt become truck/crane, its zoom a dolly).
- Speed: render_all runs all shots of one render distance in one game (stars are fine after the first shot);
  settle 60 s at 32 chunks, 150 s further, ending early once loaded (~35 s). Full film ~40 min (was 3.5 h).
  Video: tokyo_fireworks_1080p.mp4 (frames were always 1080p); DRAFT=1 makes a half-size draft.
- Stills mode is not frame-locked: rollReset only for video shots (stills came out empty).
- film16 = this round.
- Later round 6 edits: 11 Saturn centred; 17 peacock twinkles, two shells at 2.2 s; 19 finale 14 s.
  Finale glitch = Distant Horizons' solid LOD of Tokyo Tower showing through the lattice once the far legs pass
  512 blocks (32 chunks): keep the whole tower (~90 wide) under ~440 blocks from the camera. Big finale shell moved
  to 1000 blocks (proxy_beyond 1100) so its streaks stay behind the tower. "supersample": 2 renders a shot at 4K
  and Lanczos-scales the frames to 1080p (lattice shimmer). Tower floodlights: r.-4..-1 x r.4..7 recopied
  (backup-before-floodlights).

## Round 7 (user feedback on film16, 2026-12-15)
- Film look: the film's shells open more slowly, keep a glowing tail all their life and droop as they burn out.
  Templates now: chrys drag 0.935, life 4.4, streak 100 (longer than the life, so tails never stop), streak_life 14;
  small/pass likewise; dots 2.6 s; figures 3.4 s. "droop" (share of the radius the stars sink by ~3 s) sets each
  shell's gravity from its radius in make_wwy.shell(). R_ now sizes with the template's drag.
- 08 aerial: shapes burst near the frame edge and the forward flight carried them out. fit_shapes() (make_wwy,
  run on every shot after the list is built) moves each shaped shell as little as it can (place, then distance,
  then size; largest first) so that for its whole life it stays in frame, under 45% of the frame wide, clear of
  every other shaped shell (plain shells may overlap them: the user's call), and above the horizon (below it, it
  reads as stuck in the ground; off for 06/07/18, which look down on the city by design). 08 also keeps shapes
  between y 60 and 220 (rooftops, clouds), 14 above y 45 (the whale sat on Rainbow Bridge). Monkey and tiger moved
  to the quiet 14-15 s stretch (8-11 s had no room); the late group (crane ... ox) respaced; 14's whale gone
  before the dolphins. 06/16/19 also keep shapes off Tokyo Tower (tower_points: the octopus and phoenix sat on its
  spire). Boxes cover 1.15x the life (stars vary +-10% and fade late). Check: scratchpad overlap.py-style report
  (in_frame, horizon, crowding). film17: all shots, then 08/09/12/14/18/19 and 05/08/14/19 re-rendered after fixes.
- 09 crowd ("the stadium scene"): our shapes now open first (0.25-1.15 s, left half, life ~4 s), the four
  chrysanthemums after (1.75-2.35 s, right half).
- 16 tower: knot replaced by Hokusai's wave (yaw 180, curling in toward the tower) with the bonsai opposite, both
  up from ~2.5 to ~5.3 s: the thumbnail moment. Shapes late in 10/12/13/14 burst ~0.5 s earlier; 14 ferris wheel
  moved in from the edge.
- film17 = this round.
- After film17: 09's four film chrysanthemums are now our shapes at the film's places and times, followed by the
  film's small coloured shells as plain ones; droop 0.35 -> 0.12 (0.08 fly-through) so stars float down; 08's
  sakura dropped (edge-on, unreadable). render_all's fallback loop now runs the game with stdin from /dev/null
  (it ate plan.txt, so later fallbacks never ran).
- Star motion (user: stars sat as short stubs; the film's keep creeping outward, see its big shell at 1:40 of the
  side by side): Look.coast in Cine.java replaces the mod's friction with air drag (each tick v /= 1 + k v), so a
  star brakes hard and then keeps moving out (share of the way = ln(1 + coast n) / ln(1 + coast coast_ticks)).
  chrys/small/pass: coast 0.8, coast_ticks 30/26, sink 0.1 (max sink speed as a share of R per second; the
  gravity follows from R in make_wwy.shell). grow() and roto() follow the same law.
- Gravity from the burst still made the shells sag ~1.3 s in (user, helipad). Look.sinkAfter (JSON sink_after):
  a coasting star has no gravity until that share of its life, then gets it back (Cine.Coast). Now sink_after
  0.6, sink 0.12 (0.18 gave long rain streaks at the end; pass 0.1). Helipad check: scratchpad cmp17.sh builds a
  film/ours still sheet and clip.
- Then (user: at the end stars dropped straight down): the fall is kept apart from the drag (Cine.Coast tracks the
  outward velocity and the sink separately; drag on the whole speed ate the outward part), sink capped at sink_max
  (make_wwy: sink * R / 20 per tick, reached in 1 s). And proxied shells (far ones drawn f times smaller, nearer)
  now fall f times as fast (Look.scaled): they used to sink 1/f too fast, ~8x at the helipad, which is why every
  far shell looked droopy. sink 0.05 (pass 0.04), sink_after 0.6. film18 = this.
- Shapes felt short next to the shells (user). Figures now: life 4.8 (08: 4.0, the flight carries them out anyway),
  coast 3 / coast_ticks 30 (they brake into shape and grow to ~1.26x, the same factor for every star, so the shape
  holds), and come apart at 75% of their life (Look.dissolveAt/Speed/Tail: each star pushed out from the centre
  at 1.2% of the width per tick with a 6-tick tail, sinking at most 8% of the width per second; make_wwy
  figure_motion sets these after fit_shapes). burst_early(): no shape bursts after the middle of a short shot, or
  too late to live out its life in a long one. fit_shapes weighs overlap x3. Dropped: 08 helix, 14 whale (no
  room for them alive that long). 09's four shapes made smaller to fit in a row; rects keep them off the hotel
  right of the stands. film19 = this.
- The dissolve's outward push read as the shape speeding up again after it had slowed (user). Dropped it: at
  dissolve_at each star keeps its slow coast, grows its tail and sinks at its own speed (0.5-1.5x sink_max, from a
  hash of its position), so the shape crumbles and droops. dissolve_speed is gone.
- That droop read as sudden (user): every star turned to a falling streak on the same frame, and the shape
  blinked out. Now each star comes apart at its own moment between 70% and 90% of the life (hash of its aim),
  starts sinking only then, half as fast (4% of the width per second, reached over 1.5 s), and its lifetime ends
  a quarter of the life (~1.2 s) after its own start, so the shape thins out over about two seconds and lasts a
  little longer than before (at 60%/+20% it vanished 0.4 s sooner).
- Then no sink at all for shapes (user): figure template gravity 0, sink_max 0 (figure_motion is gone). They
  thin out in place with short drift tails. film20 = this. film20 = this.

## Status
- [ ] RENDERING film8 since 07:44 (`sh cine/render_all.sh D:/tokyo-mc-data/cinegame/cine-out/film8 <gw.sh>`,
      resumable). Then: contact sheets per shot, fix + re-render bad shots (delete logs/<shot>.done), send 720p
      video + side-by-side, regenerate all preview sheets (python cine/shapes3d.py, after rendering).
- [x] shapes built and checked in previews
- [x] new shot list written (cameras are first guesses; scout stills pending)
- [ ] C dark stars: test files cine/_t_Ca/Cb/Cc.json (as is / no proxy / max_px 8), then scout cine/_t_scout2.json
      (new cameras, moon tests), all run by scratchpad ctest.sh -> cine-out/ctest and cine-out/scout2.
      Hypothesis: stars that end up high (cloud layer, ~y 230+) render black; the proxy pulls far shells closer.
      DELETE cine/_t_*.json when done.
- [ ] fix cameras from the scout stills (02 wall, 04, 06, 07, 13, 15)
- [ ] render all (cine/render_all.sh to cine-out/film8), check, send 720p video + side-by-side
