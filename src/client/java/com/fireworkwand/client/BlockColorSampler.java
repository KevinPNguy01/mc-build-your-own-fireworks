package com.fireworkwand.client;

import com.fireworkwand.client.mixin.SpriteContentsAccessor;
import com.mojang.blaze3d.platform.NativeImage;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.color.block.BlockTintSource;
import net.minecraft.client.renderer.block.dispatch.BlockStateModel;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.texture.SpriteContents;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.geometry.BakedQuad;
import net.minecraft.core.Direction;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.ARGB;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;

/** Average colour of a block's textures as this client sees them (resource packs and tints included). */
public final class BlockColorSampler {
	private static final Map<BlockState, Integer> CACHE = new ConcurrentHashMap<>();
	private static final Map<TextureAtlasSprite, long[]> SPRITE_CACHE = new ConcurrentHashMap<>();
	private static final int WATER_TINT = 0x3F76E4;

	private BlockColorSampler() {
	}

	public static void clear() {
		CACHE.clear();
		SPRITE_CACHE.clear();
	}

	private static Object modelSet;

	public static int colorOf(BlockState state) {
		// Resource reloads replace the model set (and free the old sprites), so start over when it changes.
		Object current = Minecraft.getInstance().getModelManager().getBlockStateModelSet();
		if (current != modelSet) {
			clear();
			modelSet = current;
		}
		return CACHE.computeIfAbsent(state, BlockColorSampler::compute);
	}

	private static int compute(BlockState state) {
		Minecraft mc = Minecraft.getInstance();
		try {
			BlockStateModel model = mc.getModelManager().getBlockStateModelSet().get(state);
			List<BlockStateModelPart> parts = new ArrayList<>();
			model.collectParts(RandomSource.create(42L), parts);

			double r = 0, g = 0, b = 0, weight = 0;
			for (BlockStateModelPart part : parts) {
				for (Direction dir : Direction.values()) {
					for (BakedQuad quad : part.getQuads(dir)) {
						double[] acc = accumulate(state, quad);
						r += acc[0]; g += acc[1]; b += acc[2]; weight += acc[3];
					}
				}
				for (BakedQuad quad : part.getQuads(null)) {
					double[] acc = accumulate(state, quad);
					r += acc[0]; g += acc[1]; b += acc[2]; weight += acc[3];
				}
			}

			if (weight == 0) {
				// Fluids and special blocks have no quads: use the particle texture.
				long[] avg = spriteAverage(model.particleMaterial().sprite());
				if (avg[3] == 0) return 0xFFFFFF;
				int tint = state.getFluidState().is(FluidTags.WATER) ? WATER_TINT : tintOf(state, 0);
				return ARGB.color(
						(int) (avg[0] / (double) avg[3] * ARGB.red(tint) / 255.0),
						(int) (avg[1] / (double) avg[3] * ARGB.green(tint) / 255.0),
						(int) (avg[2] / (double) avg[3] * ARGB.blue(tint) / 255.0)) & 0xFFFFFF;
			}
			return ARGB.color((int) (r / weight), (int) (g / weight), (int) (b / weight)) & 0xFFFFFF;
		} catch (RuntimeException e) {
			return state.getMapColor(mc.level, net.minecraft.core.BlockPos.ZERO).col;
		}
	}

	/**
	 * Colour sums and weight for one quad. Tinted quads (grass tops, side overlays, leaves) count three times:
	 * the tint is what makes those blocks look the way they do, and plain dirt sides would otherwise drown it.
	 */
	private static double[] accumulate(BlockState state, BakedQuad quad) {
		long[] avg = spriteAverage(quad.materialInfo().sprite());
		if (avg[3] == 0) return new double[4];
		int tint = tintOf(state, quad.materialInfo().tintIndex());
		double emphasis = quad.materialInfo().isTinted() ? 3.0 : 1.0;
		return new double[]{
				avg[0] * ARGB.red(tint) / 255.0 * emphasis,
				avg[1] * ARGB.green(tint) / 255.0 * emphasis,
				avg[2] * ARGB.blue(tint) / 255.0 * emphasis,
				avg[3] * emphasis};
	}

	private static int tintOf(BlockState state, int tintIndex) {
		if (tintIndex < 0) return 0xFFFFFFFF;
		BlockTintSource source = Minecraft.getInstance().getBlockColors().getTintSource(state, tintIndex);
		return source == null ? 0xFFFFFFFF : source.color(state);
	}

	/** Sum of r, g, b over pixels weighted by alpha, plus the total alpha weight (first frame only). */
	private static long[] spriteAverage(TextureAtlasSprite sprite) {
		return SPRITE_CACHE.computeIfAbsent(sprite, s -> {
			SpriteContents contents = s.contents();
			NativeImage image = ((SpriteContentsAccessor) contents).fireworkwand$originalImage();
			long r = 0, g = 0, b = 0, a = 0;
			int w = Math.min(contents.width(), image.getWidth()), h = Math.min(contents.height(), image.getHeight());
			for (int y = 0; y < h; y++) {
				for (int x = 0; x < w; x++) {
					int argb = image.getPixel(x, y);
					int alpha = ARGB.alpha(argb);
					if (alpha < 16) continue;
					r += (long) ARGB.red(argb) * alpha;
					g += (long) ARGB.green(argb) * alpha;
					b += (long) ARGB.blue(argb) * alpha;
					a += alpha;
				}
			}
			return new long[]{r, g, b, a};
		});
	}
}
