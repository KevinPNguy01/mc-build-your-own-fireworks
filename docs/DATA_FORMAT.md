# Build Your Own Fireworks: data format

Everything the mod stores lives in three item data components. They are saved with the item (in inventories, chests, entities) and sent to clients with it.

| Component | Found on | Java type |
|---|---|---|
| `fireworkwand:wand_selection` | Firework Wand | `WandSelection` |
| `fireworkwand:build_shape` | Build Firework Star | `BuildShape` |
| `fireworkwand:build_shapes` | Firework Rocket crafted with build stars | `BuildShapes` |

The mod doesn't add or change any world, player or server data.

## `fireworkwand:wand_selection`

The two corners picked with the wand. Each corner is optional and carries its dimension.

| Field | Type | Notes |
|---|---|---|
| `first` | optional global position | Set by left click |
| `second` | optional global position | Set by right click |

A global position is `{dimension: "<dimension id>", pos: [I; x, y, z]}`. Saved form:

```snbt
{
  first: {dimension: "minecraft:overworld", pos: [I; -6, 5, -10]},
  second: {dimension: "minecraft:overworld", pos: [I; 6, 15, -10]}
}
```

A new wand starts with both fields missing. A selection is complete when both corners exist and share a dimension.

## `fireworkwand:build_shape`

The captured build.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `size_x` | int | yes | Width (viewer's left to right) |
| `size_y` | int | yes | Height |
| `size_z` | int | yes | Depth (front to back) |
| `palette` | list of block states | yes | Every distinct block state in the build, as `{Name: "<block id>", Properties: {...}}` |
| `voxels` | byte array | yes | 5 bytes per block, see below |
| `scale` | float | no, default 1.0 | Blocks in the sky per block of the build |
| `surface_only` | boolean | no, default true | Whether hidden blocks were left out (informational) |

### Coordinates

Coordinates are in **viewer space**, not world space:

| Axis | Direction | 0 is |
|---|---|---|
| x | To the viewer's right | The viewer's left edge |
| y | Up | The bottom |
| z | Away from the viewer | The front face |

When the star is made, the player's horizontal facing decides which world axis becomes which. When it explodes, each client turns the shape so `z = 0` faces its own camera.

### Voxel bytes

`voxels` is a flat array with one 5-byte record per block, in no particular order:

| Byte | Meaning |
|---|---|
| 0 | x, unsigned, 0–255 |
| 1 | y, unsigned, 0–255 |
| 2 | z, unsigned, 0–255 |
| 3 | Palette index, high byte |
| 4 | Palette index, low byte |

The palette index is a big-endian unsigned 16-bit number into `palette`. The block count is `length / 5`.

Colours are **not** stored. Each client averages the textures of the palette's block states, so resource packs apply.

### Size limits

| Limit | Value | Reason |
|---|---|---|
| Each side | 256 | One byte per coordinate |
| Blocks | 32,768 | Keeps the item at most about 160 KB; the network decoder refuses longer voxel arrays |
| Palette entries | 32,768 or fewer | Bounded by the block count |

### Network form

Synced with a custom stream codec instead of the saved form, to keep packets small:

```
varint size_x, varint size_y, varint size_z
varint palette length, then each block state as a varint block-state id
byte array voxels (varint length + bytes), at most 32,768 × 5 bytes
float scale
boolean surface_only
```

### Equality

Two `build_shape` values are equal when every field matches, comparing `voxels` byte by byte. This is what lets two stars made from the same build stack.

## `fireworkwand:build_shapes`

On a rocket, which of its explosions are build shapes. A list of entries:

| Field | Type | Meaning |
|---|---|---|
| `explosion` | int | Index into the rocket's `minecraft:fireworks` → `explosions` list |
| `shape` | `build_shape` value | The build for that explosion |

Explosions not in the list are ordinary vanilla stars. Several entries can hold identical shapes when the same star was used more than once; each copy is stored in full.

## A whole build star

What a small build star looks like as item components, written in SNBT. This one is two blocks wide: red wool on the left, white wool on the right.

```snbt
minecraft:firework_star[
  item_name = {translate: "item.fireworkwand.build_star"},
  firework_explosion = {shape: "large_ball", colors: [I; 10040115, 16777215]},
  fireworkwand:build_shape = {
    size_x: 2, size_y: 1, size_z: 1,
    palette: [{Name: "minecraft:red_wool"}, {Name: "minecraft:white_wool"}],
    voxels: [B; 0b, 0b, 0b, 0b, 0b,   1b, 0b, 0b, 0b, 1b],
    scale: 1.0f,
    surface_only: 1b
  }
]
```

- `firework_explosion` is the normal vanilla component. The mod sets `large_ball` (for the sound) and the build's three most common map colours (for the item's tint). Trail, twinkle and fade colours go here too, as in vanilla.
- In the voxels, the first record is `(x 0, y 0, z 0, palette 0)` and the second is `(x 1, y 0, z 0, palette 1)`.

This layout follows the codecs in `BuildShape` and `WandSelection`. Writing stars by hand, for example with `/give` or in a data pack, should work but hasn't been tested.

## Compatibility

- Stars keep working across worlds and servers that run the mod, because they store block states, not world positions.
- If a block in the palette no longer exists when the star loads (from a mod that was removed, for example), the component can't be decoded and the build is lost from that star, as with any item data that refers to a missing block.
- Without the mod installed, the `fireworkwand:*` components can't be read.
