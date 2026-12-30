# Build Your Own Fireworks: user guide

Build Your Own Fireworks turns anything you build into a firework. You select a build with the wand, run one command to pack it into a firework star, and craft the star into a rocket. When the rocket goes off, the sparks coast out into the shape of your build, in its colours, hold it for a few seconds, then thin out like a display shell.

- [Install](#install)
- [Quick start](#quick-start)
- [The Firework Wand](#the-firework-wand)
- [The `/fireworkstar` command](#the-fireworkstar-command)
- [Crafting rockets and adding effects](#crafting-rockets-and-adding-effects)
- [How the explosion looks](#how-the-explosion-looks)
- [Choosing a scale](#choosing-a-scale)
- [Limits](#limits)
- [Multiplayer](#multiplayer)
- [Troubleshooting](#troubleshooting)

## Install

| You need | Version |
|---|---|
| Minecraft Java Edition | 26.4 |
| Fabric Loader | 0.20.1 or newer |
| Fabric API | 0.169.3+26.4 or newer for 26.4 |
| Java | 25 |

Put `build-your-own-fireworks-1.0.0.jar` and Fabric API in the `mods` folder. In multiplayer, the **server and every player** need the mod (see [Multiplayer](#multiplayer)).

To build the jar yourself, run `./gradlew build` in the project folder; the jar ends up in `build/libs/`.

## Quick start

1. Craft a Firework Wand (or take one from the Tools & Utilities creative tab).
2. Build something. A flat wall of coloured wool makes great pixel art; 3D builds work too.
3. Stand in front of the build, facing it.
4. **Left click** one corner block, then **right click** the opposite corner block.
5. Run `/fireworkstar`. A **Build Firework Star** appears in your inventory.
6. Craft a rocket: paper + 1 to 3 gunpowder + the star (add more stars if you like).
7. Launch it, ideally at night.

## The Firework Wand

### Recipe

Shaped, in a crafting table:

| | | |
|---|---|---|
| | Gold ingot | Firework rocket |
| | Stick | Gold ingot |
| Stick | | |

### Selecting a build

| Action | Result |
|---|---|
| Left click a block | Sets **corner 1** (orange marker) |
| Right click a block | Sets **corner 2** (blue marker) |

The action bar shows each corner's coordinates and, once both are set, the size of the selection (for example `(13×11×1)`).

While you hold a wand in either hand, the selection shows as a light outline around the whole box, the same style as a structure block, with the two corners marked in orange and blue.

Things worth knowing:

- The wand never breaks blocks, in survival or creative.
- The selection is stored **on the wand item**. Two wands can hold two different selections, and a selection survives logging out.
- Both corners must be in the same dimension.
- Clicking only selects; the blocks are read when you run the command, so you can still change the build after selecting it.

## The `/fireworkstar` command

```
/fireworkstar [scale] [surface|all]
```

Every player can run it; it doesn't need operator permission or cheats. It uses the wand in your main hand, then your off hand, then the first wand in your inventory.

| Argument | Default | Meaning |
|---|---|---|
| `scale` | auto | How many blocks in the sky each block of the build becomes, from `0.01` to `8`. Leave it out to fit the build's longest side to about 14 blocks, roughly the size of a vanilla large-ball burst. |
| `surface` | yes | Keep only blocks you can see from outside the build. |
| `all` | | Keep every block, including ones hidden inside. |

Examples:

| Command | Result |
|---|---|
| `/fireworkstar` | Auto size, visible blocks only |
| `/fireworkstar 1` | True size: a 40-block build is 40 blocks across in the sky |
| `/fireworkstar 0.25 all` | A quarter of the size, interior blocks included |
| `/fireworkstar all` | Auto size, interior blocks included |

On success, chat shows the star's size, block count, scale and mode, for example `Made a Build Firework Star: Build Shape (13×11×1, 91 blocks), scale 1.08, surface blocks.`

### Which side is the front

The side of the build that faced you **when you ran the command** becomes the front of the firework. Only your horizontal facing counts (north, south, east or west), not where you stand or whether you look up or down. Face the side you want people to see, then run the command.

### What counts as a block

| Included | Skipped |
|---|---|
| Every visible block, including glass, leaves, slabs, stairs and plants | Air |
| Water and lava | Barriers, light blocks, structure voids (blocks that render nothing) |

In `surface` mode, a block counts as hidden only if all six of its neighbours are full, opaque blocks inside the selection. Glass, leaves and other see-through blocks don't hide what's behind them, and blocks on the edge of the selection always count as visible.

`surface` and `all` give the same result for hollow builds (a house with one-block walls, a pixel-art wall). `all` only matters for solid builds, and it uses many more sparks: a solid 5×5×5 cube has 125 blocks, 98 of them on the surface.

## Crafting rockets and adding effects

A Build Firework Star is a normal firework star with the build stored in it, so it works in all the usual recipes.

| You want | Recipe |
|---|---|
| A rocket | Paper + 1 to 3 gunpowder + up to 7 stars (vanilla recipe). More gunpowder flies higher. |
| Fade colour | Build star + one or more dyes (vanilla recipe). The sparks start in the build's colours and drift to the dye colours as they fall. |
| Trail | Build star + diamond (added by this mod). |
| Twinkle | Build star + glowstone dust (added by this mod). |
| Trail and twinkle | Build star + diamond + glowstone dust, in one go or one after the other. |

The trail and twinkle recipe works on **any** firework star, not only build stars; vanilla only lets you add those effects when you first make a star. It only matches when it adds something new, so a star that already has a trail won't take another diamond.

You can mix build stars and vanilla stars in one rocket. They go off one after another, two ticks apart, in the order vanilla uses for its own stars.

### Tooltips

A Build Firework Star shows the build's size and block count instead of a shape name:

```
Build Firework Star
Build Shape (7×7×7, 139 blocks)
Colors from the build
Trail
Twinkle
```

A rocket lists each star: build stars by their build, vanilla stars by their shape.

## How the explosion looks

By default (the **show** style) the sparks move like the stars of a display shell:

| Time | What happens |
|---|---|
| 0 to about 1.5 s | Every star is thrown out from the centre and coasts: air drag slows it hard at first, then it drifts the last bit to its place. |
| About 1.5 to 3.5 s | The shape holds, still and sharp; with a fade colour, the stars change colour. |
| About 3.5 to 5.5 s | The stars go out one by one, each leaving a short tail, so the shape thins out in place. |

Far sparks are never drawn smaller than about 2 pixels, so a distant shape doesn't break up into nothing.

The **classic** style moves the sparks exactly like vanilla firework sparks, just aimed so each comes to rest at its place: the shape is sharp after about a second, then sinks slowly while the sparks fade, and is gone after 2.4 to 3 seconds.

| Command | Effect |
|---|---|
| `/fireworkwand style` | Shows the current style |
| `/fireworkwand style show` | Coast, hold, thin out (the default) |
| `/fireworkwand style classic` | Vanilla firework motion |

- **Facing each viewer:** the shape turns around the vertical axis so every player sees its front, wherever they stand. Each player's game works this out from where their camera is when the rocket explodes.
- **Colours:** each block becomes a spark in the average colour of its textures, as **your** resource pack draws them. Grass, leaves and other tinted blocks use their tint, and the tinted faces count extra, so a grass block reads as green rather than dirt brown.
- **Dark blocks:** fireworks glow, and pure black would be invisible against the night sky. Very dark colours (black wool, coal, deepslate) are lifted to a visible dark grey; bright and mid colours stay as they are.
- **Trail:** in the show style, stars streak until they go out. In the classic style, sparks leave short glowing trails during the first half of their life, as in vanilla. Very large builds get fewer trails per block, so the total stays reasonable.
- **Twinkle:** after the first third of their life, sparks blink on and off, and the rocket plays the twinkle sound, as in vanilla.
- **Sound:** build stars use the large-blast sound.

### Spark size

By default every spark is the same size as a normal vanilla firework spark, so a build firework looks like it's made of real firework sparks. The more blocks a build has, the more detailed it looks. A small build blown up to a large scale has gaps between its sparks and is harder to recognise.

If you'd rather see builds as solid shapes, switch to **scaled** sparks. Each spark is then sized to the gap between blocks, so the build reads as solid at any scale, and very large builds that are sampled get bigger sparks to fill the gaps.

| Command | Effect |
|---|---|
| `/fireworkwand sparksize` | Shows the current setting |
| `/fireworkwand sparksize vanilla` | Vanilla-sized sparks (the default) |
| `/fireworkwand sparksize scaled` | Sparks sized to the star's scale |

### Colours

| Command | Effect |
|---|---|
| `/fireworkwand colors block` | Each block's average colour (the default) |
| `/fireworkwand colors vivid` | The same colours, purer and brighter, like burning stars. Greys stay grey. |

### Spark count

| Command | Effect |
|---|---|
| `/fireworkwand sparks normal` | Up to about 9,000 sparks per shape (the default) |
| `/fireworkwand sparks festival` | Every block of a build, up to 32,768 sparks per shape, and up to 120,000 build sparks at once |

Minecraft itself can only show 16,384 particles of this kind at once, and every spark costs some frame time. **Festival** lets build sparks go past that limit. On a fast computer a 14,400-spark shape (with its tails, about 27,000 sparks at the peak) still ran at over 300 FPS, but a slower computer or several huge shapes at once can drop your frame rate a lot.

All of these are settings of **your** game, not the server's: they're saved in `config/fireworkwand-client.json`, work on any server, and only change what you see. Other players keep their own settings.

## Choosing a scale

From the in-game tests (see [TESTING.md](TESTING.md)):

| Build | Size | Good scales |
|---|---|---|
| Pixel heart | 13×11×1 | Auto (1.08) |
| Pig sculpture | 28×17×13 | Auto (0.5), or 2 for a pig that fills the sky |
| Blue whale | 56×16×29 | 1 (true size), watched from about 70 blocks |
| Castle | 57×29×57 | Auto (0.25) for a normal burst, 1 for a castle 57 blocks wide, watched from about 85 blocks |
| Pixel-art landscape | 160×90×1 | 0.25 |

Rules of thumb:

- **Auto** suits most builds and matches the size of vanilla fireworks.
- **True size (`1`)** is impressive for big builds, but stand far enough back to see the whole thing: about 1.5 times the build's width.
- Below about `0.3`, single blocks blur together, so very detailed small builds lose detail.
- With vanilla-sized sparks (the default), large scales spread the sparks out. Big builds stay recognisable at true size because they have many blocks; a small build at a large scale turns into a sparse dot pattern. Use [scaled sparks](#spark-size) if you want it to look solid.

## Limits

| Limit | Value | What happens past it |
|---|---|---|
| Selection size | 256 blocks on each side | The command refuses and tells you the size. |
| Blocks in one star | 32,768 (about 160 KB of item data) | The command refuses and suggests `surface` or a smaller area. A solid 110×30×110 block is too big even in `surface` mode. |
| Sparks shown per shape | about 9,000 (32,768 with [festival sparks](#spark-count)) | Bigger builds show a random sample of their blocks. With scaled sparks, the sparks get bigger so the shape still looks solid. |
| Viewing distance | 512 blocks | The server sends each build burst to every player within 512 blocks. You see the rocket rise only within 160 blocks (or the server's view distance, if smaller). Vanilla fireworks are only visible within 64 blocks. |
| Loaded area | The whole selection must be loaded | Move closer and run the command again. |

Minecraft can only show 16,384 particles of this kind at once. Several huge shapes exploding together, or a huge shape with a trail, can hit that cap; Minecraft then drops some new sparks at random. [Festival sparks](#spark-count) raise the cap for build sparks.

A burst further away than about 70% of your render distance is drawn nearer and smaller, so it looks the same size and isn't hidden by distance fog. It can then show in front of buildings that should hide it.

A rocket only flies while its chunk is loaded, so someone (or a forceloaded chunk) has to be near the launch site.

## Multiplayer

- The mod must be on the **server and every player's game**. The server reads the build and stores it in the star; each player's game draws the explosion.
- Colours come from each player's own resource pack, so two players with different packs see slightly different colours.
- Every player sees the build's front, because each game turns the shape toward its own camera.
- Stars and rockets are ordinary items with extra data, so they can be stored in chests and traded. Rockets fired from dispensers and crossbows use the same rocket entity, so they should explode the same way, though only rockets spawned directly have been tested so far.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Select a build first" | Set both corners with the wand: left click one, right click the other. |
| "Hold a Firework Wand" | Hold the wand or carry one in your inventory. |
| "Your selection is in another dimension" | Go to the dimension where you made the selection, or select again. |
| "Part of the selection isn't loaded" | Move closer to the build. |
| "The build shows N blocks; a star holds at most 32768" | Select a smaller area, use a smaller part of the build, or make several stars. |
| The shape is mirrored or shows its back | Run the command again while facing the side you want as the front. |
| Black parts look grey | That's on purpose, so they stay visible at night. |
| The explosion doesn't appear | Get within 512 blocks of the rocket. The launch site must be loaded, by a player near it or a forceloaded chunk. In daylight, fireworks are much harder to see. |
