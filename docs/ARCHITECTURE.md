# Build Your Own Fireworks: architecture

How the mod is put together, for anyone changing or porting it. For the stored data, see [DATA_FORMAT.md](DATA_FORMAT.md); for the test harness, see [TESTING.md](TESTING.md).

- [Versions and build](#versions-and-build)
- [The big picture](#the-big-picture)
- [Source layout](#source-layout)
- [Registered content](#registered-content)
- [Server side](#server-side)
- [Client side](#client-side)
- [Mixins](#mixins)
- [Tuning constants](#tuning-constants)
- [Design decisions](#design-decisions)
- [Minecraft 26.4 API notes](#minecraft-264-api-notes)

## Versions and build

| Piece | Version |
|---|---|
| Minecraft | 26.4 (unobfuscated: Mojang's own class and method names, no mappings) |
| Fabric Loader | 0.20.1 |
| Fabric API | 0.169.3+26.4 |
| Fabric Loom | 1.19-SNAPSHOT |
| Gradle | 9.8.2 (wrapper) |
| Java | 25 |

The project uses Loom's split source sets: `src/main` (both sides), `src/client` (client only) and `src/testmod` (dev-only test mod, never in the jar).

| Gradle task | Purpose |
|---|---|
| `build` | Builds `build/libs/fireworkwand-<version>.jar` |
| `runClient` | Dev client with the mod |
| `runServer` | Dev dedicated server |
| `runSelftest` | Dev client with the mod and the self-test mod; see [TESTING.md](TESTING.md) |
| `genSources` | Decompiles Minecraft so you can read it (sources land in `.gradle/loom-cache`) |

## The big picture

```mermaid
flowchart TD
    A[Left / right click with wand] -->|AttackBlockCallback / useOn| B[WandSelection component on the wand]
    B -->|client reads it every frame| C[Selection outline via Gizmos]
    B --> D[/fireworkstar command]
    D --> E[BuildCapture reads the blocks]
    E --> F[Firework star: vanilla firework_explosion + fireworkwand:build_shape]
    F -->|vanilla fade recipe / our trail+twinkle recipe| F
    F -->|vanilla rocket recipe + FireworkRocketRecipeMixin| G[Rocket: vanilla fireworks + fireworkwand:build_shapes]
    G -->|launch| H[FireworkRocketEntity, tracked from 10 chunks via ChunkMapMixin]
    H -->|entity event 17 on tracking clients| I[client FireworkRocketEntityMixin keeps only vanilla stars]
    I --> J[vanilla FireworkParticles.Starter]
    H -->|explode: server FireworkRocketEntityMixin| P[BuildBurstPayload to every player within 512 blocks]
    P --> K[BuildFireworkStarter]
    K --> L[BuildSparkParticle per block, coloured by BlockColorSampler]
```

The central idea: a build star is still a **vanilla** firework star. It keeps a normal `minecraft:firework_explosion` component, so every vanilla recipe, tooltip and item tint keeps working. The build itself rides along in an extra component, and only three places need to know about it: the rocket recipe (to carry it over), the server's rocket explosion (to send it to everyone in sight) and the client's explosion code (to draw it).

## Source layout

### `src/main` (server and client)

| Class | Job |
|---|---|
| `FireworkWand` | Mod entry point. Registers the data components, the wand item, the spark particle type and the recipe serializer; adds the wand to the creative tab; registers the command and the left-click handler. |
| `FireworkWandItem` | The wand. Right click on a block sets corner 2; never breaks blocks. `setCorner` writes the selection and the action-bar message. |
| `WandSelection` | Record for the two corners (`GlobalPos`, so they carry their dimension), with codecs and min/max/size helpers. |
| `FireworkStarCommand` | `/fireworkstar`: finds the wand, validates the selection, calls `BuildCapture`, builds the star item and gives it to the player. |
| `BuildCapture` | Reads the blocks in a selection and packs them into a `BuildShape`: visibility filter, surface test, viewer-local rotation, palette, dominant map colours. |
| `BuildShape` | The stored build: size, block-state palette, packed voxel bytes, scale, mode. Codecs for saving and syncing. |
| `BuildShapes` | The rocket-side component: a list of (explosion index, `BuildShape`). |
| `BuildBurstPayload` | Server-to-client message: a rocket's build stars went off at a point. Carries each build star's explosion and shape, the rocket's entity id and whether it also has vanilla stars. |
| `FireworkStarEffectsRecipe` | Star + diamond and/or glowstone dust adds trail/twinkle, keeping all other components. |
| `mixin/*` | See [Mixins](#mixins). |

### `src/client` (client only)

| Class | Job |
|---|---|
| `FireworkWandClient` | Client entry point. Loads the client config, registers the spark particle provider, the `/fireworkwand` client command and the `BuildBurstPayload` receiver, and draws the selection outline. |
| `ClientConfig` | Client settings in `config/fireworkwand-client.json`: `sparkSize` (`vanilla`/`scaled`), `style` (`show`/`classic`), `colors` (`block`/`vivid`), `sparks` (`normal`/`festival`). Also `filmOverride`, used only by the dev cinematic renderer. |
| `BuildFireworkStarter` | An invisible particle that runs a rocket's build explosions: sounds, timing, viewer-facing rotation, drawing far bursts nearer, sampling, colours, spawning sparks, the flash. |
| `BuildSparkParticle` | One spark: show style (coast, hold, come apart with tails, streaks, a minimum size on screen) or classic (vanilla spark motion); trail, twinkle, fade. |
| `BlockColorSampler` | Average texture colour of a block state, with tints, cached. |
| `mixin/*` | See [Mixins](#mixins). |

### `src/main/resources`

| Path | Contents |
|---|---|
| `fabric.mod.json` | Mod metadata, entry points, mixin configs, dependencies |
| `fireworkwand.mixins.json`, `src/client/resources/fireworkwand.client.mixins.json` | Mixin configs (common and client) |
| `assets/fireworkwand/items/firework_wand.json`, `models/item/firework_wand.json`, `textures/item/firework_wand.png` | Wand item model and 16×16 texture |
| `assets/fireworkwand/particles/build_spark.json` | Spark particle: reuses vanilla's `spark_0` to `spark_7` textures |
| `assets/fireworkwand/lang/en_us.json` | All text |
| `data/fireworkwand/recipe/firework_wand.json` | Wand recipe |
| `data/fireworkwand/recipe/firework_star_effects.json` | Trail/twinkle recipe (ingredients are data-driven) |

## Registered content

| Registry | ID | Notes |
|---|---|---|
| Item | `fireworkwand:firework_wand` | Stack size 1, default `wand_selection` component |
| Data component | `fireworkwand:wand_selection` | On the wand |
| Data component | `fireworkwand:build_shape` | On build stars; encoding cached |
| Data component | `fireworkwand:build_shapes` | On rockets; encoding cached |
| Particle type | `fireworkwand:build_spark` | Client-side only; never sent over the network |
| Play payload (to client) | `fireworkwand:build_burst` | Registered with `registerLarge`, up to 8 MiB (a rocket can carry several 160 KB stars) |
| Recipe serializer | `fireworkwand:crafting_special_firework_star_effects` | |
| Recipe | `fireworkwand:firework_wand`, `fireworkwand:firework_star_effects` | |
| Command | `/fireworkstar` | No permission requirement |

## Server side

### Selecting corners

- **Corner 1, left click.** Fabric's `AttackBlockCallback` fires on the client when you start breaking a block. Returning `SUCCESS` there cancels breaking and makes Fabric send the start-destroy packet, so the same callback then fires on the server, where the corner is saved. Holding the button down re-fires the callback on the same block; `setCorner` ignores repeats of the current corner so the action bar doesn't spam.
- **Corner 2, right click.** `FireworkWandItem.useOn`, saved on the server.
- **Storage.** The corners are written to the wand's `wand_selection` component. Item components sync to the client with the inventory, which is how the client knows what to outline. Nothing is kept in server memory.
- `canDestroyBlock` returns false, so the wand never breaks anything, even in creative.

### Capturing a build (`BuildCapture`)

1. **Pass 1** scans the whole selection once and fills two bitsets over the cells: *included* (the block is visible: not air, and either renders something or has a fluid) and *opaque* (`isSolidRender()`, a full opaque cube).
2. **Pass 2** walks the included cells. In surface mode a cell is skipped unless it is *exposed*: on the edge of the selection, or with at least one neighbour that isn't opaque. Each kept block gets a palette index (one entry per distinct block state) and is written as 5 bytes.
3. **Rotation into viewer space.** The player's horizontal facing `F` and its clockwise turn `R` (the player's right) define local axes: `x` along `R`, `y` up, `z` along `F`, each measured from the selection edge where that axis starts. Local `z = 0` is therefore the face the player looked at.
4. **Scale.** If no scale was given, `autoScale` fits the longest local side to 14 blocks, clamped to 0.05–1.5.
5. **Star colours.** The three most common **map colours** become the star's vanilla `colors` list. They only tint the star item in the inventory; the explosion's colours are worked out on each client.

If the kept-block count passes `MAX_VOXELS`, capture stops and the command reports the full count (counted again without the cap, so the message is accurate).

Performance from the tests: 2–5 ms for builds up to 57×29×57, 29 ms to scan and refuse a 110×30×110 solid block.

### Making the star (`FireworkStarCommand.createStar`)

A plain `minecraft:firework_star` with:

| Component | Value |
|---|---|
| `minecraft:firework_explosion` | Shape `large_ball` (for the big blast sound), the map colours, no fade, no trail, no twinkle |
| `fireworkwand:build_shape` | The captured build |
| `minecraft:item_name` | "Build Firework Star" |

The star goes back to the inventory through `Inventory.placeItemBackInInventory`, which drops it at the player's feet if the inventory is full.

### Effects

- **Fade.** Vanilla's `FireworkStarFadeRecipe` builds its result with `TransmuteRecipe.createWithOriginalComponents`, which copies every component, so `build_shape` survives with no help from us.
- **Trail and twinkle.** Vanilla only adds these while making a new star. `FireworkStarEffectsRecipe` takes exactly one star plus a trail ingredient and/or a twinkle ingredient, copies the star the same way vanilla does, and sets the flags. It only matches when it adds a flag the star doesn't already have.

### Rockets

Vanilla's `FireworkRocketRecipe.assemble` walks the grid and appends each star's `firework_explosion` to the rocket's `fireworks` list. `FireworkRocketRecipeMixin` walks the grid the same way afterwards, counting explosions with the same rules, and records `(explosion index, build_shape)` for every build star in a `build_shapes` component on the result. Matching on the index keeps it correct when build stars and vanilla stars are mixed in any order.

### Tracking range

Vanilla tracks firework rockets for clients within 4 chunks (64 blocks). `ChunkMapMixin` raises that to 10 chunks (160 blocks) for rockets whose item has `build_shapes`, so players can watch a build rocket rise. The server's view distance still caps it. Other fireworks keep the vanilla range.

### Build bursts

A shape in the sky can be seen from much further than any tracking range, so the build stars don't go through the entity event. The server `FireworkRocketEntityMixin` injects at the head of `FireworkRocketEntity.explode`: if the rocket has `build_shapes`, it builds a `BuildBurstPayload` (position, rocket entity id, whether it also has vanilla stars, and each build star's index, explosion and shape) and sends it to every player within `BuildBurstPayload.RANGE` (512 blocks) whose client can receive it. The rocket still has to fly, so its chunk must be loaded (a player nearby, or a forceloaded chunk).

## Client side

### Selection outline

`FireworkWandClient` registers on Fabric's `LevelRenderEvents.BEFORE_GIZMOS`. It runs inside the frame's gizmo collector, so it can call the same `Gizmos.cuboid(aabb, style, coloredCorner = true)` the structure block uses. It draws while either hand holds a wand and only for corners in the current dimension:

| Gizmo | Colour |
|---|---|
| Whole selection, from min corner to max corner + 1 | Light grey (`0xFFE6E6E6`) with the structure-block coloured corner |
| Corner 1 block, inflated by 0.02 | Orange stroke with a translucent fill |
| Corner 2 block, inflated by 0.02 | Blue stroke with a translucent fill |

### Splitting the explosion

When a rocket explodes, the server sends entity event 17, and the client's `FireworkRocketEntity.handleEntityEvent` calls `Level.createFireworks` with the rocket's explosions. The client `FireworkRocketEntityMixin` redirects that call:

- No `build_shapes` component: call vanilla unchanged.
- Otherwise only the explosions without a build shape go to vanilla's `createFireworks` (which plays the blast sound). The build stars arrive in the `BuildBurstPayload`, whose receiver starts a `BuildFireworkStarter` with their original indices. That starter plays the blast sound unless this client tracks the rocket (it has the entity) and the rocket has vanilla stars, so the sound isn't played twice and far players still hear it.

### `BuildFireworkStarter`

An invisible particle, like vanilla's `FireworkParticles.Starter`, so it lives in the particle engine's normal tick:

- **Tick 0:** large-blast sound (the far variant beyond 16 blocks).
- **Tick `2 × index`:** explosion number `index` goes off, the same rhythm vanilla uses.
- **End:** twinkle sound if any explosion twinkles; the starter lives 15 extra ticks in that case, as in vanilla.

For each explosion:

1. **Facing.** `f` is the horizontal unit vector from the camera to the burst, `r = (-f.z, 0, f.x)` is the camera's right. A local voxel `(lx, ly, lz)`, centred on the build's middle and multiplied by the scale, lands at `burst + r·lx + up·ly + f·lz`. The front (local `z = 0`) ends up nearest the camera, with local `x` to the camera's right. If the camera is right on top of the burst, the camera's yaw is used instead. This is worked out once per explosion, per client.
2. **Colours.** Each palette entry goes through `BlockColorSampler.colorOf`, then `vivid` with the `vivid` setting (saturation × 1.5, value pulled 55% of the way to full), then `glow` (see below).
3. **Far bursts** (show style only). Particles take vanilla's render-distance fog, so a burst further than `NEAR_SHARE` (70%) of the render distance would fade out. It is drawn at that distance instead, on the same line from the camera, with scale and spark sizes shrunk by the same factor: from the camera it looks the same. The catch is that it can then show in front of terrain between the two distances.
4. **Sampling.** With more than `ClientConfig.sparksPerShape()` blocks (9,000; 32,768 with festival sparks), each block is kept with probability `budget / count`.
5. **Spark size.** Only with the `scaled` client setting: `clamp(scale × 0.65 / sqrt(keep), 0.06, 1.2)`, so sparks follow the block spacing and grow when blocks are sampled away. With `vanilla` (the default) the starter passes 0 and each spark keeps vanilla's random size.
6. **Trail and tail chances.** Classic: `min(1, TRAIL_BUDGET / sparks)`. Show: a star streaks (with a trail) with chance `min(1, STREAK_BUDGET / sparks)` and leaves a tail as it comes apart with chance `min(1, TAIL_BUDGET / sparks)`, both four times higher with festival sparks. Big shapes don't flood the particle engine.
7. **Spawn.** One `build_spark` per kept block, created at the burst centre and given its target, colour, a random fade colour from the star (if any), and the trail and twinkle flags; in the show style, `show(streak, tail)` then switches it to the show motion. If the engine returns no particle, the group is full and spawning stops.
8. **Flash.** A vanilla `flash` particle in the first palette colour.

### `BuildSparkParticle`

It extends vanilla's `SimpleAnimatedParticle`, the same base as the vanilla firework spark (`FireworkParticles.SparkParticle`), so fading, fade colours and sprites run through vanilla's own code.

**Show style** (the default), the motion of the dev cinematic renderer's figure shells:

| | Value | Effect |
|---|---|---|
| Coast | Drag `v → v / (1 + k v)` each tick, no friction or gravity | Fast stars slow hard, slow ones drift: drag on a fast star goes with speed squared. `k` and the starting speed are solved so the star reaches its spot at `COAST_TICKS` (30) with `COAST` (3) times the speed drag alone would need. |
| Lifetime | `SHOW_LIFE` (96) ± 10% ticks | Sets when it comes apart |
| Coming apart | From `0.7–0.9 × life` | The star leaves a tail for `DISSOLVE_TAIL` (6) ticks and goes out a quarter-life later, so the shape thins out in place |
| Streak | With a trail, for the first `STREAK_TICKS` (30) ticks | Dim (55%) still copies along each tick's path, glowing `STREAK_LIFE` (10) ticks |
| Minimum size | `MIN_PIXELS` (2) | `getQuadSize` never returns less than 2 pixels' worth at the spark's distance, from the camera, FOV and window height |

Tail and streak copies are `build_spark` particles marked as tails: still, holding the brightest sprite, alpha `0.99 × (1 − 0.85 × age / life)`. A tick makes at most 6 copies per star.

**Classic style** copies the vanilla spark's settings, so motion runs through vanilla's own code too:

| | Value | Effect |
|---|---|---|
| Starting speed | `(target - centre) × (1 - 0.91)` | The only change from vanilla. A spark with friction 0.91 travels `speed / 0.09` in total, so it comes to rest on its spot: about 60% of the way by tick 10, 90% by tick 24. |
| Friction | 0.91 a tick | Vanilla |
| Gravity | 0.1 (0.004 blocks/tick²) | Vanilla. Every spark gets the same pull, so the whole shape sinks slowly together. |
| Lifetime | `48 + rand(0..11)` ticks | Vanilla |
| Alpha | 0.99, then from half its life `1 - (age - lifetime/2) / lifetime` | Vanilla: fades to about half, then disappears |
| Fade colour | From half its life, eases 20% a tick toward the fade colour | Vanilla |

- Rendered in the translucent particle layer at full brightness, with vanilla's spark sprites animated over the particle's life.
- **Size** is vanilla's by default: the base particle's random `0.1–0.2`, times 0.75, as `SparkParticle` does. With scaled sparks the starter's size replaces it, and trail copies take their parent's size; vanilla-sized trail copies get their own random size, as in vanilla.
- **Trail:** vanilla's rule. Every other tick for the first half of its life, it leaves a still copy that starts half-aged, so the copy fades right away. Each copy is only made with the shape's trail chance, so huge builds don't flood the particle engine.
- **Twinkle:** vanilla's rule. After the first third of its life the spark is only drawn when `(age + lifetime) / 3` is even.
- Unlike vanilla sparks it has no block collision, because a shape can have thousands of sparks.

### `BlockColorSampler`

For a block state:

1. Get its model from the block-state model set and collect its parts with a fixed seed (so random variants are stable).
2. For every quad on every face, average the quad's sprite: alpha-weighted mean of the first animation frame's pixels, ignoring pixels with alpha below 16. Sprite averages are cached.
3. Multiply by the quad's tint (from the game's block colours; default tint, no biome) when the quad is tinted.
4. Weight each quad by its sprite's alpha mass, and tinted quads three times extra. Without that, a grass block's four dirt-and-overlay sides and dirt bottom outweigh its green top.
5. Blocks with no quads (fluids, some special blocks) fall back to the particle texture; water is multiplied by the default water colour `0x3F76E4`.
6. On any error, fall back to the block's map colour.

Results are cached per block state. The cache is dropped whenever the model set object changes, which happens on every resource reload, so old sprites (freed on reload) are never read.

`glow` then lifts dark colours: every channel gets `round(60 × (1 − luma)²)` added, where luma is the usual 0.299/0.587/0.114 weighting. Black gains about 52 and becomes a visible dark grey; white gains nothing.

## Mixins

| Mixin | Side | Target | Injection | Why |
|---|---|---|---|---|
| `FireworkRocketRecipeMixin` | Both | `FireworkRocketRecipe.assemble` | `@Inject` at `RETURN` | Copy build shapes onto the rocket |
| `FireworkExplosionMixin` | Both | `FireworkExplosion.addToTooltip` | `@Inject` at `HEAD`, cancellable | Star tooltip shows the build instead of "Large Ball" and "Custom" colours |
| `FireworksMixin` | Both | `Fireworks.addToTooltip` | `@Inject` at `HEAD`, cancellable | Rocket tooltip names build stars by their build |
| `ChunkMapMixin` | Both (runs on the server) | `ChunkMap.addEntity`, the `EntityType.clientTrackingRange()` call | MixinExtras `@ModifyExpressionValue` with `@Local` | Longer tracking range for build rockets |
| `FireworkRocketEntityMixin` (`com.fireworkwand.mixin`) | Both (runs on the server) | `FireworkRocketEntity.explode` | `@Inject` at `HEAD` | Send build stars to every player within 512 blocks |
| `FireworkRocketEntityMixin` (`com.fireworkwand.client.mixin`) | Client | `FireworkRocketEntity.handleEntityEvent`, the `Level.createFireworks` call | `@Redirect` | Keep only vanilla explosions; build stars come by payload |
| `ParticleGroupMixin` | Client | `ParticleGroup.add` | `@Inject` at `HEAD`, cancellable | Festival sparks: build sparks may fill a group past 16,384, up to 120,000 |
| `SpriteContentsAccessor` | Client | `SpriteContents.originalImage` | `@Accessor` | Read texture pixels for colour averages |

Both mixin configs use `defaultRequire: 1`, so a missing target fails at startup instead of silently doing nothing.

## Tuning constants

| Constant | Where | Value | Effect |
|---|---|---|---|
| `MAX_AXIS` | `BuildShape` | 256 | Largest selection side (coordinates are one byte) |
| `MAX_VOXELS` | `BuildShape` | 32,768 | Most blocks per star |
| auto-scale target | `BuildCapture.autoScale` | 14 blocks, clamped 0.05–1.5 | Default size in the sky |
| scale argument range | `FireworkStarCommand` | 0.01–8 | |
| `Sparks.perShape`, `Sparks.total` | `ClientConfig` | 9,000 and vanilla's 16,384; festival 32,768 and 120,000 | Sparks per shape before sampling; build sparks at once |
| `TRAIL_BUDGET` | `BuildFireworkStarter` | 500 | Rough cap on trail sparks per shape every other tick (classic) |
| `STREAK_BUDGET`, `TAIL_BUDGET` | `BuildFireworkStarter` | 400, 1,500 (× 4 festival) | About how many stars of a shape streak and leave a tail (show) |
| `NEAR_SHARE` | `BuildFireworkStarter` | 0.7 | Share of the render distance past which a burst is drawn nearer |
| `RANGE` | `BuildBurstPayload` | 512 | Blocks from a build burst that players see it |
| `SHOW_LIFE`, `COAST`, `COAST_TICKS`, `DISSOLVE_AT` | `BuildSparkParticle` | 96, 3, 30, 0.7 | Show style: burn time, throw, coast time, when stars come apart |
| `MIN_PIXELS` | `BuildSparkParticle` | 2 | Show style: smallest spark on screen |
| spark size factor | `BuildFireworkStarter.explode` | 0.65 × scale | Scaled sparks only. Bigger is more solid, smaller more sparkly |
| `DARK_LIFT` | `BuildFireworkStarter` | 60 | How much black is lifted |
| `FRICTION`, `GRAVITY` | `BuildSparkParticle` | 0.91, 0.1 | Vanilla spark values; the starting speed is worked out from `FRICTION` |
| tinted-quad weight | `BlockColorSampler.accumulate` | 3× | How much tints count toward a block's colour |
| `BUILD_ROCKET_TRACKING_CHUNKS` | `ChunkMapMixin` | 10 | Viewing distance for build rockets |

## Design decisions

| Decision | Why | Alternative considered |
|---|---|---|
| Keep a vanilla `firework_explosion` on the star | Every vanilla recipe, tooltip and tint keeps working, and the fade recipe preserves our data for free | A new star item: would need copies of the rocket and fade recipes |
| A separate rocket component keyed by explosion index | `FireworkExplosion` is a record and can't carry extra fields | Adding fields to the record through mixins: fragile, and it changes equality |
| Store block states, not colours | Each client colours with its own resource pack; the server can't see textures anyway | Server-side colours from map colours: only about 60 colours |
| Turn the shape on each client | Everyone sees the front, which is what pixel art needs | A fixed world orientation: viewers behind it see a mirror image |
| `surface` by default | Same look, far fewer sparks: 98 instead of 125 for a 5×5×5 cube, and much more for big solid builds | Always everything |
| Sample above 9,000 sparks | Minecraft's particle group holds 16,384 and drops new ones at random above 12,288 | Refusing big builds, or a separate particle group |
| Selection stored on the item | Survives relogs, needs no server state, and gives the client what it needs to draw | A server-side map per player |
| Lift dark colours | Black blocks disappeared against the night sky in testing | Leaving colours exact |

## Minecraft 26.4 API notes

Things that differ from older Minecraft and older tutorials, found while building this:

1. Use `net.minecraft.commands.arguments.FloatArgument`, not Brigadier's `FloatArgumentType`. Fabric rejects argument types that can't be sent to clients, and the error shows up as "Failed to load datapacks" when a world loads.
2. Per-colour constants are gone: use `Blocks.WOOL.pick(DyeColor.RED)`, `Blocks.CONCRETE.pick(...)`, `Blocks.DYED_TERRACOTTA.pick(...)`, `Items.DYE.pick(...)`.
3. `Identifier.fromNamespaceAndPath` replaces `ResourceLocation`. Items need `Item.Properties.setId(ResourceKey)` before construction.
4. Rendering is split into extract and submit phases. World-space debug shapes go through `Gizmos` (the structure block's outline is `Gizmos.cuboid(..., true)`), and Fabric's `LevelRenderEvents.BEFORE_GIZMOS` is the place to add them.
5. Block models: `ModelManager.getBlockStateModelSet().get(state)` → `collectParts(random, list)` → `part.getQuads(direction)` → `quad.materialInfo().sprite()` and `.tintIndex()`. Tints come from `BlockColors.getTintSource(state, index).color(state)`.
6. `NativeImage.getPixel` returns ARGB. `SpriteContents.originalImage` is private (accessor mixin).
7. `ServerPlayer.sendOverlayMessage` for the action bar; `Inventory.placeItemBackInInventory(stack, Prediction.SERVER_ONLY)` to give items.
8. Firework rockets are tracked within 4 chunks only.
9. The client caps itself at 30 FPS after 60 seconds without input (`FramerateLimitTracker`, the `inactivityFpsLimit` option).
10. A fresh game folder opens the accessibility onboarding screen before the title screen (`options.onboardAccessibility`).
