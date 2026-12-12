package com.fireworkwand.client;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.SimpleAnimatedParticle;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.renderer.state.level.QuadParticleRenderState;
import com.fireworkwand.FireworkWand;

/**
 * One block of a build in the sky. Moves, fades and twinkles exactly like a vanilla firework spark
 * ({@code FireworkParticles.SparkParticle}). Its starting speed is picked so that vanilla's friction brings it to rest
 * on its spot in the shape. It is vanilla-sized unless the player switched to scaled sparks ({@link ClientConfig}).
 */
public class BuildSparkParticle extends SimpleAnimatedParticle {
	/** Vanilla spark friction: speed is multiplied by this every tick. */
	static final float FRICTION = 0.91F;
	/** Vanilla spark gravity (times 0.04 blocks per tick per tick). */
	static final float GRAVITY = 0.1F;

	private boolean trail, twinkle, scaledSize;
	private Integer fadeColor;
	private float trailChance;

	public BuildSparkParticle(ClientLevel level, double x, double y, double z, SpriteSet sprites) {
		super(level, x, y, z, sprites, GRAVITY);
		this.friction = FRICTION;
		// Vanilla sparks collide with blocks. A shape can have thousands of sparks, so we skip that.
		this.hasPhysics = false;
		this.quadSize *= 0.75F; // vanilla spark size
		this.lifetime = 48 + this.random.nextInt(12);
		this.alpha = 0.99F;
		setSpriteFromAge(sprites);
	}

	/**
	 * Sends the spark from the burst centre toward (tx, ty, tz). With friction f, a spark launched at speed v travels
	 * v / (1 - f) in total, so launching at offset * (1 - f) makes it come to rest on the target, apart from the slow
	 * vanilla drop from gravity, which moves the whole shape together. A size of 0 keeps the vanilla spark size.
	 */
	void configure(double tx, double ty, double tz, float size, int rgb, Integer fadeRgb, boolean trail, boolean twinkle, float trailChance) {
		this.xd = (tx - this.x) * (1 - FRICTION);
		this.yd = (ty - this.y) * (1 - FRICTION);
		this.zd = (tz - this.z) * (1 - FRICTION);
		if (size > 0) {
			this.quadSize = size;
			this.scaledSize = true;
		}
		setColor(rgb);
		if (fadeRgb != null) {
			this.fadeColor = fadeRgb;
			setFadeColor(fadeRgb);
		}
		this.trail = trail;
		this.twinkle = twinkle;
		this.trailChance = trailChance;
	}

	@Override
	public void tick() {
		super.tick();
		// Vanilla trail: every other tick for the first half of its life, leave a still copy that starts half-aged.
		if (trail && age < lifetime / 2 && (age + lifetime) % 2 == 0 && random.nextFloat() < trailChance) {
			Particle p = Minecraft.getInstance().particleEngine.createParticle(FireworkWand.BUILD_SPARK, x, y, z, 0, 0, 0);
			if (p instanceof BuildSparkParticle copy) {
				if (scaledSize) copy.quadSize = quadSize; // vanilla copies keep their own random size
				copy.setColor(rCol, gCol, bCol);
				copy.age = copy.lifetime / 2;
				if (fadeColor != null) {
					copy.fadeColor = fadeColor;
					copy.setFadeColor(fadeColor);
				}
				copy.twinkle = twinkle;
			}
		}
	}

	@Override
	public void extract(QuadParticleRenderState state, Camera camera, float partialTickTime) {
		// Vanilla twinkle: after the first third of its life, blink on and off every few ticks.
		if (!twinkle || age < lifetime / 3 || (age + lifetime) / 3 % 2 == 0) {
			super.extract(state, camera, partialTickTime);
		}
	}
}
