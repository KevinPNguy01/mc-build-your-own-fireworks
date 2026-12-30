# MODLOG: Build Your Own Fireworks (Fabric)

## Versions
- Minecraft 26.4 (unobfuscated, Mojang names), Fabric Loader 0.20.1, Fabric API 0.169.3+26.4, Loom 1.19-SNAPSHOT, Gradle 9.8.2, JDK 25.
- Decompiled MC sources (outside repo): ~/mc-26.4-src (from `./gradlew genSources`).

## Route
Fabric loader API + a few mixins. Mod needed on both server and client.

## Key vanilla facts (26.4)
- `FireworkExplosion` is a record (shape, colors, fadeColors, hasTrail, hasTwinkle). Can't extend it, so the build lives in a separate
  item component `fireworkwand:build_shape` on the star, and `fireworkwand:build_shapes` (explosion index -> shape) on the rocket.
- `FireworkRocketRecipe.assemble` copies each star's FIREWORK_EXPLOSION into `Fireworks`. Mixin at RETURN adds our rocket component.
- `FireworkStarFadeRecipe` uses `TransmuteRecipe.createWithOriginalComponents`, so fade dyes keep our component for free.
- Client explosion: `FireworkRocketEntity.handleEntityEvent(17)` -> `Level.createFireworks` -> `FireworkParticles.Starter`. We redirect
  that call, pass vanilla stars through and spawn our own starter for build stars.
- Particle groups cap at 16384 (random drop from 12288). Shapes subsample above a per-shape budget.
- Structure block outline = `Gizmos.cuboid(aabb, GizmoStyle.stroke(...), coloredCorner=true)`. Fabric `LevelRenderEvents.BEFORE_GIZMOS`
  runs inside the per-frame gizmo collector.
- `SpriteContents.originalImage` is private: accessor mixin for texture-average colours.
- Fabric `AttackBlockCallback` returning SUCCESS on the client sends START_DESTROY_BLOCK so the server callback fires too.

## Log
- 2026-12-10: project set up, design agreed with user (see README).
- 2026-12-10: in-game self test (`./gradlew runSelftest`, src/testmod) passes with 0 failures: command, surface/all capture
  (solid 5x5x5 cube: 125 all / 98 surface), vanilla fade recipe keeps the shape, trail+twinkle recipe, rocket recipe
  carries shapes by explosion index, mixed vanilla + build rocket, tooltips. Screenshots in run-selftest/screenshots.

## Gotchas found while testing
1. 26.4 rejects plain Brigadier `FloatArgumentType` (Fabric validates argument types are serializable). Use
   `net.minecraft.commands.arguments.FloatArgument`. Symptom: "Failed to load datapacks" when creating a world.
2. A fresh run dir opens the accessibility onboarding screen, not the title screen. Set `options.onboardAccessibility = false`.
3. Averaging all six faces makes grass olive (dirt sides win). Tinted quads are weighted 3x.
4. `Gui.overlay()` (not `Minecraft.getOverlay()`), `Gui.hud.toggle()` for F1, `gameRenderer.mainRenderTarget()` for screenshots,
   `Blocks.WOOL.pick(DyeColor)` / `Items.DYE.pick(DyeColor)` replace the per-colour constants.
- 2026-12-10: big-build / scale / animal pass (src/testmod TestScenes): pig (28x17x13) at auto/0.5/2, panda, fox,
  blue whale (56x16x29) at scale 1, castle (57x29x57, 9,585 surface blocks) at auto and true size, 160x90 pixel-art
  landscape (14,400 blocks, sampled to ~9,000 sparks) at 0.25, and a 110x30x110 solid block that is refused.
  0 failures, capture <= 29 ms, 60 FPS (the frame cap) with ~9,000 sparks.

5. Firework rockets have clientTrackingRange 4 (64 blocks). True-size builds need more: ChunkMapMixin gives rockets
   carrying build stars 10 chunks. Symptom before: rockets 70+ blocks away never exploded for the client.
6. Black blocks vanish against the night sky (the panda lost its legs). Sparks get a luma-weighted lift (+60 for black).
7. Vanilla caps FPS at 30 after 60 s without input (FramerateLimitTracker AFK). Automated tests must set
   inactivityFpsLimit = MINIMIZED, or late scenes look slow.
