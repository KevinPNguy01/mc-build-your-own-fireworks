package com.fireworkwand.client;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.SimpleAnimatedParticle;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.renderer.state.level.QuadParticleRenderState;
import net.minecraft.world.phys.Vec3;
import com.fireworkwand.FireworkWand;

/**
 * One block of a build in the sky.
 *
 * <p>Classic style: moves, fades and twinkles exactly like a vanilla firework spark
 * ({@code FireworkParticles.SparkParticle}). Its starting speed is picked so that vanilla's friction brings it to rest on
 * its spot in the shape.
 *
 * <p>Show style ({@link #show}): the star coasts out to its spot (air drag on a fast star goes with its speed squared,
 * so it slows hard at first and then drifts), holds the shape for a few seconds, then comes apart: each star leaves a
 * short tail and goes out at its own moment, so the shape thins out in place. Trail stars streak until they go out.
 *
 * <p>It is vanilla-sized unless the player switched to scaled sparks ({@link ClientConfig}); in the show style a far
 * spark is never drawn smaller than {@link #MIN_PIXELS} pixels across.
 */
public class BuildSparkParticle extends SimpleAnimatedParticle {
	/** Vanilla spark friction: speed is multiplied by this every tick. */
	static final float FRICTION = 0.91F;
	/** Vanilla spark gravity (times 0.04 blocks per tick per tick). */
	static final float GRAVITY = 0.1F;

	/** Show style: how long a star burns, in ticks. */
	static final int SHOW_LIFE = 96;
	/** Show style: how hard a star is thrown (how much faster than drag alone would need) and when it nears its spot. */
	static final double COAST = 3.0;
	static final int COAST_TICKS = 30;
	/** Show style: stars start coming apart from this share of their life, over the next fifth of it. */
	static final double DISSOLVE_AT = 0.7;
	/** Show style: ticks of tail as a star comes apart (a trail star streaks for as long as it burns). */
	static final int DISSOLVE_TAIL = 6;
	/** Show style: how long a piece of tail glows, in ticks. */
	static final int DISSOLVE_TAIL_LIFE = 6, STREAK_LIFE = 14;
	/** Show style: far sparks are drawn at least this many pixels across. */
	static final float MIN_PIXELS = 2.0F;

	private boolean trail, twinkle, scaledSize;
	private Integer fadeColor;
	private float trailChance;

	// show style
	private boolean show;
	/** Drag: each tick the speed v becomes v / (1 + k v). */
	private double drag;
	private int dissolveTick = -1;
	/** Ticks left to leave a tail, and how long each piece of it glows. */
	private int tailTicks, tailLife;
	/** A trail star, and where it left its last piece of tail. */
	private boolean streak;
	private double tailX, tailY, tailZ;
	/** A piece of tail: still, holding its brightest sprite, fading out over {@link #tailLife} ticks. */
	private boolean isTail;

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

	/**
	 * Switches a configured spark to the show style. {@code streak}: it leaves a streak until it goes out (a trail
	 * star); {@code tail}: it leaves a short tail as it comes apart. Both are rationed per shape by the caller.
	 */
	void show(boolean streak, boolean tail) {
		double v = Math.sqrt(xd * xd + yd * yd + zd * zd);
		int life = (int) Math.round(SHOW_LIFE * (0.9 + 0.2 * random.nextDouble()));
		this.show = true;
		this.gravity = 0;
		this.friction = 1;
		if (v > 1.0E-6) {
			// configure() aimed it with speed (target - here) * (1 - 0.91): the way to its spot is v / 0.09. Under
			// dv/dt = -k v^2 a star covers ln(1 + k v0 t) / k, so pick k and v0 that reach the spot at COAST_TICKS.
			double way = v / (1 - FRICTION);
			this.drag = Math.log(1 + COAST * COAST_TICKS) / way;
			double f = COAST / drag / v;
			xd *= f;
			yd *= f;
			zd *= f;
		}
		this.dissolveTick = (int) Math.round(life * (DISSOLVE_AT + 0.2 * random.nextDouble()));
		this.lifetime = dissolveTick + (int) Math.round(life * 0.25 * (0.9 + 0.2 * random.nextDouble()));
		if (!tail) this.dissolveTick = -1;
		if (streak) {
			this.streak = true;
			this.dissolveTick = -1;
			this.tailTicks = lifetime;
			this.tailLife = STREAK_LIFE;
			this.tailX = x;
			this.tailY = y;
			this.tailZ = z;
		}
	}

	@Override
	public void tick() {
		if (isTail) {
			xo = x;
			yo = y;
			zo = z;
			if (++age >= tailLife) {
				remove();
			} else {
				setAlpha(0.99F * (1 - 0.85F * age / (float) tailLife));
			}
			return;
		}
		if (show) {
			double v = Math.sqrt(xd * xd + yd * yd + zd * zd);
			double f = 1 / (1 + drag * v);
			xd *= f;
			yd *= f;
			zd *= f;
			if (age == dissolveTick) {
				tailTicks = DISSOLVE_TAIL;
				tailLife = DISSOLVE_TAIL_LIFE;
			}
		}
		super.tick();
		if (show) {
			if (tailTicks > 0 && isAlive()) {
				tailTicks--;
				leaveTail();
			}
			return;
		}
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

	/** Dim, still copies along the way this star moved in the last tick (a trail star: since its last piece of tail). */
	private void leaveTail() {
		double fromX = streak ? tailX : xo, fromY = streak ? tailY : yo, fromZ = streak ? tailZ : zo;
		double dx = x - fromX, dy = y - fromY, dz = z - fromZ;
		double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
		if (len < 1.0E-3) return;
		float size = quadSize * 0.6F;
		double step = Math.max(size * 2, minHalfSize(x, y, z) * 1.6);
		// A streak goes on long after its star has slowed down: wait until there is room for the next piece, so thousands
		// of pieces don't pile up on each other and use up the particle limit.
		if (streak && len < step) return;
		tailX = x;
		tailY = y;
		tailZ = z;
		int n = (int) Math.min(6, Math.ceil(len / step));
		for (int i = 1; i <= n; i++) {
			double f = i / (double) n;
			Particle p = Minecraft.getInstance().particleEngine.createParticle(FireworkWand.BUILD_SPARK,
					fromX + dx * f, fromY + dy * f, fromZ + dz * f, 0, 0, 0);
			if (!(p instanceof BuildSparkParticle copy)) return; // no room
			copy.isTail = true;
			copy.age = 0;
			copy.tailLife = Math.max(2, tailLife + (int) (random.nextFloat() * tailLife * 0.5F) - (int) ((1 - f) * 2));
			copy.xd = copy.yd = copy.zd = 0;
			copy.quadSize = size;
			copy.scaledSize = true;
			copy.setColor(rCol * 0.55F, gCol * 0.55F, bCol * 0.55F);
			copy.setAlpha(0.99F);
		}
	}

	/** Half the width of a spark {@link #MIN_PIXELS} pixels across at (x, y, z), on this player's screen. */
	static double minHalfSize(double x, double y, double z) {
		Minecraft mc = Minecraft.getInstance();
		Vec3 cam = mc.gameRenderer.mainCamera().position();
		double dist = Math.sqrt(cam.distanceToSqr(x, y, z));
		double fov = Math.toRadians(mc.options.fov().get());
		double h = Math.max(1, mc.getWindow().getHeight());
		return dist * MIN_PIXELS * Math.tan(fov / 2) / h;
	}

	@Override
	public float getQuadSize(float partialTicks) {
		float size = super.getQuadSize(partialTicks);
		if (!show && !isTail) return size;
		return (float) Math.max(size, minHalfSize(x, y, z));
	}

	@Override
	public void extract(QuadParticleRenderState state, Camera camera, float partialTickTime) {
		// Vanilla twinkle: after the first third of its life, blink on and off every few ticks.
		if (!twinkle || age < lifetime / 3 || (age + lifetime) / 3 % 2 == 0) {
			super.extract(state, camera, partialTickTime);
		}
	}
}
