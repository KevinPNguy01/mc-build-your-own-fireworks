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
  thin out in place with short drift tails. film20 = this.
- Burst light: the shader now lights the scene from each burst. Cine tracks each burst's live stars (FireworkLights, up to 32,
  their current colours plus a 0.1 s flash; -Pfwcine.light, default 40000) and IrisUniformsMixin hands them to the shader as
  fw_light_posN/colN. photon_v1.4_fw: include/lighting/firework_lighting.glsl lights surfaces open to the sky (no shadows) and
  adds a halo in the air a few burst radii across (FW_SCATTER_I 0.00004); backups *.before_fwlight. Tested on 16_tower (test27).
- Light fade (user: fade more gradually): flash 1.5x over 0.4 s (was 3x over 0.1 s), each star's light dims with age
  (to 30% at its end), and a burst's light rises at once but falls no faster than 1/e per 0.7 s. test28.
- Light follows the stars (user: the sparse green shell was as bright as the rest, light outlasted the stars): each star
  counts as it looks (vanilla sprite shrink spark_7->spark_0, measured: 1.0 ... 0.24, times its alpha), light ~ glowing
  stars / 400, levelling off toward 1200 (shapes have 1.5k-12k stars; by area they washed the frame out), release 0.15 s.
  Flash scales with the shell's star count too. Log line 'FW-CINE LIGHT burst' gives stars per shell. test30.
- Glow grows with the stars (user: it shrank while the stars spread): each frame the light sits at the glow-weighted
  middle of the live stars and is as wide as their spread (RMS, back to real size through the proxy scale, min 3 blocks;
  the last size is kept while it fades out). Shader halo 2.5 x spread + 12 (was 3 x shape radius + 30). test31.
- Light limit 16 -> 32 (FireworkLights.MAX and 32 uniform pairs in the shader); 18_skyline lights 18 bursts at once
  (log 'FW-CINE LIGHT n bursts lit at once'). test32. Shadows judged not worth it (high, wide, faint sources).
- Trails and rockets light too: sparks a star makes while it ticks (vanilla trail copies; BuildSparkParticleMixin tick/<init>)
  and the streak tails drawn behind its stars count toward its burst; each rising rocket is a light of 15 stars at its
  head on its real path. Flash uses the opening star count. test33.
- Reflections: fireworks were never in the water (Photon reflects sky from the sky map, which has no particles or glow;
  only buildings were found by the reflection rays). specular_lighting.glsl fw_sky_reflection: a reflected ray that
  reaches sky takes the last frame (colortex5) at that sky point 800 blocks out when on screen and not behind
  anything, else the sky map plus the analytic glow seen from the water. Backup .before_fwlight. test33 (12, 14).
- Smoke (user: smoke and star glow, to look like the film): each burst leaves a gaussian smoke cloud at its real centre,
  0.63 x its stars' spread, then spreading 50 blocks^2/s, drifting on WIND (1.5, 0, 0.6) b/s, thinning over 40 s
  (-Pfwcine.smoke 1500). Each shot is seeded with smoke its shells left 12-42 s earlier (a show in progress). The
  renderer lights each cloud from the other bursts (its own glow is the halo) and passes up to 48 (fw_smoke_pos/col/ext);
  the shader integrates the gaussian exactly along each ray (erf), breaks it into wisps with 3D noise fixed to the cloud,
  hides what is behind (FW_SMOKE_EXTINCTION 1.5) and glows (FW_SMOKE_SCATTER 0.02, plus 2.2/1.8/1.5 x the sky behind
  for the city's light). Also in water reflections.
- Star glow: FW_SPARK_EMISSION 3.5 -> 8 (gbuffers_all_translucent, backup .before_starglow) and BLOOM_INTENSITY 2.00 in
  photon_v1.4_fw.txt (backup .before_starglow): Photon mixes 12% x intensity of a wide blur in. test37 (16, 19).
- Smoke jump (user: the wave's cloud jumped and grew at once): a burst did not light its own smoke, so its cloud stayed
  dark until a later burst nearby lit it, full size (plane at 3.83 s over the wave). Now its own light counts at 0.5
  (OWN_LIGHT; the halo is the rest) and the cloud keeps the widest spread its stars reached. -Pfwcine.smokelog=true logs
  each cloud per frame.
- Smoke variety (fixed per cloud from where and when it was made): spread rate 0.6-1.5x, life 0.7-1.4x, amount
  0.7-1.3x, wind 0.8-1.2x with a gust across +-0.5 b/s and a slight rise or sink, and drawn out along its drift
  (1 + 0.02-0.05 x age times longer; anisotropic gaussian, still integrated exactly, wisps stretched with it). test39.
- Smoke as a volume (user: the wave's cloud still grew; clouds too uniform and solid): each cloud was lit evenly (one
  colour from the renderer), so a new burst nearby lifted its faint edge into view at once, and its shape was a round
  gaussian with a flat noise pattern on it. Now the shader steps 12 times through each cloud a ray crosses: density is a
  warped outline filled with finer streaks and gaps (3D noise fixed to the cloud), lit point by point by every burst
  (a new burst lights the near side). Thins to nothing inside the step range (a cut showed as a hard circle).
  FW_SMOKE_SCATTER 0.012, EXTINCTION 0.8. Lights and clouds are copied into arrays and looped (unrolled per light and
  cloud, the shader never finished compiling). Render time unchanged. test43.
- Burst light rise (user: too sudden and glitchy; reference video of a real show: light builds over ~1.5-2 s, falls
  over ~2.5 s): the flash (1.5x, 0.1-block-narrow light) made a hot white ball for 4 frames before the stars showed.
  Flash off (-Pfwcine.flash), the stars' light rises over RISE 1.2 s (ease-out), light at least 8 blocks wide.
- Smoke by shell size (user): amount = (shell width / 225)^2, kept to 0.33-3 (round shells are 170-340 wide, shapes
  120-270; the burst log line now gives each shell's width and smoke), seeds too; -Pfwcine.smoke 1100. test45.
- Full reshoot film21: 08_aerial and 11_reach washed out. 11 (12 deg lens, 6 shells at one spot): the whole frame was
  inside a burst's glow, and seeded smoke stacked per shell. Glow + smoke light now ease off toward FW_GLOW_CAP 2 x the
  sky behind; shells at one spot share one seed. film22: 08 (camera flies through the show) still went orange/white/
  green; isolated by renders with surface light off and with smoke off: the camera sat inside lit smoke, plus bursts
  right over the city. Smoke and air glow now start FW_NEAR 60 blocks from the camera (smoke fades in over 40-120),
  burst light on surfaces eases off toward FW_LIGHT_CAP 0.6, air glow FW_SCATTER_I 0.000015 with halo 1.8 w + 10
  (lit smoke does most of it now). film23 = this: all 19 shots, no repeated frames, sent.
- Smoke by shell size, all the way down: the small figure shells (sun 49, butterfly 51, planet 33 blocks wide) sat in
  lit clouds 3-4x their size. The smoke floor of a third (7-15x their share) is gone (amount (width/225)^2, 0.01 to 3),
  and a cloud spreads at SMOKE_SPREAD x (width/225)^(4/3), 0.1 to 1.5 (Richardson: a small puff's eddies are small),
  the seeded earlier smoke too. Round shells about as before. test53, film24 = this: 19 shots, no repeated frames.
- User notes on film24, fixed for film25: (1) 01's cyan burst read as a puff of smoke: "dots" template brighter.
  (2) Only the hand-built middle of Rainbow Bridge was lit: `floodlight` dressing op lights the approaches and the
  anchorages, and repaints their stone bricks, cyan terracotta and light grey concrete white (all brown in lamplight).
  (3) 08's bull and koi moved clear of the Docomo tower, plus six shells in S06/S15/S19 clear of buildings.
  (4) The Azabudai tower by Tokyo Tower was lit all over: `dim` dressing op.
- Whole blocks of terrain missing past 32 chunks (most of the Skytree in 12, half the bridge in 10), different from
  run to run, chunks loaded and world files intact. Longer settling and a full Sodium rebuild did not help. With
  Sodium's per-frame buffer defragmentation off (SodiumArenaMixin, only past 32 chunks) both came out whole, first
  try. Cause inferred from that, not traced. Costs graphics memory: 15.7 of 16.3 GB seen while filming 12.
  film25 = this: all 19 shots, no repeated frames, sent.
- User notes on film25: (1) the Diet (15, at 1:27) unevenly lit: full-strength lights at random spots by its walls. The
  `wash` dressing op takes them away and lights every cell along the outside walls instead, evenly. Its ground floor is
  at y -69, not -60. (2) Sound: cine/sound.py, cut from two real display recordings (bigsoundbank.com 0831 and 2672, CC0, kept on D:, not in the repo); the game's own firework sounds, tried first, did not sound real. Also made on request: *_minecraft*.mp4, the game's sounds alone (`sound.py <frames> <wav> minecraft`, muxed by hand). Then: launches too loud (now 10 to 17 dB under their own explosion), and all too uniform: every shell now draws its own sound (KINDS in sound.py).
  In time with the picture on purpose, not delayed by distance. assemble.py only re-encodes shots with new frames.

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

- Loading wait before each shot (user: shorten it): it was a fixed 34 s at 32 chunks and 79 s further out, then a check.
  Now the path is toured only as far as the camera travels (a stop per 64 blocks) and filming starts once, for 3 s in
  a row, every chunk is in and built and Distant Horizons has nothing left to draw or build (its thread pools, read by
  reflection; its file pool always shows 1 task). The old rule still applies as the longest wait. Not filmed with yet.
- cine/preview.py: quick test videos for the user to comment on (I place, they tell me what to change). Checked against
  film25 frames of 16_tower: same framing; the star law as filmed is ln((n - 0.5 + 1/c) / (1.5 + 1/c)) / ln(1 + c ticks)
  (Cine.coast slows a star twice before its first move), so shapes stay ~20-30% smaller than make_wwy.grow assumes.
  Round shells burn out at 1.0 to 1.28 times their `life`.
- cine/song_cut.py (user: 90 s to "Fireworks Festival" from 1:04, scenes 04 on, synced; 05 starts on the drop): 142 BPM, drop 6.522 s in, quiet
  piano from 63.1 s. Song in D:/tokyo-mc-data/cinegame/music (not in the repo). Last scene: 2027 (shapes digit_*) round Tokyo Tower from
  the north, a view of its own filed under 16_tower; 15_diet's
  shells open the video in 04. Test video only: cine-out/tests/song_cut.mp4 (older tries: _v1 to _v4). Volley on the drop; coloured shells behind the 2027, all burnt out by 90 s.
- Vertical test (user: "how about a vertical video version"): cine/vertical.py song_cut.json song_cut_vertical.json, reframed, not cropped.
  Preview only so far: filming needs fwcine.width/height swapped, and render_all.sh / assemble.py still assume 1920x1080.
- PLAN (user, 2026-12-27): two videos. Vertical 9:16 = the 90 s song cut, approved as previewed (cine/song_vertical.json; preview in
  cine-out/tests/approved_vertical_90s.mp4). Wide 16:9 = the full 2:07 film on the beat too,
  ending with the song on 2027 (cine/song_full.py; song from 53.621 s, its last chord 175.37 s, inaudible from ~180 s); approved,
  saved as cine/song_wide.json; preview cine-out/tests/approved_wide_2m07.mp4), not to be rendered yet.
- FILMING the vertical one (user: "render just the vertical one now"), resumable, to cine-out/vertical1:
  SHOTS=cine/song_vertical.json SONG=D:/tokyo-mc-data/cinegame/music/fireworks_festival.mp3 SONG_FROM=64 sh cine/render_all.sh
  D:/tokyo-mc-data/cinegame/cine-out/vertical1 <gw.sh>. render_all.sh takes SHOTS, SONG, SONG_FROM and ONLY; "aspect" < 1 films 1080x1920.
- Found while filming it (user saw both): (1) 08's stadium seats popped in during its first 2 s, in film25 too: they are 490-580 blocks
  off, past the 512 of 32 chunks, where Distant Horizons draws a stadium with nothing under its roof. 08 now films at 48 chunks
  (rd_max, set in song_cut.py). Not the cause: Minecraft.smartCull and Sodium's ray test; with both off, Sodium's arena shuffling
  (SodiumArenaMixin) lost half the stadium. (2) Clouds green from the last scene's firework: lights and old smoke are now
  set at the start of the settle, not when filming starts. (3) A shape that hangs over 4.8 s now comes apart as fast as any
  other, as in the previews (the year was still half lit at the end). (4) particle_cap 700,000 in the song lists: the year passed 250,000.
- (5) 12's Skytree nearly all missing, traced this time (365 pieces with blocks, none built): its chunks were in, but Sodium builds what
  can be seen in waves for 10 s or more past 32 chunks and calls itself complete in between, so the shortened wait began filming
  too early. Filming now starts once the number of pieces drawn has not grown for 8 s (4 s at 32 chunks). Probably also what was
  behind the missing pieces blamed on SodiumArenaMixin (kept: not tested without it). (6) 16 films at 40 chunks: Tokyo Tower is 505 to 600 blocks off and
  swapped its distant model for the real one in mid-shot. The wide finale is set to 48 for the same reason, not filmed yet.
- 2027 in Minecraft's font (user's pick out of eight; cine-out/tests/fonts_2027.*), for both videos. In the vertical one the first 2 now
  bursts on the cut and the coloured shells wait (WAIT in song_cut.py) until the 7 has grown (user: they came too soon).
- 11's dark stars (seen since the first films) traced: the clouds' base is sea level 63 + 1200 / CLOUDS_SCALE 10 = 183, the camera stands
  at 182.5, so the top right shell burst behind a cloud about 190 blocks off and came out black. song_cut.py brings that scene's fireworks
  to half the distance at half the size (0.72 was not enough). Both song versions; wwy.json (the film itself) still has it.
- render_all.sh: a frame that Windows would not let go of (another program was reading it) stopped the 2x shrinking half way, and the
  video was not put together although it said ALL DONE. It now tries again for a while, and stops with FAILED if assembling fails.
- Vertical version filmed: cine-out/vertical1/video (12 scenes, 2160 frames, 90 s, no repeated frames). The wide one waits for the user.
- User on the vertical video: fireworks hidden by clouds or cut off, and cameras that hardly move. Refilmed whole (cine-out/vertical2):
  - Clouds: Photon draws them once more over anything see-through that is further off (c1_blend_layers.fsh), without the light the
    fireworks give them, so sparks behind one went black (08's dragon, 11). Never over particles now (the one see-through layer without
    refraction data; backup .before_sparks_over_clouds). The shader is not in this repo. Counts for the wide version too.
  - Cut off: vertical.py follows each firework's own growth for as long as it burns. Shapes stay whole in the picture; round shells may
    lose up to a third over the edge, and FILL adds big ones far behind that run well off it (with none past the edge the user found
    the sky empty). The aerial flight may set its fireworks further off.
  - The flight (08): shells beyond proxy_beyond (800) are drawn as nearer copies, which slid off the top as the camera flew; that shot
    now has 2600, and preview.py draws such copies too. Its shapes are sized from their real sparks (tilt included) and laid out from
    16 starting orders, so that they do not cover one another or the Docomo tower.
  - Filmed 2026-12-28 to cine-out/vertical2: 12 scenes, 2160 frames, 90.0 s, all "everything loaded", song within 5 ms, -16.0 dB mean.
  - Cameras: MOVES in vertical.py, gentle, only for the five that were next to still (04, 09, 10, 11, 13); 20 to 100 blocks, and on nine scenes,
    was too strong for the user. The wide version still has the small ones.

## Hole behind Tokyo Station, fireworks spread out, faster 2027 (2026-12-28)
- "Missing chunk" in 04: region r.0.-1 was hollow in the filming copy (0-byte region files when it was copied, which
  `cp -n` later skipped and the game filled with nothing). Copied it from the main save (old one and the Distant
  Horizons data: cinegame/backup-before-station-fix), cleared its scenery cache, rebuilt its preview tiles. Two
  skyscrapers stand there. About 650 more hollow regions are all on the outskirts; the nearest is 1.1 km from a camera
  (10, behind it), none in any picture.
- Cine now warns "shot X has a hole in the city" about loaded chunks without a block in them (render_all prints it):
  "everything loaded" is true of those too.
- vertical.py: fireworks that burn together push each other apart (PUSH, APART), the big edge shells (FILL) are placed
  along the edges in the same search, shapes keep 5% off the picture's rim, always whole. Takes about a minute.
- 2027 in the vertical: numerals 1.5 beats apart (2 before), coloured shells a beat sooner, spread over the whole sky and
  down both sides of the tower (YEAR_BEHIND). The wide version keeps its own timing.
- 04 filmed for real with this layout into cine-out/vertical3 (a full run into it films the rest). Preview of all of it:
  cine-out/tests/vertical_spread.mp4.
- User on that preview: from 0:40 on (08, second half) nothing in the middle of the sky. vertical.py now lays out what goes off after
  LATE (13 s) in a second round, with the earlier ones held: bare sky costs too (SPOTS, BARE; the middle most), two animals may not
  overlap even briefly, and seven more shells have their places round the middle (MORE). Preview: tests/vertical_center.mp4.

## Shapes made anew (2026-12-28)
- User: placement is good, dolphins a touch right, train a touch higher; owl, whale, goldfish, cat and daruma models should be better;
  then "improve all the other fireworks if they look weak". Close-ups of the real film showed why they did: pale colours bleached by the
  glow, holes for eyes that let the far side shine through, faces turned away, too coarse.
- The five are in shapes3d.py; 25 more in cine/figures.py (jellyfish, tiger, rat, rabbit, ox, horse, goat, monkey, dragon, koi, butterfly, crane, swan,
  dolphins, dragonfly, lotus, rose, galaxy, storm, diamond, earth, balloon, pagoda, Ferris wheel, shinkansen); planet has deeper colours.
  `python cine/shapes3d.py <name>` writes any of them. The wide version uses the same files, so its sizes and angles need the same
  fitting before it is filmed.
- What works in the film: black marks are black stars (INK), never gaps; base colours deep; heads turned to the viewer; "cells" in the shot
  list a little below the model's own grid (above it: gaps; far below: speckled, one star of many is kept per cell).
- The approved layout is NOT laid out anew (vertical.py would move everything). TOUCH in vertical.py holds the nudges and each new
  shape's size, spark and angles, applied once to the approved layout: `python cine/vertical.py --touch <in> <out>`. New shapes keep
  the place, time and on-screen area of the old ones.
- preview.py draws shapes' stars solid, as the game does. Cine's hole warning counts only chunks the camera can see (10_odaiba gave false alarms).
- Eyes: black sparks leave gaps, so the far side behind an eye is cleared (Frame.eyes, clear), or pupils film grey. No dark rims round them: the user saw glasses. Whites and bright colours are drawn darker than they should film (the glow lifts them; figures.deep drops the lightened side). Wings and other big surfaces need relief (separate feathers): one sheet reads as a board. Sparks 0.58 of a cell.
- Real test shots: cine-out/models2 (07, 10), models3 (13), models7 (05, 09), models4 (04, 08; before the smaller eyes, the new paws of mouse and rabbit, and the koi without black flecks). cine-out/vertical3's 04 is out of date: film into a new folder.
- Filmed whole 2026-12-28 to cine-out/vertical4 (12 scenes, 2160 frames, 90.0 s, everything loaded, no holes, -16.0 dB mean). 06 and 08 were filmed twice
  (first takes in vertical4/take1): faces of tiger, goat, horse and ox bleached, a hard tone line across the earth. The eyes of ox and horse still hardly show (about 210 px wide on screen).

## The wide version brought up to the vertical (2026-12-28)
- The 17 shapes only it has made anew in cine/figures_wide.py: star, heart, music notes, polyhedron (wireframe), paper plane, Mount Fuji, wave,
  bonsai, Skytree, snake, pig, rooster, dog, octopus, sea turtle, phoenix, peacock. `python cine/shapes3d.py <name>` writes them as the others.
- cine/wide.py lays its fireworks out: SHAPES has each shape's place, size, turn and cells (the flight's are found by search), FILL the big
  shells that run off the edges, SKY the towers. Cameras, timing and the ending from the finale's big burst on are untouched. Its input is
  the list from song_full.py (song_wide.json as of commit 44d9275), never its own output. It takes about 4 min, one scene by name less.
- Checked: every shape whole in the picture, none over another, by their sparks. Preview: cine-out/tests/wide_new_shapes_2m07.mp4.
- Not filmed: the 17 new models have only been seen in previews, not under the film's glow. Film a few of them first (18, 19).
- User on that preview: the finale's biggest burst changes colour very quickly and vanishes (all its sparks turned pink at once 1.6 s on, its
  trails ended 0.2 s later): gold to the end now, trails as long as it burns (BIG_BURST in wide.py). And a realistic peacock: its train is
  painted feather by feather (figures_wide.train) and drawn on its own grid (no "cells", no turn, no twinkle: each of them leaves
  fine detail ragged).
- 17, 18 and 19 filmed as a test and refilmed (cine-out/wide1, 2026-12-28; frames kept, so a full run with SHOTS=cine/song_wide.json skips them
  unless their .done files are removed). Changed after the first film: a dark edge round the peacock and behind its crown (it was lost in
  the fan's glow), its far shells kept to the sides (NOT_HERE), the pig's eyes, a deeper green snake, and the finale's five shells at
  5.04 s in the gaps between the shapes and behind them (FIVE; they burst on the turtle's face and the octopus's head).
- 19 crashed three times (VK semaphore timeout, VK_ERROR_DEVICE_LOST; 5 s a frame before that). Measured with Windows' "GPU Process Memory"
  counters, as nvidia-smi only ever shows the card full: the game asked for 17.1 GB of 16, 1.3 GB of it in main memory. Not the cause:
  the big burst's tails, or another game running beside it (it crashed without one). The distant city was: Distant Horizons'
  increaseQualityWhenZoomedIn 1.7 GB, horizontalQuality EXTREME instead of HIGH another 1.7. render_all.sh now sets both lower for
  supersampled shots and puts them back: 13.7 GB, 14.2 at most, the whole scene in 1.5 min. Also 43 chunks, 1.5 times the size instead of 2,
  "streak_gap" 1.7 (new, Cine.java). The scenes at 96 and 112 chunks may be over the card's memory too: measure if they crawl.
- After two such crashes Iris asks "Keep Vulkan / Switch to OpenGL" in a message box as the game starts, and the run hangs there without a
  window. Deleting iris_vkcrash in the run directory is the same as "Keep Vulkan".
- The finale's four shapes go out in launch order, a beat apart (FADE_FROM, FADE_OVER in wide.py). They were timed to start together, and
  Cine.java comes apart faster for a short life, so the last one up was the first gone. New key "dissolve_over" (seconds, 4.8 unless given)
  sets how long that takes; preview.py follows the same rule now. Previewed only: 19 in wide1 is filmed with the old fade, and its .done file
  is renamed, so the next run films it again.
- Filmed for real (2026-12-28): all 19 scenes, cine-out/wide2 (3042 frames, 1080p, none repeated, 27 min in all; the half-size pass before it,
  wide_draft, 34 min). Video with song and sounds, without the opening: cine-out/wide2/video/tokyo_fireworks.mp4. Known: the monkey in 08 is partly
  covered by two bursts at 17 s, and the camera flies through sparks at 13 s. The opening goes in front of it once the user has approved it.

## Wide version: the demo opening (2026-12-28, filmed for real)

- `showcase.py <out.bin>` turns all 66 shapes into builds (nearest block colour, any over 256 blocks shrunk to fit) on eight terraces in the bay,
  the fox alone in front; `showcase.json` says where each stands. Every empty cell touching a build holds a `light:11` block (GLOW), so the light is even.
  Only in the world copy `tokyo23-demo`; Cine's "blocks" dressing places the file once and leaves a note in the world folder.
- `song_demo.py <out.bin>` writes `song_demo.json` (00_demo as it is played, 34.8 s, filmed at 72 frames a second) and `song_demo_cut.json` (00_demo
  as cut, 13.96 s, and 00_fox, 9.7 s, aerial: film that one from here). The player clicks the front lower corner, flies past the fox and up
  to the back upper one, back to the pad, crafts and launches.
- Speed: real until 0.5 s after the first corner is broken, then bit by bit up to about 7 times as fast; real again from the moment the crafting table closes (`speed` in `play()`).
  `retime.py song_demo.json song_demo_cut.json <screenshots> <out>` makes the cut's frames with motion blur, 24 a second;
  `assemble.py --shots cine/song_demo_cut.json --music-from <s>` adds sound and song. The cut starts on a bar line (29.954 s of the song), the area
  is selected at 5.4 s, the rocket goes down at 42.90 s, the cut to the air is at 43.913 s, up to the first wide scene at 53.621 s.
  The launch pad, the camera of 00_fox and its fireworks are on the middle line of the fox and the stage (x 100.5). Every firework is clear of the builds.
- The first wide scene (01_asakusa) is filmed at half size only, to see the join: cine-out/wide_first; the join: cine-out/tests/wide_demo_test_v9.mp4 (the dark cut into it is approved).
- Sixth test: first corner clicked at 1.35 s while still gliding in, second flight close along the fox, 80 and 96 chunks of render distance (the back
  rows are up to about 1350 blocks away). `lights_test.json` = three short shots to compare the lighting of the builds: as is (14), none, dim (7), in between (11),
  white (Photon BLOCKLIGHT_G and _B = 1.00). Other lamps go in under the same name, showcase.bin, or the world is not put back. Result: tests/lighting_test.mp4; the user picks.
- Seventh test: lamps 11 and 6 with white light, at the user's wish. For this BLOCKLIGHT_B=1.00 and BLOCKLIGHT_G=1.00 must stand in shaderpacks/photon_v1.4_fw.txt while
  00_demo and 00_fox are filmed, and be taken out again after (the 19 wide scenes were filmed without). The whole city's lamps turn white with it.
- Dog and tiger: the cream belly was painted as a box that caught the legs; it is now the body's own colour. wide2 (08 tiger, 18 dog) and vertical4 (08 tiger) still show the old ones.
- Eighth test: the fox's cream is quartz and bone block (OWN in showcase.py; the nearest colour, birch planks, looked khaki in white light); no lamps round the two gold
  blocks, at the user's wish (they are nearly black then).
- Ninth test: the corners are ochre froglights now, put there by Demo.java only (showcase.bin keeps the two cells empty, so 00_fox shows none: film 00_demo first);
  0.8 s from the crafting table closing to the rocket going down.
- Filmed for real on the user's yes (2026-12-28): cine-out/opening (00_demo), openinga (00_fox), and 08 and 18 again with the new tiger and dog in cine-out/wide3.
  `whole.sh` puts the opening in front of the 19 scenes: cine-out/wide3/video, 2:30, from 29.954 s of the song (also _share and _phone). wide2 is the version without the opening.
- Old test runs deleted on the user's yes (2026-12-28), so paths to them in these notes lead nowhere. Left in cine-out: wide3, wide2, vertical4, opening, openinga,
  film25, modonly3, showcase.bin (00_demo and 00_fox need it).
- Vertical finale 2 s longer (2026-12-29): song_vertical.json's 16_tower runs 11.125 s, the camera going on at the same speed, fireworks as they were (gone 9.6 s in).
  cine-out/vertical5 = the whole video, 1:32, from 64 s of the song; tokyo_fireworks_nosong.mp4 there has the firework sounds only (2 dB up). vertical4 = the 90 s one.
- A shot list's "music_fade": [start, seconds] says when the song fades out (else its last 1.5 s). song_vertical.json: [89.1, 1.8], silent before the note at 90.99 s.
- Thumbnails: `thumbs.py` writes thumb_vertical.json and thumb_wide.json (2027 held at full size and brightness, bursts about 2 s old behind it); filmed in
  cine-out/thumb_vertical_f2 and thumb_wide_f2, frame 126 of each is cine-out/thumbnails/*.jpg and .png.
  With shaped fireworks beside the tower: thumb_vertical_shapes.json and thumb_wide_shapes.json, filmed in cine-out/thumb_*_shapes_f5 (frame 126 again). Shapes held
  this long and close add up to white, so `DIM` in thumbs.py turns the fox, koi, phoenix and dragon down. Shapes are see-through shells: `facing` leaves out
  the stars on the far side of those four (written to D:/tokyo-mc-data/cinegame/thumb_shapes), and paints over the koi's far eye, which looked round its head. The _small lists (smaller numbers, no shapes) were not wanted.
  If Gradle cannot find the Loom plugin (seen 12/29 with the network up), `./gradlew --offline` works from the cached copy.
- `player.py` plays the player: keys and mouse strokes like a person's, moved by creative mode's own flying and walking physics. `Demo.java`
  presses the same keys in the game, which moves the player itself (it stays within about 0.1 blocks of the plan, 0.7 at the start).
  Forward is steered with the mouse alone; the eyes stay on the way.
  A click out of arm's reach stops the script. Keys go by what they are bound to in options.txt (sneak is F there). Client and server wait for each other every tick, or crafting and the
  rocket show up seconds late.
- The two gold corner blocks are broken after they are selected, so the star is the fox alone (26,887 blocks); they are put back before each take.
- The rocket leaves the film's trail instead of the game's white stars (`RocketTrailMixin`, `Cine.demoTrail`).
- `sound.py`: `launches` (a rocket set off by hand) and `sounds` (game sounds, here the block breaks) in a shot.
- Not in the repo (.git/info/exclude): the skin (`textures/entity/player.png`) and the Windows arrow (`textures/gui/cursor_*.png`).
- Mod pages (2026-12-29), all private drafts: modrinth.com/mod/build-your-own-fireworks, CurseForge project 1918829 (no file yet: uploading one sends it to review),
  planetminecraft.com/mod/firework-wand. Texts, pictures and the jar are in release/ (built with the MIT license). Planet Minecraft takes ten pictures: no balloon
  and no film skyline there. `mod_only.json` with `-Pfwcine.modonly=true` and "sparks": "festival" films the mod-only pictures (cine-out/modonly4).
- Trail stars (diamond) now streak until they go out, like the film's shells (BuildSparkParticle). Filmed mod-only on default settings: two scattered balls peak at 13,233
  particles, the big pig at 13,867 (limit 16,384). Self test passed. The jar with it is on the Modrinth and Planet Minecraft drafts. Modrinth can't swap a version's main
  file: it takes a new version, and the old one is deleted. The note about the video's extra effects is out of the descriptions (user).
- The mod is called Build Your Own Fireworks (user, 2026-12-30): name in fabric.mod.json, docs, jar build-your-own-fireworks-1.0.0.jar and the three drafts. The id
  `fireworkwand`, the commands and the Firework Wand item keep their names. 2_select.jpg is now raw frame 1928 of cine-out/opening (the old one had motion blur).
