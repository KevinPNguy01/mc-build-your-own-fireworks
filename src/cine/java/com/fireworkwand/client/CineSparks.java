package com.fireworkwand.client;

import com.fireworkwand.FireworkWand;
import net.minecraft.client.Minecraft;
import net.minecraft.client.particle.Particle;

/**
 * Rising-shell sparks for the cinematic renderer. Lives in the mod's client package so it can use
 * {@link BuildSparkParticle#configure}, which the mod keeps package-private.
 */
public final class CineSparks {
	private CineSparks() {
	}

	/** One still spark at (x, y, z) that lives for {@code life} ticks, fading over the second half. */
	public static BuildSparkParticle spark(double x, double y, double z, float size, int rgb, int life) {
		Particle p = Minecraft.getInstance().particleEngine.createParticle(FireworkWand.BUILD_SPARK, x, y, z, 0, 0, 0);
		if (p instanceof BuildSparkParticle spark) {
			spark.configure(x, y, z, size, rgb, null, false, false, 0);
			spark.setLifetime(life);
			return spark;
		}
		return null;
	}
}
