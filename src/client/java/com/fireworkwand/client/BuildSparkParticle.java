package com.fireworkwand.client;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.SimpleAnimatedParticle;
import net.minecraft.client.particle.SingleQuadParticle;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.renderer.state.level.QuadParticleRenderState;
import net.minecraft.core.particles.ParticleTypes;

/**
 * One block of a build in the sky. Flies out from the burst centre to its spot in the shape, holds it,
 * then drops and fades like a vanilla spark. Trail and twinkle behave as in vanilla.
 */
public class BuildSparkParticle extends SingleQuadParticle {
	static final int BURST_TICKS = 10;
	static final int HOLD_TICKS = 22;
	static final int FALL_TICKS = 28;

	private final SpriteSet sprites;
	private double startX, startY, startZ, targetX, targetY, targetZ;
	private int color;
	private boolean trail, twinkle, hasFade;
	private int fadeColor;
	private float trailChance;
	private float baseSize;
	private int holdEnd;

	public BuildSparkParticle(ClientLevel level, double x, double y, double z, SpriteSet sprites) {
		super(level, x, y, z, sprites.first());
		this.sprites = sprites;
		this.hasPhysics = false;
		this.gravity = 0;
		this.friction = 1;
		this.xd = this.yd = this.zd = 0;
	}

	void configure(double tx, double ty, double tz, float size, int rgb, Integer fadeRgb, boolean trail, boolean twinkle, float trailChance) {
		this.startX = this.x;
		this.startY = this.y;
		this.startZ = this.z;
		this.targetX = tx;
		this.targetY = ty;
		this.targetZ = tz;
		this.baseSize = size;
		this.quadSize = size;
		this.color = rgb;
		setColor(((rgb >> 16) & 0xFF) / 255.0F, ((rgb >> 8) & 0xFF) / 255.0F, (rgb & 0xFF) / 255.0F);
		this.alpha = 0.99F;
		if (fadeRgb != null) {
			this.hasFade = true;
			this.fadeColor = fadeRgb;
		}
		this.trail = trail;
		this.twinkle = twinkle;
		this.trailChance = trailChance;
		this.holdEnd = BURST_TICKS + HOLD_TICKS + random.nextInt(6);
		this.lifetime = holdEnd + FALL_TICKS + random.nextInt(8);
		setSpriteFromAge(sprites);
	}

	@Override
	protected SingleQuadParticle.Layer getLayer() {
		return SingleQuadParticle.Layer.TRANSLUCENT;
	}

	@Override
	public int getLightCoords(float a) {
		return 15728880; // full bright, like vanilla sparks
	}

	@Override
	public void tick() {
		this.xo = this.x;
		this.yo = this.y;
		this.zo = this.z;
		if (this.age++ >= this.lifetime) {
			remove();
			return;
		}

		if (age <= BURST_TICKS) {
			double t = age / (double) BURST_TICKS;
			double e = 1 - Math.pow(1 - t, 3); // fast out, settle in
			this.x = startX + (targetX - startX) * e;
			this.y = startY + (targetY - startY) * e;
			this.z = startZ + (targetZ - startZ) * e;
		} else if (age <= holdEnd) {
			this.x = targetX;
			this.y = targetY - (age - BURST_TICKS) * 0.003; // the faintest sag while it hangs
			this.z = targetZ;
		} else {
			if (age == holdEnd + 1) {
				this.xd = (random.nextDouble() - 0.5) * 0.02;
				this.zd = (random.nextDouble() - 0.5) * 0.02;
				this.yd = 0;
			}
			this.yd -= 0.008;
			this.xd *= 0.96;
			this.zd *= 0.96;
			this.x += xd;
			this.y += yd;
			this.z += zd;
			float fall = (age - holdEnd) / (float) (lifetime - holdEnd);
			this.alpha = 0.99F * (1 - fall);
			this.quadSize = baseSize * (1 - 0.4F * fall);
			if (hasFade) {
				this.rCol += (((fadeColor >> 16) & 0xFF) / 255.0F - rCol) * 0.2F;
				this.gCol += (((fadeColor >> 8) & 0xFF) / 255.0F - gCol) * 0.2F;
				this.bCol += ((fadeColor & 0xFF) / 255.0F - bCol) * 0.2F;
			}
		}
		setBoundingBox(getBoundingBox().move(x - xo, y - yo, z - zo));
		setSpriteFromAge(sprites);

		if (trail && age < holdEnd && age % 2 == 0 && random.nextFloat() < trailChance) {
			spawnTrailSpark();
		}
	}

	private void spawnTrailSpark() {
		Particle p = Minecraft.getInstance().particleEngine.createParticle(ParticleTypes.FIREWORK, x, y, z, 0, 0, 0);
		if (p instanceof SimpleAnimatedParticle spark) {
			spark.setColor(color);
			if (hasFade) spark.setFadeColor(fadeColor);
			spark.setLifetime(18 + random.nextInt(8)); // a short, fading spark, like vanilla's half-life trail
			spark.scale(Math.max(0.5F, Math.min(1.5F, baseSize / 0.15F)));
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
