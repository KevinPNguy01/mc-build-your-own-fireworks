package com.fireworkwand.test;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Procedural test builds. Animals face east (+x) with their side to the south, so a player looking north
 * sees them in profile with the head on the right.
 */
final class TestScenes {
	private TestScenes() {
	}

	record Box(BlockPos min, BlockPos max) {
	}

	@FunctionalInterface
	interface Paint {
		/** Block for a cell at offset (x, y, z) from the shape centre, or null to leave it alone. */
		BlockState at(double x, double y, double z);
	}

	static BlockState wool(DyeColor c) { return Blocks.WOOL.pick(c).defaultBlockState(); }
	static BlockState concrete(DyeColor c) { return Blocks.CONCRETE.pick(c).defaultBlockState(); }
	static BlockState terracotta(DyeColor c) { return Blocks.DYED_TERRACOTTA.pick(c).defaultBlockState(); }
	static BlockState s(Block b) { return b.defaultBlockState(); }

	/** Writes blocks relative to an origin and tracks the bounding box. */
	static final class Sculptor {
		final ServerLevel level;
		final BlockPos origin;
		int minX = Integer.MAX_VALUE, minY = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE;
		int maxX = Integer.MIN_VALUE, maxY = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;

		Sculptor(ServerLevel level, BlockPos origin) {
			this.level = level;
			this.origin = origin;
		}

		void set(int x, int y, int z, BlockState state) {
			if (state == null) return;
			level.setBlock(origin.offset(x, y, z), state, Block.UPDATE_CLIENTS);
			minX = Math.min(minX, x); minY = Math.min(minY, y); minZ = Math.min(minZ, z);
			maxX = Math.max(maxX, x); maxY = Math.max(maxY, y); maxZ = Math.max(maxZ, z);
		}

		void box(int x0, int y0, int z0, int x1, int y1, int z1, BlockState state) {
			for (int x = x0; x <= x1; x++) for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) set(x, y, z, state);
		}

		void ellipsoid(double cx, double cy, double cz, double rx, double ry, double rz, Paint paint) {
			for (int x = (int) Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++)
				for (int y = (int) Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++)
					for (int z = (int) Math.floor(cz - rz); z <= Math.ceil(cz + rz); z++) {
						double dx = (x - cx) / rx, dy = (y - cy) / ry, dz = (z - cz) / rz;
						if (dx * dx + dy * dy + dz * dz <= 1.0) set(x, y, z, paint.at(x - cx, y - cy, z - cz));
					}
		}

		void ellipsoid(double cx, double cy, double cz, double rx, double ry, double rz, BlockState state) {
			ellipsoid(cx, cy, cz, rx, ry, rz, (x, y, z) -> state);
		}

		Box box() {
			return new Box(origin.offset(minX, minY, minZ), origin.offset(maxX, maxY, maxZ));
		}
	}

	/** A pig about 26 blocks long: pink body, darker snout and hooves, dark eyes, curly tail. */
	static Box pig(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		BlockState skin = wool(DyeColor.PINK), dark = terracotta(DyeColor.PINK), hoof = terracotta(DyeColor.BROWN);
		for (int lx : new int[]{-6, 4}) for (int lz : new int[]{-4, 2}) {
			sc.box(lx, 1, lz, lx + 2, 5, lz + 2, skin);
			sc.box(lx, 0, lz, lx + 2, 0, lz + 2, hoof);
		}
		sc.ellipsoid(0, 9, 0, 9.5, 5.5, 6, skin);
		sc.ellipsoid(10, 11, 0, 4.5, 4.5, 4.5, skin);
		sc.box(14, 9, -2, 15, 11, 2, dark);
		sc.set(16, 10, -1, wool(DyeColor.BLACK));
		sc.set(16, 10, 1, wool(DyeColor.BLACK));
		for (int z : new int[]{-4, 4}) {
			sc.set(12, 12, z, wool(DyeColor.BLACK));
			sc.set(11, 12, z, wool(DyeColor.WHITE));
		}
		for (int z : new int[]{-3, 2}) sc.box(8, 15, z, 9, 16, z + 1, dark);
		sc.set(-10, 10, 0, skin);
		sc.set(-11, 11, 0, skin);
		sc.set(-11, 12, 0, skin);
		sc.set(-10, 13, 0, skin);
		return sc.box();
	}

	/** A giant panda: white body, black legs, shoulder band, ears and eye patches. */
	static Box panda(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		BlockState white = wool(DyeColor.WHITE), black = concrete(DyeColor.BLACK);
		for (int lx : new int[]{-6, 3}) for (int lz : new int[]{-5, 2}) sc.box(lx, 0, lz, lx + 3, 6, lz + 3, black);
		sc.ellipsoid(0, 9, 0, 9, 6, 7, (x, y, z) -> Math.abs(x - 4) <= 1.6 || y < -3 ? black : white);
		sc.ellipsoid(10, 12, 0, 5, 4.5, 5, (x, y, z) ->
				x >= 1 && y >= -1 && y <= 1.5 && Math.abs(z) >= 1.5 && Math.abs(z) <= 4 ? black : white);
		sc.ellipsoid(9, 16.5, -3.5, 1.6, 1.6, 1.2, black);
		sc.ellipsoid(9, 16.5, 3.5, 1.6, 1.6, 1.2, black);
		sc.set(15, 11, 0, black);
		sc.ellipsoid(-9, 10, 0, 1.5, 1.5, 1.5, white);
		return sc.box();
	}

	/** A red fox: orange body, white chest and muzzle, black stockings, ear tips and nose, bushy white-tipped tail. */
	static Box fox(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		BlockState orange = concrete(DyeColor.ORANGE), white = wool(DyeColor.WHITE), black = wool(DyeColor.BLACK);
		for (int lx : new int[]{-5, 4}) for (int lz : new int[]{-2, 1}) {
			sc.box(lx, 0, lz, lx + 1, 2, lz + 1, black);
			sc.box(lx, 3, lz, lx + 1, 4, lz + 1, orange);
		}
		sc.ellipsoid(0, 7.5, 0, 7.5, 3.5, 3.5, (x, y, z) -> x > 2 && y < -1 ? white : orange);
		sc.ellipsoid(9, 10, 0, 3.2, 3, 3, (x, y, z) -> y < -1 ? white : orange);
		sc.box(11, 8, -1, 13, 9, 1, white);
		sc.set(14, 9, 0, black);
		for (int z : new int[]{-2, 2}) {
			sc.box(8, 13, z, 9, 13, z, orange);
			sc.set(8, 14, z, black);
			sc.set(10, 11, z == -2 ? -3 : 3, black); // eyes
		}
		sc.ellipsoid(-11, 9.5, 0, 6, 2.6, 2.6, (x, y, z) -> x < -3.5 ? white : orange);
		return sc.box();
	}

	/** A blue whale about 52 blocks long: blue back, pale belly, tail flukes, flippers, a small dorsal fin. */
	static Box whale(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		BlockState back = concrete(DyeColor.BLUE), side = terracotta(DyeColor.LIGHT_BLUE), belly = concrete(DyeColor.LIGHT_GRAY);
		Paint skin = (x, y, z) -> y < -2.5 ? belly : y < 0.5 ? side : back;
		sc.ellipsoid(0, 9, 0, 21, 7, 8, skin);
		sc.ellipsoid(-22, 10, 0, 8, 3.5, 3.5, skin);
		for (int x = -34; x <= -28; x++) {
			int half = (x + 35) * 2;
			sc.box(x, 10, -half, x, 11, half, back);
		}
		sc.ellipsoid(8, 4, -8.5, 4.5, 1.2, 2.2, back);
		sc.ellipsoid(8, 4, 8.5, 4.5, 1.2, 2.2, back);
		sc.box(-12, 16, 0, -10, 16, 0, back);
		sc.set(-11, 17, 0, back);
		sc.set(15, 8, -6, wool(DyeColor.BLACK));
		sc.set(15, 8, 6, wool(DyeColor.BLACK));
		return sc.box();
	}

	/** A 49×31×49 castle: stone brick curtain wall with crenellations, round corner towers, a keep, a gate. */
	static Box castle(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		BlockState brick = s(Blocks.STONE_BRICKS), mossy = s(Blocks.MOSSY_STONE_BRICKS), roof = concrete(DyeColor.BLUE),
				keepRoof = concrete(DyeColor.RED), glass = Blocks.STAINED_GLASS.pick(DyeColor.LIGHT_BLUE).defaultBlockState();
		int n = 48;
		// curtain wall, 2 thick, 12 high, with crenellations
		for (int x = 0; x <= n; x++) for (int z = 0; z <= n; z++) {
			boolean wall = x <= 1 || z <= 1 || x >= n - 1 || z >= n - 1;
			if (!wall) continue;
			for (int y = 0; y < 12; y++) sc.set(x, y, z, (x * 7 + y * 3 + z * 5) % 11 == 0 ? mossy : brick);
			if ((x + z) % 2 == 0) sc.set(x, 12, z, brick);
		}
		// corner towers: radius 5, 20 high, blue cone roofs
		for (int cx : new int[]{2, n - 2}) for (int cz : new int[]{2, n - 2}) {
			for (int y = 0; y < 20; y++)
				for (int x = -5; x <= 5; x++) for (int z = -5; z <= 5; z++) {
					double r = Math.sqrt(x * x + z * z);
					if (r <= 5.2 && r >= 3.8) sc.set(cx + x, y, cz + z, brick);
				}
			for (int h = 0; h < 9; h++) {
				double r = 6.0 * (1 - h / 9.0);
				for (int x = -6; x <= 6; x++) for (int z = -6; z <= 6; z++) {
					double d = Math.sqrt(x * x + z * z);
					if (d <= r && d >= r - 1.5) sc.set(cx + x, 20 + h, cz + z, roof);
				}
			}
		}
		// keep: 13×22×13 with windows and a red pyramid roof
		for (int x = 18; x <= 30; x++) for (int z = 18; z <= 30; z++) for (int y = 0; y < 22; y++) {
			boolean shell = x == 18 || x == 30 || z == 18 || z == 30;
			if (!shell) continue;
			boolean window = (y % 6 == 3 || y % 6 == 4) && ((x + z) % 4 == 0);
			sc.set(x, y, z, window ? glass : brick);
		}
		for (int h = 0; h < 7; h++)
			for (int x = 18 + h; x <= 30 - h; x++) for (int z = 18 + h; z <= 30 - h; z++)
				if (x == 18 + h || x == 30 - h || z == 18 + h || z == 30 - h) sc.set(x, 22 + h, z, keepRoof);
		// gate on the south side, with red banners either side
		sc.box(21, 0, n - 1, 27, 7, n, s(Blocks.DARK_OAK_PLANKS));
		for (int bx : new int[]{18, 30}) sc.box(bx, 4, n, bx + 1, 10, n, wool(DyeColor.RED));
		return sc.box();
	}

	/** A 160×90 flat pixel-art sunset: gradient sky, sun, snowy mountains, green hills, a lake. 14,400 blocks. */
	static Box landscape(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		DyeColor[] sky = {DyeColor.PURPLE, DyeColor.MAGENTA, DyeColor.PINK, DyeColor.RED, DyeColor.ORANGE, DyeColor.YELLOW};
		for (int x = 0; x < 160; x++) for (int y = 0; y < 90; y++) {
			double mountain = 38 + 22 * Math.abs(Math.sin(x / 23.0)) + 8 * Math.sin(x / 7.0);
			double hill = 18 + 6 * Math.sin(x / 13.0 + 1);
			double sunDist = Math.hypot(x - 110, y - 52);
			BlockState b;
			if (y < hill) {
				b = x > 30 && x < 75 && y < 9 ? concrete(DyeColor.LIGHT_BLUE) : (y < 6 ? concrete(DyeColor.GREEN) : concrete(DyeColor.LIME));
			} else if (y < mountain) {
				b = y > mountain - 6 ? s(Blocks.SNOW_BLOCK) : (y > mountain - 14 ? concrete(DyeColor.LIGHT_GRAY) : concrete(DyeColor.GRAY));
			} else if (sunDist < 12) {
				b = concrete(DyeColor.YELLOW);
			} else {
				int band = Math.min(sky.length - 1, Math.max(0, (int) ((89 - y) / 90.0 * sky.length * 1.4) - 2));
				b = concrete(sky[sky.length - 1 - band]);
			}
			sc.set(x, y, 0, b);
		}
		return sc.box();
	}

	/** Solid 110×30×110 stone: about 37,000 surface blocks, more than a star can hold. */
	static Box tooBig(ServerLevel level, BlockPos at) {
		Sculptor sc = new Sculptor(level, at);
		sc.box(0, 0, 0, 109, 29, 109, s(Blocks.STONE));
		return sc.box();
	}

	static void clear(ServerLevel level, Box box) {
		for (BlockPos p : BlockPos.betweenClosed(box.min(), box.max())) level.setBlock(p, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
	}
}
