package com.fireworkwand.mixin;

import com.fireworkwand.FireworkWand;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Vanilla only sends firework rockets to players within 4 chunks (64 blocks). A build can be 50+ blocks across
 * in the sky, so you need to stand further back to see all of it: rockets carrying build stars are tracked
 * from 10 chunks (still capped by the server's view distance). Other fireworks are unchanged.
 */
@Mixin(ChunkMap.class)
public class ChunkMapMixin {
	private static final int BUILD_ROCKET_TRACKING_CHUNKS = 10;

	@ModifyExpressionValue(method = "addEntity",
			at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/EntityType;clientTrackingRange()I"))
	private int fireworkwand$widerRangeForBuildRockets(int original, @Local(argsOnly = true) Entity entity) {
		if (entity instanceof FireworkRocketEntity rocket && rocket.getItem().has(FireworkWand.BUILD_SHAPES)) {
			return Math.max(original, BUILD_ROCKET_TRACKING_CHUNKS);
		}
		return original;
	}
}
