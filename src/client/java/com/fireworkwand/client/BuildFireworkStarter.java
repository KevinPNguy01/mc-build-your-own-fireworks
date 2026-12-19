package com.fireworkwand.client;

import com.fireworkwand.BuildShape;
import com.fireworkwand.FireworkWand;
import it.unimi.dsi.fastutil.ints.IntList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.NoRenderParticle;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleEngine;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.phys.Vec3;

/** Like vanilla's FireworkParticles.Starter, but for build-shaped explosions. */
public class BuildFireworkStarter extends NoRenderParticle {
	/** Roughly how many trail sparks one shape may add every other tick (classic style). */
	static final int TRAIL_BUDGET = 500;
	/** Show style: about how many stars of one shape streak (trail) and leave a tail as they come apart. */
	static final int STREAK_BUDGET = 400, TAIL_BUDGET = 1500;
	/**
	 * Show style: a burst further than this share of the render distance is drawn closer and smaller, the same size on
	 * screen, so fog and the far plane don't hide it (sent from up to {@link com.fireworkwand.BuildBurstPayload#RANGE}).
	 */
	static final double NEAR_SHARE = 0.7;

	public record Pending(int explosionIndex, FireworkExplosion explosion, BuildShape shape) {
	}

	/** Build sparks made since the game started (for tests). */
	private static long sparksMade;

	public static long sparksMade() {
		return sparksMade;
	}

	private final ParticleEngine engine;
	private final List<Pending> shapes;
	private final boolean playSound;
	private final boolean anyTwinkle;
	private int life;

	public BuildFireworkStarter(ClientLevel level, double x, double y, double z, List<Pending> shapes, boolean playSound) {
		super(level, x, y, z);
		this.engine = Minecraft.getInstance().particleEngine;
		this.shapes = shapes;
		this.playSound = playSound;
		int last = shapes.stream().mapToInt(Pending::explosionIndex).max().orElse(0);
		this.anyTwinkle = shapes.stream().anyMatch(p -> p.explosion().hasTwinkle());
		this.lifetime = last * 2 + 1 + (anyTwinkle ? 15 : 0);
	}

	@Override
	public void tick() {
		if (life == 0 && playSound) {
			SoundEvent sound = isFar() ? SoundEvents.FIREWORK_ROCKET_LARGE_BLAST_FAR : SoundEvents.FIREWORK_ROCKET_LARGE_BLAST;
			level.playLocalSound(x, y, z, sound, SoundSource.AMBIENT, 20.0F, 0.95F + random.nextFloat() * 0.1F, true);
		}
		// Keep vanilla's rhythm: explosion i goes off on tick 2*i.
		for (Pending p : shapes) {
			if (p.explosionIndex() * 2 == life) {
				explode(p);
			}
		}
		life++;
		if (life > lifetime) {
			if (anyTwinkle && playSound) {
				SoundEvent sound = isFar() ? SoundEvents.FIREWORK_ROCKET_TWINKLE_FAR : SoundEvents.FIREWORK_ROCKET_TWINKLE;
				level.playLocalSound(x, y, z, sound, SoundSource.AMBIENT, 20.0F, 0.9F + random.nextFloat() * 0.15F, true);
			}
			remove();
		}
	}

	private boolean isFar() {
		return Minecraft.getInstance().gameRenderer.mainCamera().position().distanceToSqr(x, y, z) >= 256.0;
	}

	/** Darkest a spark gets. Pure black sparks would vanish against the night sky. */
	static final int DARK_LIFT = 60;

	/**
	 * Fireworks give off light, so lift dark colours toward a visible dark grey. The lift fades out as colours get
	 * brighter, so bright and mid colours are left almost untouched.
	 */
	static int glow(int rgb) {
		int r = (rgb >> 16) & 0xFF, g = (rgb >> 8) & 0xFF, b = rgb & 0xFF;
		float luma = (0.299F * r + 0.587F * g + 0.114F * b) / 255.0F;
		int lift = Math.round(DARK_LIFT * (1.0F - luma) * (1.0F - luma));
		r = Math.min(255, r + lift);
		g = Math.min(255, g + lift);
		b = Math.min(255, b + lift);
		return (r << 16) | (g << 8) | b;
	}

	/**
	 * A burning star is purer and brighter than a block's average colour: saturation up by half, and the value pulled
	 * toward full. Greys stay grey.
	 */
	static int vivid(int rgb) {
		float[] hsv = java.awt.Color.RGBtoHSB((rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF, null);
		float s = Math.min(1.0F, hsv[1] * 1.5F);
		float v = 1.0F - (1.0F - hsv[2]) * 0.45F;
		return java.awt.Color.HSBtoRGB(hsv[0], s, v) & 0xFFFFFF;
	}

	private void explode(Pending pending) {
		BuildShape shape = pending.shape();
		FireworkExplosion explosion = pending.explosion();
		int count = shape.voxelCount();
		if (count == 0) return;

		// Turn the shape so its front faces this viewer: f points from the camera to the burst, r to the camera's right.
		Vec3 cam = Minecraft.getInstance().gameRenderer.mainCamera().position();
		double fx = x - cam.x, fz = z - cam.z;
		double len = Math.sqrt(fx * fx + fz * fz);
		if (len < 1.0E-3) {
			float yaw = Minecraft.getInstance().gameRenderer.mainCamera().yRot() * ((float) Math.PI / 180F);
			fx = -Math.sin(yaw);
			fz = Math.cos(yaw);
		} else {
			fx /= len;
			fz /= len;
		}
		double rx = -fz, rz = fx;

		int[] colors = new int[shape.palette().size()];
		boolean vivid = ClientConfig.colors() == ClientConfig.Colors.VIVID;
		for (int i = 0; i < colors.length; i++) {
			int c = BlockColorSampler.colorOf(shape.palette().get(i));
			colors[i] = glow(vivid ? vivid(c) : c);
		}
		IntList fades = explosion.fadeColors();

		// A far burst is drawn nearer, scaled down by the same factor: from here it looks the same.
		double bx = x, by = y, bz = z;
		float scale = shape.scale();
		boolean show = ClientConfig.style() == ClientConfig.Style.SHOW;
		if (ClientConfig.showDrawing()) {
			double dist = Math.sqrt(cam.distanceToSqr(x, y, z));
			double near = Minecraft.getInstance().options.getEffectiveRenderDistance() * 16 * NEAR_SHARE;
			if (dist > near) {
				double f = near / dist;
				bx = cam.x + (x - cam.x) * f;
				by = cam.y + (y - cam.y) * f;
				bz = cam.z + (z - cam.z) * f;
				scale *= (float) f;
			}
		}
		double cx = (shape.sizeX() - 1) / 2.0, cy = (shape.sizeY() - 1) / 2.0, cz = (shape.sizeZ() - 1) / 2.0;
		float keep = Math.min(1.0F, ClientConfig.sparksPerShape() / (float) count);
		// Scaled sparks: sized to the block spacing, and bigger when a huge build is sampled, so the shape reads as
		// solid. Vanilla sparks (the default) keep their own size: 0 tells the spark to leave it alone.
		float size = ClientConfig.sparkSize() == ClientConfig.SparkSize.SCALED
				? Math.max(0.06F, Math.min(1.2F, scale * 0.65F / (float) Math.sqrt(keep)))
				: 0;
		float trailChance = Math.min(1.0F, TRAIL_BUDGET / (count * keep));
		int rich = ClientConfig.sparks() == ClientConfig.Sparks.FESTIVAL ? 4 : 1;
		float streakChance = Math.min(1.0F, STREAK_BUDGET * rich / (count * keep));
		float tailChance = Math.min(1.0F, TAIL_BUDGET * rich / (count * keep));

		for (int i = 0; i < count; i++) {
			if (keep < 1.0F && random.nextFloat() >= keep) continue;
			double lx = (shape.x(i) - cx) * scale;
			double ly = (shape.y(i) - cy) * scale;
			double lz = (shape.z(i) - cz) * scale;
			double tx = bx + rx * lx + fx * lz;
			double ty = by + ly;
			double tz = bz + rz * lx + fz * lz;

			Particle particle = engine.createParticle(FireworkWand.BUILD_SPARK, bx, by, bz, 0, 0, 0);
			if (!(particle instanceof BuildSparkParticle spark)) return; // group is full
			sparksMade++;
			Integer fade = fades.isEmpty() ? null : fades.getInt(random.nextInt(fades.size()));
			spark.configure(tx, ty, tz, size, colors[shape.paletteIndex(i)], fade, explosion.hasTrail(), explosion.hasTwinkle(), trailChance);
			if (show) {
				spark.show(explosion.hasTrail() && random.nextFloat() < streakChance, random.nextFloat() < tailChance);
			}
		}

		int flash = colors.length > 0 ? colors[0] : 0xFFFFFF;
		engine.createParticle(ColorParticleOption.create(ParticleTypes.FLASH, flash), bx, by, bz, 0, 0, 0);
	}
}
