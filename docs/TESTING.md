# Build Your Own Fireworks: testing

The mod is tested end to end inside a real Minecraft client by a small dev-only test mod in `src/testmod`. It doesn't touch your mouse or keyboard: it drives the game from code, checks results, and saves screenshots.

## Running it

```
./gradlew runSelftest
```

A Minecraft window opens, runs for about three minutes and closes itself.

| Output | Where |
|---|---|
| Pass/fail lines | `run-selftest/logs/latest.log`, lines tagged `FW-SELFTEST` |
| Summary | The last tagged line: `SELFTEST DONE failures=N` |
| Screenshots | `run-selftest/screenshots/fw_<scenario>_<tick>.png` |
| Test world | `run-selftest/saves/fwselftest` (deleted and created fresh on every run) |

`run-selftest/` is git-ignored. The test mod is only on the `runSelftest` classpath and never goes into the mod jar.

## How it works

`SelfTest` is a client entry point that only does anything when the JVM flag `-Dfireworkwand.selftest=true` is set (the Gradle run config sets it). It runs a state machine on the client tick:

1. **Start.** Skips the accessibility onboarding screen, then opens the test world or creates it: a flat creative world with commands enabled.
2. **Setup.** Sets midnight and clear weather, puts the player at the origin facing north, builds a pixel heart and a small house, and gives the player a wand with the heart selected.
3. **Selection screenshot** (`fw_01_selection`): the outline around the heart with the HUD visible.
4. **Checks and launches.** On the server thread, runs the real `/fireworkstar` command as the player, takes the star from the inventory, checks its data, crafts real rockets through the server's recipe manager, and launches them.
5. **Follow each rocket.** Keeps the camera on the rocket, hides the HUD, and takes screenshots every 6 ticks from tick 30 to 78 after launch, then every 12 ticks to 138 (the show style holds and thins out over about 5 seconds), logging the particle count and FPS with each. After 150 ticks the next scenario starts.
6. **Finish.** Logs the summary and closes the game.

The harness also turns off what would get in the way: pausing when the window loses focus, vanilla's 30 FPS cap after a minute without input (which would make later scenes look slow), V-Sync and the frame cap (so the logged FPS shows what the fireworks cost).

It has a 7.5-minute safety timeout (9,000 ticks): if a step never finishes, it logs a failure and closes the game instead of hanging.

## What it checks

### Core

| Check | What it proves |
|---|---|
| heart star has build shape | The command makes a build star |
| heart voxel count 91 | Every block of the pixel heart was captured |
| heart is 13 wide, 11 tall, 1 deep | Viewer-space rotation and size are right |
| house star exists | `/fireworkstar 1 all` works |
| hollow house: surface keeps all blocks | One-block walls are all visible, so `surface` and `all` agree (139 blocks) |
| solid cube: all=125 | `all` keeps every block of a solid 5×5×5 cube |
| solid cube: surface=98 | `surface` drops the 27 hidden blocks |
| fade recipe keeps build shape | Vanilla's star + dye recipe keeps the build and adds fade colours |
| effects recipe adds trail + twinkle and keeps shape | Star + diamond + glowstone dust works |
| rocket A carries the heart | The rocket recipe copies the build onto the rocket |
| rocket B: explosion 0 vanilla, 1 house | Mixed rockets keep the right explosion indices |
| spark size set to vanilla / scaled by client command | `/fireworkwand sparksize` is registered and changes the setting. The run starts on `vanilla` and ends on it, so the run directory is left on the default. |
| far burst (400 blocks) reached the client | A build burst well past the rocket's tracking range still reaches the player through `BuildBurstPayload` |

It also logs the tooltips of a star, a star with effects and a mixed rocket.

### Builds, scales and animals

`TestScenes` builds procedural test pieces in the flat world, south of the player. Animals face east, so a player looking north sees them side-on.

| Scenario | Build | Size | Command | Viewed from | Notes |
|---|---|---|---|---|---|
| `02_heart` | Pixel heart, yellow fade | 13×11×1 | `/fireworkstar` | 30 blocks | |
| `03_heart_trail` | Pixel heart, trail | 13×11×1 | `/fireworkstar` | 30 | |
| `04_house_mixed` | House + a vanilla small ball, trail + twinkle | 7×7×7 | `/fireworkstar 1` | 30 | Mixed rocket |
| `10_pig_auto` | Pig | 28×17×13 | `/fireworkstar` | 35 | Auto picks 0.5 |
| `11_pig_scale0.5` | Pig | 28×17×13 | `/fireworkstar 0.5` | 25 | |
| `12_pig_scale2` | Pig | 28×17×13 | `/fireworkstar 2` | 60 | |
| `13_panda_trail` | Panda, trail | 26×18×15 | `/fireworkstar` | 35 | Black parts |
| `13b_panda_plain` | Panda | 26×18×15 | `/fireworkstar` | 35 | Black parts |
| `14_fox_twinkle` | Fox, twinkle | 31×15×7 | `/fireworkstar` | 35 | |
| `15_whale_scale1` | Blue whale | 56×16×29 | `/fireworkstar 1` | 70 | Past vanilla's 64-block range |
| `16_castle_auto` | Castle | 57×29×57 | `/fireworkstar` | 35 | 9,585 blocks: sampled |
| `17_castle_truesize` | Castle | 57×29×57 | `/fireworkstar 1` | 85 | Past vanilla's range |
| `18_landscape_scale0.25` | Pixel-art sunset | 160×90×1 | `/fireworkstar 0.25` | 45 | 14,400 blocks: sampled |
| `20_pig_auto_scaled` | Pig | 28×17×13 | `/fireworkstar` | 35 | Scaled sparks |
| `21_panda_trail_scaled` | Panda, trail | 26×18×15 | `/fireworkstar` | 35 | Scaled sparks |
| `22_castle_auto_scaled` | Castle | 57×29×57 | `/fireworkstar` | 35 | Scaled sparks, sampled |
| `23_castle_classic` | Castle | 57×29×57 | `/fireworkstar` | 35 | `/fireworkwand style classic`: vanilla motion |
| `24_landscape_festival` | Pixel-art sunset | 160×90×1 | `/fireworkstar 0.25` | 45 | `/fireworkwand sparks festival`: every block, past vanilla's particle limit |
| `25_whale_vivid` | Whale | | `/fireworkstar 1` | 70 | `/fireworkwand colors vivid` |
| `30_castle_far` | Castle | 57×29×57 | `/fireworkstar 3` | 400 | Past the 160-block tracking range: the burst must arrive by the server's build-burst message. The launch chunk is forceloaded so the rocket flies. Checks that build sparks were made. |
| (no launch) | Solid stone | 110×30×110 | `/fireworkstar` | | Must be refused |

Scenarios up to 18 and from 23 use vanilla-sized sparks (the default). All but 23 use the show style (the default). Each settings scenario changes the setting with the client command and changes it back afterwards. Each scenario checks that the star was made and that the rocket carries the build.

## Latest results

All checks passed (`failures=0`) on Minecraft 26.4, Fabric Loader 0.20.1, Fabric API 0.169.3+26.4, Java 25, Windows 10.

| Scenario | Blocks | Capture | Peak sparks (with tails and streaks) | Lowest FPS |
|---|---|---|---|---|
| Pig (any scale) | 779 | 0–3 ms | about 2,200 | 1,520 |
| Panda, plain / trail | 927 | 1–2 ms | 2,762 / 8,076 | 1,790 / 870 |
| Fox, twinkle | 496 | 1 ms | 1,512 | 1,830 |
| Whale | 1,757 | 1–5 ms | 4,800 | 1,290 |
| Castle, show | 9,585 | 3–7 ms | 11,900 | 610 |
| Castle, classic | 9,585 | | 9,004 | 790 |
| Castle, 400 blocks away | 9,585 | 3 ms | 12,100 | 540 |
| Landscape, normal / festival | 14,400 | 1–2 ms | 11,600 / 26,700 | 550 / 313 |
| 110×30×110 solid | (refused) | 29 ms | | |

FPS is uncapped (V-Sync off) and is Minecraft's once-a-second average, so it lags the screenshot a little. These numbers are from a fast desktop; slower computers have less headroom, especially with festival sparks.

## Bugs the tests caught

| Bug | Symptom | Fix |
|---|---|---|
| Wrong argument type for `scale` | Worlds failed to load ("Failed to load datapacks") | Use Minecraft's `FloatArgument` |
| Grass came out olive | Dirt sides outweighed the green top | Tinted faces count three times |
| Fireworks past 64 blocks never exploded | Whale and true-size castle showed 0 particles | Build rockets are tracked from 10 chunks |
| Black blocks invisible at night | The panda lost its legs, shoulders and ears | Dark colours are lifted to a dark grey |

## Not covered

- Real mouse clicks with the wand (the test writes the selection to the wand directly).
- A dedicated server with separate clients, and more than one player.
- Rockets fired from crossbows, dispensers or by hand (the test spawns rocket entities).
- Two or more huge shapes exploding at the same moment, which can hit Minecraft's particle cap.
- Resource packs, and blocks from other mods.
- Daylight.

## Adding a scenario

1. Add a builder to `TestScenes` that writes blocks through a `Sculptor` and returns `sc.box()`. `Sculptor` has `set`, `box` and `ellipsoid` (with an optional `Paint` callback for patterns such as a white belly).
2. Give it a key and a spot in `SelfTest.build`. Keep it south of the origin so it doesn't block the view north.
3. Queue it in `SelfTest.queueScenarios`:

   ```java
   scenario(mc, "19_my_build", "mykey", "0.5 all", 40, /* trail */ false, /* twinkle */ true);
   ```

   The arguments are the screenshot name, the build key, the command arguments, the rocket's distance north of the player, and whether to add trail and twinkle.
4. Run `./gradlew runSelftest` and look at `run-selftest/screenshots/fw_19_my_build_*.png`.

Distance guide: the camera sees about 1.4 × distance blocks top to bottom, so keep the distance above about 1.5 × the shape's size in the sky. Beyond 160 blocks the rocket isn't sent to the client.
