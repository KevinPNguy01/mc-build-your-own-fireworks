# Changelog

## Unreleased

### Added

- **`/fireworkwand sparksize [vanilla|scaled]`**, a client command and setting (`config/fireworkwand-client.json`). `scaled` sizes sparks to the star's scale, as before, so any build reads as a solid shape.

### Changed

- **Vanilla-sized sparks by default.** Build sparks are now the size of vanilla firework sparks. Builds with more blocks look more detailed; small builds at large scales look sparser. Switch back with `/fireworkwand sparksize scaled`.
- **Vanilla spark motion.** Build sparks now move, fade and trail exactly like vanilla firework sparks: they slow down into the shape instead of stopping and holding it, sink slowly, and fade to half before disappearing (about 2.4–3 s). Each spark's starting speed is aimed so it comes to rest on its spot.

## 1.0.0 (2026-12-10)

First release, for Minecraft 26.4 with Fabric.

### Added

- **Firework Wand.** Left click sets corner 1, right click sets corner 2. While you hold it, the selection shows as a structure-block-style outline with orange and blue corner markers. Never breaks blocks. Crafted from 2 sticks, 2 gold ingots and a firework rocket; also in the Tools & Utilities creative tab.
- **`/fireworkstar [scale] [surface|all]`.** Packs the selected build into a Build Firework Star. Open to every player. The scale is optional (0.01–8, auto by default); `surface` (the default) keeps only visible blocks.
- **Shaped explosions.** Sparks burst out into the build's shape, hold it, then fall and fade. The shape turns to face each viewer, and each block uses the average colour of its textures as that player's resource pack shows them.
- **Effects.** Build stars work with vanilla fade colours and in mixed rockets. A new recipe adds trail (diamond) and twinkle (glowstone dust) to any firework star.
- **Tooltips** show the build's size and block count.

### Limits

- Selections up to 256 blocks on a side; up to 32,768 blocks per star.
- About 9,000 sparks per shape; bigger builds are sampled, with larger sparks.
- Rockets carrying build stars are visible from 160 blocks (vanilla fireworks: 64).

### Fixed during testing

- The `scale` argument used a number type Minecraft 26.4 rejects, which stopped worlds from loading.
- Grass blocks came out olive instead of green.
- Rockets more than 64 blocks away never exploded for the viewer.
- Black blocks were invisible against the night sky.
