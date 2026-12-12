# Firework Wand

A Fabric mod for Minecraft 26.4 that turns anything you build into a firework.

1. Craft a **Firework Wand**.
2. **Left click** a block to set corner 1, **right click** a block to set corner 2. While you hold the wand, the selection shows as an outlined box, like a structure block.
3. Run **`/fireworkstar`**. You get a **Build Firework Star** with the build stored in it.
4. Craft it into a rocket the usual way (paper + gunpowder + stars). When the rocket goes off, the sparks fly out into the shape of your build, in its colours, then sink and fade like any other firework.

## Command

```
/fireworkstar [scale] [surface|all]
```

| Argument | Default | Meaning |
|---|---|---|
| `scale` | auto | Sky blocks per build block, 0.01 to 8. Without it, the build is fitted to about 14 blocks across, roughly a vanilla large-ball burst. |
| `surface` / `all` | `surface` | `surface` keeps only the blocks you can see from outside, which uses far fewer sparks. `all` keeps hidden interior blocks too. |

The command uses the wand in your hand, or the first one in your inventory. Anyone can run it; it doesn't need cheats.

Limits: each side of the selection can be up to 256 blocks, and a star holds up to 32,768 blocks (about 160 KB of item data). Air, barriers, light blocks and structure voids are skipped; fluids are included.

## How the shape looks

- **Facing:** the side of the build you were facing when you ran the command is the front. When the rocket explodes, the shape turns so every player sees the front, like pixel art in the sky.
- **Colours:** each block becomes a spark in the average colour of its texture, including grass and leaf tints, as your own resource pack shows it.
- **Dark blocks:** very dark colours (black wool, coal, deepslate) are lifted to a dark grey, because fireworks glow and pure black would vanish against the night sky.
- **Spark size:** sparks are vanilla-sized by default, so builds with more blocks look more detailed. `/fireworkwand sparksize scaled` sizes them to the star's scale instead, so any build reads as a solid shape; `/fireworkwand sparksize vanilla` switches back. It's a setting of your own game, saved in `config/fireworkwand-client.json`.
- **Big builds:** a single shape spawns at most about 9,000 sparks (Minecraft has a particle cap). Bigger builds show a random sample; with scaled sparks, the sparks get bigger so the shape still reads as solid.
- **Viewing distance:** vanilla only shows fireworks within 64 blocks. Rockets carrying build stars are visible from 160 blocks (or the server's view distance, if lower), so you can stand back far enough to see a big build at true size.

## Effects

Build stars work with every vanilla effect:

| Effect | How to add it |
|---|---|
| Fade colour | Build star + dyes, the vanilla recipe. Sparks start in the build's colours and fade to the dye colour. |
| Trail | Build star + diamond (new recipe, works on any firework star). |
| Twinkle | Build star + glowstone dust (new recipe, works on any firework star). |
| Several stars in one rocket | Mix build stars and vanilla stars freely; each one goes off in order, as in vanilla. |

## Recipes

Firework Wand (shaped):

| | | |
|---|---|---|
| | Gold ingot | Firework rocket |
| | Stick | Gold ingot |
| Stick | | |

The wand is also in the Tools & Utilities creative tab.

## Install

Needs Fabric Loader 0.20.1+ and Fabric API, on **both the server and every client** (the shape is drawn on the client, and the server stores it in the star).

Build the jar with `./gradlew build`; it ends up in `build/libs/fireworkwand-1.0.0.jar`.

## Development

| Command | What it does |
|---|---|
| `./gradlew runClient` | Dev client with the mod. |
| `./gradlew runSelftest` | Dev-only end-to-end test: makes a flat world, builds test structures, selects them, runs `/fireworkstar`, crafts real rockets through the recipe manager, launches them and saves screenshots to `run-selftest/screenshots/`. Results are in `run-selftest/logs/latest.log` (search for `FW-SELFTEST`). The test code lives in `src/testmod` and is not part of the mod jar. |

## How it works

- The star keeps vanilla's `firework_explosion` component (so all vanilla recipes accept it) plus a `fireworkwand:build_shape` component: a block-state palette and 5 bytes per block.
- The rocket recipe is patched to copy each build star's shape onto the rocket as `fireworkwand:build_shapes`, keyed by explosion index.
- On the client, the rocket's explosion is split: vanilla stars go to vanilla's particle starter, build stars go to ours.

## Documentation

| Document | For | Covers |
|---|---|---|
| [User guide](docs/USER_GUIDE.md) | Players and server owners | Install, the wand, the command, effects, scales, limits, multiplayer, troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Developers | How every part works, mixins, tuning constants, design decisions, Minecraft 26.4 API notes |
| [Data format](docs/DATA_FORMAT.md) | Developers, data-pack makers | The three item components, byte layout, limits, an example star |
| [Testing](docs/TESTING.md) | Developers | The in-game self test, what it checks, latest results, adding scenarios |
| [Changelog](CHANGELOG.md) | Everyone | What changed in each version |
| [Dev log](MODLOG.md) | Developers | Working notes and gotchas from building the mod |

## License

[CC0 1.0](LICENSE).

Built with AI assistance (Claude).
