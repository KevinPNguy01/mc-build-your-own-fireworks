package com.fireworkwand;

import it.unimi.dsi.fastutil.ints.Int2IntOpenHashMap;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import it.unimi.dsi.fastutil.ints.IntList;
import it.unimi.dsi.fastutil.objects.Object2IntOpenHashMap;
import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.BitSet;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;

/** Reads the blocks in a wand selection and packs them into a {@link BuildShape}. */
public final class BuildCapture {
	private BuildCapture() {
	}

	public sealed interface Result permits Ok, TooMany {
	}

	/** @param colors up to three dominant map colours, for the star's tint and tooltip */
	public record Ok(BuildShape shape, IntList colors) implements Result {
	}

	public record TooMany(int count) implements Result {
	}

	/**
	 * @param facing the horizontal direction the player looked in; that side of the build becomes the front
	 * @param scale  sky blocks per build block, or NaN to fit the build to a vanilla large-ball burst
	 */
	public static Result capture(ServerLevel level, BlockPos min, BlockPos max, Direction facing, float scale, boolean surfaceOnly) {
		int wx = max.getX() - min.getX() + 1, wy = max.getY() - min.getY() + 1, wz = max.getZ() - min.getZ() + 1;
		int volume = wx * wy * wz;
		BitSet included = new BitSet(volume);
		BitSet opaque = new BitSet(volume);
		BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();

		// Pass 1: which cells are part of the build, and which hide their neighbours.
		for (int y = 0; y < wy; y++) {
			for (int z = 0; z < wz; z++) {
				for (int x = 0; x < wx; x++) {
					BlockState state = level.getBlockState(cursor.set(min.getX() + x, min.getY() + y, min.getZ() + z));
					if (isVisible(state)) {
						int idx = (y * wz + z) * wx + x;
						included.set(idx);
						if (state.isSolidRender()) opaque.set(idx);
					}
				}
			}
		}

		// Pass 2: keep visible cells (or all of them), assign palette entries, count map colours.
		Direction right = facing.getClockWise();
		int lsx = Math.abs(right.getStepX()) == 1 ? wx : wz; // local width
		int lsz = Math.abs(facing.getStepX()) == 1 ? wx : wz; // local depth
		List<BlockState> palette = new ArrayList<>();
		Object2IntOpenHashMap<BlockState> paletteIndex = new Object2IntOpenHashMap<>();
		paletteIndex.defaultReturnValue(-1);
		Int2IntOpenHashMap colorCounts = new Int2IntOpenHashMap();
		ByteArrayOutputStream out = new ByteArrayOutputStream();
		int count = 0;

		for (int idx = included.nextSetBit(0); idx >= 0; idx = included.nextSetBit(idx + 1)) {
			int x = idx % wx, z = (idx / wx) % wz, y = idx / (wx * wz);
			if (surfaceOnly && !isExposed(opaque, x, y, z, wx, wy, wz)) continue;
			if (++count > BuildShape.MAX_VOXELS) {
				return new TooMany(countRemaining(included, opaque, surfaceOnly, wx, wy, wz));
			}

			cursor.set(min.getX() + x, min.getY() + y, min.getZ() + z);
			BlockState state = level.getBlockState(cursor);
			int p = paletteIndex.getInt(state);
			if (p < 0) {
				p = palette.size();
				palette.add(state);
				paletteIndex.put(state, p);
			}
			colorCounts.addTo(state.getMapColor(level, cursor).col, 1);

			// World offset -> viewer-local coordinates (x right, y up, z away from the viewer).
			int lx = local(x, z, right, wx, wz);
			int lz = local(x, z, facing, wx, wz);
			out.write(lx);
			out.write(y);
			out.write(lz);
			out.write(p >> 8);
			out.write(p);
		}

		int lsy = wy;
		if (Float.isNaN(scale)) {
			scale = autoScale(lsx, lsy, lsz);
		}
		BuildShape shape = new BuildShape(lsx, lsy, lsz, List.copyOf(palette), out.toByteArray(), scale, surfaceOnly);
		return new Ok(shape, topColors(colorCounts));
	}

	/** Largest side becomes about 14 blocks across in the sky, like a vanilla large ball. */
	public static float autoScale(int sx, int sy, int sz) {
		int largest = Math.max(sx, Math.max(sy, sz));
		return Math.max(0.05F, Math.min(1.5F, 14.0F / largest));
	}

	private static boolean isVisible(BlockState state) {
		if (state.isAir()) return false;
		// Barriers, light blocks and structure voids render nothing; fluids are drawn by their own renderer.
		return state.getRenderShape() != RenderShape.INVISIBLE || !state.getFluidState().isEmpty();
	}

	private static boolean isExposed(BitSet opaque, int x, int y, int z, int wx, int wy, int wz) {
		if (x == 0 || y == 0 || z == 0 || x == wx - 1 || y == wy - 1 || z == wz - 1) return true;
		return !opaque.get((y * wz + z) * wx + x - 1) || !opaque.get((y * wz + z) * wx + x + 1)
				|| !opaque.get(((y - 1) * wz + z) * wx + x) || !opaque.get(((y + 1) * wz + z) * wx + x)
				|| !opaque.get((y * wz + z - 1) * wx + x) || !opaque.get((y * wz + z + 1) * wx + x);
	}

	private static int countRemaining(BitSet included, BitSet opaque, boolean surfaceOnly, int wx, int wy, int wz) {
		if (!surfaceOnly) return included.cardinality();
		int n = 0;
		for (int idx = included.nextSetBit(0); idx >= 0; idx = included.nextSetBit(idx + 1)) {
			if (isExposed(opaque, idx % wx, idx / (wx * wz), (idx / wx) % wz, wx, wy, wz)) n++;
		}
		return n;
	}

	/** Coordinate along {@code axis} measured from the selection edge where that axis starts. */
	private static int local(int x, int z, Direction axis, int wx, int wz) {
		return switch (axis) {
			case EAST -> x;
			case WEST -> wx - 1 - x;
			case SOUTH -> z;
			case NORTH -> wz - 1 - z;
			default -> throw new IllegalArgumentException("not horizontal: " + axis);
		};
	}

	private static IntList topColors(Int2IntOpenHashMap counts) {
		IntArrayList colors = new IntArrayList();
		counts.int2IntEntrySet().stream()
				.filter(e -> e.getIntKey() != 0)
				.sorted((a, b) -> Integer.compare(b.getIntValue(), a.getIntValue()))
				.limit(3)
				.forEach(e -> colors.add(e.getIntKey()));
		if (colors.isEmpty()) colors.add(0xFFFFFF);
		return colors;
	}
}
