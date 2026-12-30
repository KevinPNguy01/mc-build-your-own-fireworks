package com.fireworkwand.cine;

import com.fireworkwand.BuildShape;
import com.fireworkwand.client.BuildFireworkStarter;
import com.fireworkwand.client.ClientConfig;
import com.fireworkwand.client.CineSparks;
import com.fireworkwand.cine.mixin.ParticleAccessor;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.component.FireworkExplosion;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Dev-only cinematic renderer. Reads a shot list (JSON), opens the world, and for each shot: sets the time, puts the
 * camera on a keyframed spline, launches build-firework shells on a timeline and saves every frame at the shot's
 * frame rate. The game runs in slow motion ({@code /tick rate}) so frames land on exact times however slow the
 * shaders render; all motion is driven by game time, so the saved frames play back at real speed.
 *
 * <p>Log lines are tagged {@code FW-CINE}; the last is {@code FW-CINE DONE}.
 */
public final class Cine implements ClientModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("FW-CINE");
	private static Cine instance;

	public record Pose(double x, double y, double z, float yaw, float pitch, float fov) {
	}

	private record Key(double t, double[] p, double[] look, double fov) {
	}

	/**
	 * One shell on the timeline.
	 *
	 * @param star   star size in blocks (up close; far stars are kept {@code minPx} pixels wide)
	 * @param streak ticks each star leaves a glowing tail behind it (0: no tail)
	 */
	private record Shell(double t, double[] at, double[] from, double rise, BuildShape shape, IntArrayList fades,
			boolean trail, boolean twinkle, float star, int rocketColor, int streak, int streakLife, Look look) {
	}

	/**
	 * How a shell's stars behave beyond the mod's defaults.
	 *
	 * @param life  star lifetime in ticks (0: the mod's), each star varies by +-10%
	 * @param drag  per-tick velocity kept (0: the mod's 0.91); higher opens the shell more slowly
	 * @param grav  gravity multiplier (1: the mod's)
	 * @param hex   exact colour per palette index, or -1 to keep the block's colour (null: none)
	 * @param henka colour changes per palette index: rows of {tick, rgb} (null: none)
	 * @param tail  how many ticks the rising rocket's trail lasts
	 * @param rocketSize size of the rising rocket's head in blocks (its trail is 60% of it)
	 * @param coast  air drag instead of the mod's friction (0: off). Drag grows with speed, so a star brakes hard at
	 *               first and then keeps creeping outward for its whole life, as real stars do, instead of stopping.
	 *               With n ticks gone a star has covered ln(1 + coast n) / ln(1 + coast coastTicks) of its way to
	 *               the point the mod aimed it at.
	 * @param coastTicks ticks a coasting star takes to reach the point the mod aimed it at
	 * @param sinkAfter share of a coasting star's life before gravity takes hold: until then it only radiates out, so the
	 *                  shell droops at the end instead of sagging as soon as the stars slow
	 * @param sinkMax   fastest a coasting star sinks, blocks per tick. Its fall is kept apart from the air drag on its
	 *                  outward motion (drag on the whole speed ate the outward part once it fell, so it dropped straight
	 *                  down), and stays slower than that outward drift: it curves down, never plummets.
	 * @param dissolveAt share of a coasting star's life after which a shaped shell starts to come apart. Each star
	 *                   starts at its own moment over the next fifth of the life (all at once reads as the shape
	 *                   suddenly turning to rain), keeps its slow outward drift (never a fresh push, which reads as a
	 *                   second burst), grows a tail dissolveTail ticks long, only then may sink (if sinkMax > 0), at its own speed
	 *                   (half to one and a half times sinkMax), and burns out a quarter of the life later, so the
	 *                   shape thins and droops away over a second or two (0: off)
	 * @param streakGap  how far apart a streaking star's tail sparks are, in tail spark sizes (they touch at 2): a huge
	 *                   burst has half a million of them otherwise
	 * @param dissolveOver ticks that set how long a shaped shell takes to come apart: its stars let go over a fifth of
	 *                   it and burn for a quarter of it more (never more than the shell's own life)
	 */
	private record Look(int life, float drag, float grav, int[] hex, int[][][] henka, int tail, float rocketSize, float coast,
			int coastTicks, float sinkAfter, float sinkMax, float dissolveAt, int dissolveTail, float streakGap,
			int dissolveOver) {
		/** The same look for a copy of the shell drawn f times as big (nearer): it falls f times as fast. */
		Look scaled(float f) {
			return new Look(life, drag, grav * f, hex, henka, tail, rocketSize, coast, coastTicks, sinkAfter, sinkMax * f,
					dissolveAt, dissolveTail, streakGap, dissolveOver);
		}
	}

	/** A star that draws a tail: where it was last tick, and for how many more ticks it streaks. */
	private static final class Streak {
		final com.fireworkwand.client.BuildSparkParticle spark;
		final int rgb;
		final int life;
		final float gap;
		int ticksLeft;
		double lx, ly, lz;
		boolean started;

		Streak(com.fireworkwand.client.BuildSparkParticle spark, int rgb, int ticks, int life, float gap) {
			this.spark = spark;
			this.gap = gap;
			this.rgb = rgb;
			this.ticksLeft = ticks;
			this.life = life;
		}
	}

	private record Shot(String name, double duration, int time, List<Key> keys, List<Shell> shells, List<Double> stills, float minPx,
			double proxyBeyond, float maxPx, Demo demo) {
	}

	private final List<Shot> shots = new ArrayList<>();
	/** Boxes (x1 y1 z1 x2 y2 z2) whose trees are removed from the cinematic world copy before filming. */
	private final List<int[]> clearTrees = new ArrayList<>();
	/** Set dressing for the filming copy: clear boxes, paint discs, rings and boxes. */
	private final List<JsonObject> dress = new ArrayList<>();
	/** Shells further than this are drawn as scaled-down copies on the same line of sight (far-plane and fog limits). */
	private double proxyBeyond = 900;
	/** Largest a star may look, in pixels at 1080p, however close it is: fly-throughs stay see-through. */
	private float maxPx = 8;
	private String world = "tokyo23-cine";
	private int fps = 24;
	private int tps = 4;
	private int settleTicks = 20 * 25;
	private int cap = 250_000;
	private int peakParticles;

	/** Particles alive now: the last number of the engine's debug count ("SQ n T n"). */
	private static int particleTotal(Minecraft mc) {
		String s = String.valueOf(mc.particleEngine.countParticles()).trim();
		try {
			return Integer.parseInt(s.substring(s.lastIndexOf(' ') + 1));
		} catch (NumberFormatException ex) {
			return 0;
		}
	}
	private float minPx = 2.0F;
	private Path out;

	private int phase;
	private int ticks;
	private int stableChecks;
	private boolean rollReset;
	private int lastChunkCount = -1;

	/** Sodium's own check that every visible section is built (Sodium is not a compile dependency). */
	private static boolean terrainComplete() {
		try {
			Class<?> c = Class.forName("net.caffeinemc.mods.sodium.client.render.SodiumWorldRenderer");
			Object r = c.getMethod("instanceNullable").invoke(null);
			return r == null || (boolean) c.getMethod("isTerrainRenderComplete").invoke(r);
		} catch (ReflectiveOperationException e) {
			return true;
		}
	}

	/**
	 * Pieces of terrain Sodium is drawing. Once the chunks are in it finds and builds what can be seen a wave at a time,
	 * for 10 s or more past 32 chunks, and calls itself complete between the waves: only when this has stopped growing is
	 * it all there. (Filming on "complete" alone left out most of the Skytree, 1400 blocks away.)
	 */
	private static int drawnSections() {
		try {
			Class<?> c = Class.forName("net.caffeinemc.mods.sodium.client.render.SodiumWorldRenderer");
			Object r = c.getMethod("instanceNullable").invoke(null);
			return r == null ? 0 : (int) c.getMethod("getVisibleChunkCount").invoke(r);
		} catch (ReflectiveOperationException e) {
			return 0;
		}
	}

	private int mostDrawn;
	/** Half-second checks in a row without anything new to draw. */
	private int drawnChecks;

	/** Blocks between the stops made along the camera path before filming, and the shortest settle, in ticks. */
	private static final double TOUR_STEP = 64;
	private static final int SETTLE_MIN = 160;
	/** -Pfwcine.mode=load goes through the shots and loads each one, without filming: to time or test the loading. */
	private static final boolean LOAD_ONLY = "load".equals(System.getProperty("fwcine.mode"));
	/** Checks in a row that found nothing left to load; stops to make along this shot's path (1: only its start). */
	private int calmChecks;
	private int tourVisits = 1;

	/** Stops along the camera path: one every TOUR_STEP blocks it travels over the ground, at most half the settle time. */
	private int tourStops() {
		double way = 0;
		Pose last = poseAt(0);
		for (int i = 1; i <= 64; i++) {
			Pose p = poseAt(shot.duration * i / 64);
			way += Math.hypot(p.x() - last.x(), p.z() - last.z());
			last = p;
		}
		if (way < TOUR_STEP / 4) return 1; // less than a chunk
		return Math.max(1, Math.min(settleTicks / 2 / 40, 1 + (int) Math.ceil(way / TOUR_STEP)));
	}

	/**
	 * Work Distant Horizons still has queued or running that changes the picture: turning chunks into distant scenery and
	 * loading it for drawing. 0 without the mod (it is not a compile dependency), -1 if it cannot be read.
	 */
	private static int distantTasks() {
		int n = distantTasks("getRenderLoadingExecutor", "getChunkToLodBuilderExecutor"), reading = distantTasks("getFileHandlerExecutor");
		// (one reading task runs all the time, whether there is anything to read or not)
		return n < 0 || reading < 0 ? -1 : n + Math.max(0, reading - 1);
	}

	private static int distantTasks(String... queues) {
		Class<?> pools;
		try {
			pools = Class.forName("com.seibel.distanthorizons.core.util.threading.ThreadPoolUtil");
		} catch (ClassNotFoundException e) {
			return 0;
		}
		try {
			int n = 0;
			for (String get : queues) {
				Object pool = pools.getMethod(get).invoke(null);
				if (pool == null) continue;
				n += (int) pool.getClass().getMethod("getQueueSize").invoke(pool);
				n += (int) pool.getClass().getMethod("getRunningTaskCount").invoke(pool);
			}
			return n;
		} catch (ReflectiveOperationException | LinkageError e) {
			return -1;
		}
	}

	private int shotIndex = -1;
	private Shot shot;
	private boolean running;
	private int shotTicks;
	private int nextShell;
	private int nextFrame;
	private int saved;
	private int skipped;
	private int nextStill;
	private Pose pose;
	private double frameTime;
	private Object lastPrompt;
	private Shell exploding;
	/** Bursts still lighting the scene, newest last, and the one being made right now. */
	private final List<Glow> glows = new ArrayList<>();
	private Glow glowing;
	/** Which burst each star belongs to, so the sparks it leaves behind (trails, tails) light with it. */
	private final Map<com.fireworkwand.client.BuildSparkParticle, Glow> sparkGlow = new java.util.IdentityHashMap<>();
	/** The burst of the star ticking right now: a spark made meanwhile is its trail. */
	private Glow tickingGlow;
	/** A rising rocket's light, as many fresh stars (its head and glittering tail). */
	private static final double ROCKET_STARS = 15;

	/**
	 * Smoke each burst leaves where its stars flew: it fills their sphere, then spreads (about SMOKE_SPREAD blocks^2 per
	 * second), drifts on the wind, is drawn out along it and thins out over about SMOKE_LIFE seconds, each cloud in its
	 * own way. Lit by the bursts and faintly by the city.
	 */
	private static final class Smoke {
		final double x, y, z, born, mass, size0;
		final Glow glow;
		/** Its own ways, fixed from where and when it was made (the same in every render): how fast it spreads, how long
		 * it lasts, how much there is, how it drifts and how much the wind draws it out, and its wisps. */
		final double spreadRate, life, vx, vy, vz, stretchRate, seed;
		/** Widest its stars have spread (the smoke stays where they went). */
		double spreadMax;

		/** radius: how far the shell's stars reach, in blocks (a small shell's smoke spreads more slowly). */
		Smoke(double[] at, double born, double mass, double size0, double radius, Glow glow) {
			x = at[0];
			y = at[1];
			z = at[2];
			this.born = born;
			this.size0 = size0;
			this.glow = glow;
			double h = x * 0.0137 + z * 0.0291 + born * 0.173;
			seed = 100 * frac(h);
			// the air's swirls that widen a puff are about as big as the puff, so a small one spreads more slowly
			// (Richardson's 4/3 law): SMOKE_SPREAD for a typical shell, SMOKE_SHELL_REF wide
			double bySize = Math.max(0.1, Math.min(1.5, Math.pow(2 * radius / SMOKE_SHELL_REF, 4.0 / 3)));
			spreadRate = SMOKE_SPREAD * bySize * (0.6 + 0.9 * frac(h * 7.31 + 0.13));
			life = SMOKE_LIFE * (0.7 + 0.7 * frac(h * 3.17 + 0.51));
			this.mass = mass * (0.7 + 0.6 * frac(h * 5.93 + 0.77));
			// the wind, a little faster or slower for this cloud, with a gust across it, and a slight rise or sink
			double along = 0.8 + 0.4 * frac(h * 2.41 + 0.29), across = 0.5 * (2 * frac(h * 4.67 + 0.61) - 1);
			double wl = Math.hypot(WIND[0], WIND[2]);
			vx = WIND[0] * along - WIND[2] / wl * across;
			vz = WIND[2] * along + WIND[0] / wl * across;
			vy = WIND[1] + 0.3 * (frac(h * 6.11 + 0.37) - 0.3);
			stretchRate = 0.035 * (0.6 + 0.8 * frac(h * 8.23 + 0.43));
		}
	}

	private final List<Smoke> smokes = new ArrayList<>();
	private static final double[] WIND = {1.5, 0, 0.6};
	private static final double SMOKE_SPREAD = 50, SMOKE_LIFE = 40;
	/** How much smoke a shell leaves (-Pfwcine.smoke). */
	/**
	 * -Pfwcine.modonly=true films what the mod itself does with each shell: every film-only change is left out (exact
	 * and changing colours, star size, coasting, sinking, streaks, burn time, the larger spark and particle caps, the
	 * minimum on-screen size, light and smoke). Exact colours go to the nearest of the common coloured blocks, as a
	 * player would pick them. Bursts are still filmed beyond the 160 blocks a build-star rocket is seen from in game.
	 */
	public static final boolean MOD_ONLY = Boolean.getBoolean("fwcine.modonly");

	private static final double SMOKE = Double.parseDouble(System.getProperty("fwcine.smoke", MOD_ONLY ? "0" : "1100"));
	private static final boolean SMOKE_LOG = Boolean.getBoolean("fwcine.smokelog");
	/** Width of a shell that leaves the standard amount of smoke, in blocks (a typical round shell in this film). */
	private static final double SMOKE_SHELL_REF = 225;
	/** Most bursts lit at once so far in this shot (logged as it grows). */
	private int mostLit;

	/**
	 * Light on surfaces, at 1 block, from a burst of STARS_REF fresh white stars (-Pfwcine.light). A burst gives light
	 * in proportion to how many stars it has and how much of each one still glows, levelling off toward STARS_FULL
	 * for the densest shapes (thousands of stars), which would otherwise wash the whole frame out.
	 */
	private static final double LIGHT = Double.parseDouble(System.getProperty("fwcine.light", MOD_ONLY ? "0" : "40000"));
	private static final double STARS_REF = 400, STARS_FULL = 1200;
	/**
	 * How much of a fresh star's light the vanilla spark sprite gives at each step of its life (spark_7 down to
	 * spark_0: it shrinks to a dot), from the sprites' own pixels.
	 */
	private static final double[] SPRITE_GLOW = {1.0, 1.01, 1.0, 1.02, 0.81, 0.56, 0.37, 0.24};
	/**
	 * A flash as a shell bursts, as a share of LIGHT, fading over FLASH_FADE seconds (-Pfwcine.flash; off: it read as a
	 * glitch, a hot white ball for a few frames before the stars showed).
	 */
	private static final double FLASH = Double.parseDouble(System.getProperty("fwcine.flash", "0"));
	private static final double FLASH_FADE = 0.4;
	/**
	 * A burst's light comes up over RISE seconds, fast at first and easing in, as its stars catch and spread and the
	 * smoke around them lights up (filmed shows brighten over a second or two, not in a frame).
	 */
	private static final double RISE = 1.2;
	/** Narrowest a burst's light is, in blocks (narrower, the glow around it was a hot point). */
	private static final double LIGHT_MIN_WIDTH = 8;
	/** A burst's light comes up at once but falls no faster than this (seconds to 1/e): it follows its stars down. */
	private static final double RELEASE = 0.15;

	/** A burst lighting the city: its real centre (never the pulled-in copy), its size, its stars and when it went off. */
	private static final class Glow {
		/** Real centre; where its stars were drawn (pulled in toward the camera, `scale` times as big). */
		final double x, y, z, px, py, pz, scale;
		final double born;
		/** Its stars, then the trail sparks they leave; how many stars it opened with. */
		final List<com.fireworkwand.client.BuildSparkParticle> sparks = new ArrayList<>();
		int stars;
		/** The light last handed to the shader, and when; where it was and how wide (kept as its last stars go out). */
		double r, g, b, at = -1, lx, ly, lz, lw = 3;

		Glow(double[] at, double[] drawnAt, double scale, double born) {
			x = at[0];
			y = at[1];
			z = at[2];
			px = drawnAt[0];
			py = drawnAt[1];
			pz = drawnAt[2];
			this.scale = scale;
			this.born = born;
		}
	}
	private final List<Streak> streaks = new ArrayList<>();
	/** Stars under air drag (Look.coast). */
	private final Map<com.fireworkwand.client.BuildSparkParticle, Coast> coasting = new java.util.IdentityHashMap<>();

	/**
	 * A coasting star: its outward velocity under air drag (constant k), and its fall, kept apart: from tick `onset` of
	 * its life it sinks faster by `pull` each tick, up to `sinkMax`.
	 */
	private static final class Coast {
		final double k;
		double sinkMax;
		int onset;
		double ox, oy, oz, pull, sink;
		/** Coming apart (Look.dissolveAt): at this tick of its life it grows a tail and gets its own sinking speed. */
		int dissolveTick = -1, tail;
		double pullScale = 1;

		Coast(double k, int onset, double sinkMax, double ox, double oy, double oz) {
			this.k = k;
			this.onset = onset;
			this.sinkMax = sinkMax;
			this.ox = ox;
			this.oy = oy;
			this.oz = oz;
		}
	}
	/**
	 * Tail copies. The spark sprite darkens frame by frame as a particle ages, and a dim star is darker than bright
	 * cloud behind it (dark spokes once tails are a few pixels wide). So each copy stays on its first, brightest
	 * frame, fades by transparency instead, and is removed when its time is up.
	 */
	private final List<Tail> tails = new ArrayList<>();

	private record Tail(com.fireworkwand.client.BuildSparkParticle spark, int born, int life) {
	}
	/** Stars whose colour changes as they burn, with their schedule. */
	private final Map<com.fireworkwand.client.BuildSparkParticle, int[][]> henka = new java.util.IdentityHashMap<>();
	/** The palette index of the star the exploding shell is making right now. */
	private int palette;
	private final Map<Shell, double[]> rocketLast = new HashMap<>();

	@Override
	public void onInitializeClient() {
		if (!Boolean.getBoolean("fwcine.enabled")) return;
		instance = this;
		try {
			load(Path.of(System.getProperty("fwcine.shots")));
		} catch (Exception e) {
			LOG.error("FW-CINE FAIL cannot read shots: {}", e.toString(), e);
			instance = null;
			return;
		}
		ClientTickEvents.END_CLIENT_TICK.register(this::tick);
		net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents.ENTITY_LOAD.register((e, level) -> {
			if (demoTicks >= 0 && e instanceof net.minecraft.world.entity.projectile.FireworkRocketEntity r) Demo.rocket(r);
		});
		ClientTickEvents.START_CLIENT_TICK.register(mc -> {
			if (demo() != null && phase >= 4) demo().keys(mc, running, running ? shotTicks : 0);
		});
	}

	// ---------------------------------------------------------------- shot file

	private void load(Path file) throws IOException {
		JsonObject root = JsonParser.parseString(Files.readString(file)).getAsJsonObject();
		base = file.toAbsolutePath().getParent();
		world = System.getProperty("fwcine.world", str(root, "world", world));
		fps = root.has("fps") ? root.get("fps").getAsInt() : fps;
		tps = root.has("tps") ? root.get("tps").getAsInt() : tps;
		cap = root.has("particle_cap") ? root.get("particle_cap").getAsInt() : cap;
		minPx = root.has("min_px") ? root.get("min_px").getAsFloat() : minPx;
		if (root.has("dress")) for (JsonElement d : root.getAsJsonArray("dress")) dress.add(d.getAsJsonObject());
		if (root.has("proxy_beyond")) proxyBeyond = root.get("proxy_beyond").getAsDouble();
		if (root.has("max_px")) maxPx = root.get("max_px").getAsFloat();
		if (root.has("clear_trees")) {
			for (JsonElement b : root.getAsJsonArray("clear_trees")) {
				JsonArray a = b.getAsJsonArray();
				int[] box = new int[6];
				for (int i = 0; i < 6; i++) box[i] = a.get(i).getAsInt();
				clearTrees.add(box);
			}
		}
		double settle = Double.parseDouble(System.getProperty("fwcine.settle", String.valueOf(root.has("settle") ? root.get("settle").getAsDouble() : 25)));
		settleTicks = (int) (settle * 20);
		out = Path.of(System.getProperty("fwcine.out", str(root, "out", "cine-out")));
		String only = System.getProperty("fwcine.only");
		Map<String, JsonObject> defs = new HashMap<>();
		if (root.has("shells")) root.getAsJsonObject("shells").entrySet().forEach(e -> defs.put(e.getKey(), e.getValue().getAsJsonObject()));
		for (JsonElement el : root.getAsJsonArray("shots")) {
			JsonObject s = el.getAsJsonObject();
			String name = s.get("name").getAsString();
			if (only != null && !List.of(only.split(",")).contains(name)) continue;
			List<Key> keys = new ArrayList<>();
			for (JsonElement k : s.getAsJsonArray("keys")) {
				JsonObject o = k.getAsJsonObject();
				keys.add(new Key(o.get("t").getAsDouble(), vec(o.getAsJsonArray("p")), vec(o.getAsJsonArray("look")),
						o.has("fov") ? o.get("fov").getAsDouble() : 50));
			}
			List<Shell> shells = new ArrayList<>();
			if (s.has("fireworks")) {
				for (JsonElement f : s.getAsJsonArray("fireworks")) shells.add(shell(merge(defs, f.getAsJsonObject())));
			}
			shells.sort((a, b) -> Double.compare(a.t - a.rise, b.t - b.rise));
			List<Double> stills = new ArrayList<>();
			if (System.getProperty("fwcine.mode", "video").equals("stills") && s.has("stills")) {
				for (JsonElement t : s.getAsJsonArray("stills")) stills.add(t.getAsDouble());
			}
			shots.add(new Shot(name, s.get("duration").getAsDouble(), s.has("time") ? s.get("time").getAsInt() : 13000, keys, shells, stills,
					s.has("min_px") ? s.get("min_px").getAsFloat() : minPx,
					s.has("proxy_beyond") ? s.get("proxy_beyond").getAsDouble() : proxyBeyond,
					s.has("max_px") ? s.get("max_px").getAsFloat() : maxPx,
					s.has("demo") ? new Demo(s.getAsJsonObject("demo")) : null));
		}
		LOG.info("FW-CINE INFO {} shots, world {}, {} fps, slow motion {} tps, out {}", shots.size(), world, fps, tps, out.toAbsolutePath());
	}

	/** A firework entry may name a template in "shells" with {"use": name}; its own fields override it. */
	private static JsonObject merge(Map<String, JsonObject> defs, JsonObject o) {
		if (!o.has("use")) return o;
		JsonObject base = defs.get(o.get("use").getAsString());
		if (base == null) throw new IllegalArgumentException("unknown shell template " + o.get("use"));
		JsonObject m = base.deepCopy();
		o.entrySet().forEach(e -> m.add(e.getKey(), e.getValue()));
		return m;
	}

	/** Folder of the shot list: image shells name their files relative to it. */
	private static Path base = Path.of(".");

	private static Shell shell(JsonObject o) throws IOException {
		List<String> colors = new ArrayList<>();
		if (o.has("colors")) for (JsonElement c : o.getAsJsonArray("colors")) colors.add(c.getAsString());
		// a shape file's own colours (exact "#rrggbb" tones from cine/zodiac3d.py and cine/shapes3d.py) when none are given
		if (colors.isEmpty() && o.has("file")) {
			JsonObject f = JsonParser.parseString(Files.readString(base.resolve(o.get("file").getAsString()))).getAsJsonObject();
			for (JsonElement c : f.getAsJsonArray("colors")) colors.add(c.getAsString());
		}
		// exact colours ("#rrggbb") ride on stand-in dye colours, one per palette index, and are swapped in per star
		int[] hex = null;
		for (int i = 0; i < colors.size(); i++) {
			if (!colors.get(i).startsWith("#")) continue;
			if (MOD_ONLY) {
				colors.set(i, Shapes.nearestBlock(Integer.parseInt(colors.get(i).substring(1), 16)));
				continue;
			}
			if (hex == null) {
				hex = new int[colors.size()];
				java.util.Arrays.fill(hex, -1);
			}
			hex[i] = Integer.parseInt(colors.get(i).substring(1), 16);
			colors.set(i, STAND_INS[i % STAND_INS.length]);
		}
		int[][][] henka = null;
		if (o.has("henka") && !MOD_ONLY) {
			JsonArray h = o.getAsJsonArray("henka");
			// one schedule for every star, or a list of schedules, one per palette index
			boolean perPalette = h.size() > 0 && h.get(0).getAsJsonArray().size() > 0 && h.get(0).getAsJsonArray().get(0).isJsonArray();
			List<JsonArray> scheds = new ArrayList<>();
			if (perPalette) for (JsonElement e : h) scheds.add(e.getAsJsonArray());
			else scheds.add(h);
			henka = new int[scheds.size()][][];
			for (int k = 0; k < scheds.size(); k++) {
				JsonArray sc = scheds.get(k);
				henka[k] = new int[sc.size()][];
				for (int j = 0; j < sc.size(); j++) {
					JsonArray row = sc.get(j).getAsJsonArray();
					henka[k][j] = new int[]{(int) Math.round(row.get(0).getAsDouble() * 20), rgb(row.get(1).getAsString())};
				}
			}
		}
		Look look = new Look(o.has("life") ? (int) Math.round(o.get("life").getAsDouble() * 20) : 0,
				o.has("drag") ? o.get("drag").getAsFloat() : 0, o.has("gravity") ? o.get("gravity").getAsFloat() : 1,
				hex, henka, o.has("tail") ? o.get("tail").getAsInt() : 4,
				o.has("rocket_size") ? o.get("rocket_size").getAsFloat() : 0.5F, o.has("coast") ? o.get("coast").getAsFloat() : 0,
				o.has("coast_ticks") ? o.get("coast_ticks").getAsInt() : 30,
				o.has("sink_after") ? o.get("sink_after").getAsFloat() : 0, o.has("sink_max") ? o.get("sink_max").getAsFloat() : 1,
				o.has("dissolve_at") ? o.get("dissolve_at").getAsFloat() : 0,
				o.has("dissolve_tail") ? o.get("dissolve_tail").getAsInt() : 0,
				o.has("streak_gap") ? o.get("streak_gap").getAsFloat() : 1,
				o.has("dissolve_over") ? (int) Math.round(o.get("dissolve_over").getAsDouble() * 20) : 96);
		float scale = o.has("scale") ? o.get("scale").getAsFloat() : 4F;
		BuildShape shape = o.get("shape").getAsString().equals("image")
				? Shapes.image(base.resolve(o.get("file").getAsString()), scale, colors, o.has("yaw") ? o.get("yaw").getAsDouble() : 0,
						o.has("pitch") ? o.get("pitch").getAsDouble() : 0, o.has("roll") ? o.get("roll").getAsDouble() : 0,
						o.has("cells") ? o.get("cells").getAsInt() : 0)
				: Shapes.make(o.get("shape").getAsString(), o.has("r") ? o.get("r").getAsInt() : 20, scale, colors,
				o.has("stars") ? o.get("stars").getAsInt() : 400);
		IntArrayList fades = new IntArrayList();
		if (o.has("fade")) for (JsonElement c : o.getAsJsonArray("fade")) fades.add(rgb(c.getAsString()));
		double[] at = vec(o.getAsJsonArray("at"));
		double rise = o.has("rise") ? o.get("rise").getAsDouble() : 2.5;
		double[] from = o.has("from") ? vec(o.getAsJsonArray("from")) : new double[]{at[0], at[1] - (o.has("climb") ? o.get("climb").getAsDouble() : 180), at[2]};
		return new Shell(o.get("t").getAsDouble(), at, from, rise, shape, fades,
				o.has("trail") && o.get("trail").getAsBoolean(), o.has("twinkle") && o.get("twinkle").getAsBoolean(),
				o.has("star") ? o.get("star").getAsFloat() : 0.6F, o.has("rocket") ? rgb(o.get("rocket").getAsString()) : 0xFFC060,
				o.has("streak") ? o.get("streak").getAsInt() : 0, o.has("streak_life") ? o.get("streak_life").getAsInt() : 10, look);
	}

	/** Dye colours that carry exact colours through the mod: any distinct ones will do. */
	private static final String[] STAND_INS = {"white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
			"light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"};

	/** Vanilla's firework colour for each dye. */
	private static final Map<String, Integer> DYE_FIREWORK = Map.ofEntries(
			Map.entry("white", 0xF0F0F0), Map.entry("orange", 0xEB8844), Map.entry("magenta", 0xC354CD),
			Map.entry("light_blue", 0x6689D3), Map.entry("yellow", 0xDECF2A), Map.entry("lime", 0x41CD34),
			Map.entry("pink", 0xD88198), Map.entry("gray", 0x434343), Map.entry("light_gray", 0xABABAB),
			Map.entry("cyan", 0x287697), Map.entry("purple", 0x7B2FBE), Map.entry("blue", 0x253192),
			Map.entry("brown", 0x51301A), Map.entry("green", 0x3B511A), Map.entry("red", 0xB3312C), Map.entry("black", 0x1E1B1B));

	/** Fade colours are plain RGB: a "#rrggbb" string, or a dye name. */
	private static int rgb(String s) {
		if (s.startsWith("#")) return Integer.parseInt(s.substring(1), 16);
		Integer c = DYE_FIREWORK.get(s);
		if (c == null) throw new IllegalArgumentException("unknown colour " + s);
		return c;
	}

	private static double[] vec(JsonArray a) {
		return new double[]{a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
	}

	private static String str(JsonObject o, String k, String def) {
		return o.has(k) ? o.get(k).getAsString() : def;
	}

	// ---------------------------------------------------------------- hooks used by mixins

	/** Frame-locked filming (-Pfwcine.lock, on by default): ticks the client clock moves per rendered frame, or -1. */
	public static float lockedStepTicks() {
		Cine c = instance;
		if (c == null || !c.running || !LOCKED || c.shot == null || !c.shot.stills.isEmpty()) return -1;
		if (c.rollReset) {
			// the frame filming starts on: whatever real time the ticks before it ran on is dropped, so film frame 0 is
			// shot time 0 and nothing is skipped (-2 tells the timer to clear its leftover part of a tick)
			c.rollReset = false;
			c.shotTicks = 0;
			return -2;
		}
		// hold the film clock (-3: no ticks, keep the leftover part of a tick) until every chunk around the camera has
		// arrived and Sodium has built it; frames rendered while holding show the same film time and are not saved
		if (!c.holdGaveUp && !c.worldReady()) {
			long now = System.currentTimeMillis();
			if (c.holdSince == 0) c.holdSince = now;
			if (now - c.holdSince < 30_000) {
				if (c.holdFrames++ % 20 == 0 && c.pose != null && c.demo() == null) c.moveServerPlayer(Minecraft.getInstance(), c.pose);
				return -3;
			}
			// something never arrives (a chunk past the world's edge, say): stop waiting for the rest of the shot
			c.holdGaveUp = true;
			LOG.warn("FW-CINE WARN {} at {} s: the world around the camera did not finish loading in 30 s; filming on",
					c.shot.name, String.format("%.2f", c.shotTicks / 20.0));
		}
		if (c.holdSince != 0) c.heldMs += System.currentTimeMillis() - c.holdSince;
		c.holdSince = 0;
		return 20f / c.fps;
	}

	private volatile long holdSince;
	private boolean holdGaveUp;
	private long heldMs;
	private int holdFrames;

	/** Every chunk within the render distance (less a margin) of the camera is on the client, and all are built. */
	private boolean worldReady() {
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null || pose == null) return true;
		int r = Math.max(2, mc.options.getEffectiveRenderDistance() - 2);
		int cx = net.minecraft.util.Mth.floor(pose.x()) >> 4, cz = net.minecraft.util.Mth.floor(pose.z()) >> 4;
		var chunks = mc.level.getChunkSource();
		for (int dx = -r; dx <= r; dx++)
			for (int dz = -r; dz <= r; dz++)
				if (dx * dx + dz * dz <= r * r && !chunks.hasChunk(cx + dx, cz + dz)) return false;
		return terrainComplete();
	}

	/**
	 * Chunks around the camera that are loaded but have not one block in them: a hole in the filming copy of the world,
	 * which looks just like a chunk that never loaded. (Behind Tokyo Station a whole region was hollow, and "everything
	 * loaded" was true.) Null if there are none.
	 */
	private String hollowChunks() {
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null || pose == null) return null;
		int r = Math.max(2, mc.options.getEffectiveRenderDistance() - 2), hollow = 0;
		int cx = net.minecraft.util.Mth.floor(pose.x()) >> 4, cz = net.minecraft.util.Mth.floor(pose.z()) >> 4;
		int x0 = Integer.MAX_VALUE, z0 = x0, x1 = Integer.MIN_VALUE, z1 = x1;
		for (int x = cx - r; x <= cx + r; x++)
			for (int z = cz - r; z <= cz + r; z++) {
				if (!mc.level.getChunkSource().hasChunk(x, z)) continue;
				boolean empty = true;
				for (var section : mc.level.getChunk(x, z).getSections()) empty &= section.hasOnlyAir();
				if (!empty || !inSight(x * 16 + 8, z * 16 + 8)) continue;
				hollow++;
				x0 = Math.min(x0, x);
				x1 = Math.max(x1, x);
				z0 = Math.min(z0, z);
				z1 = Math.max(z1, z);
			}
		return hollow == 0 ? null : hollow + " chunks with no blocks in them, between blocks " + x0 * 16 + ", " + z0 * 16 + " and " + (x1 * 16 + 15) + ", " + (z1 * 16 + 15);
	}

	/** Whether the camera has this column in its picture (a little over its sides) at some point of the shot. */
	private boolean inSight(double x, double z) {
		var window = Minecraft.getInstance().getWindow();
		for (int i = 0; i <= 8; i++) {
			Pose p = poseAt(shot.duration * i / 8);
			double dx = x - p.x(), dz = z - p.z();
			if (Math.abs(p.pitch()) > 45 || dx * dx + dz * dz < 64 * 64) return true;
			// a level column's edge angle widens as the camera tilts
			double half = Math.toDegrees(Math.atan(Math.tan(Math.toRadians(p.fov() / 2)) * window.getWidth() / window.getHeight()
					/ Math.cos(Math.toRadians(Math.abs(p.pitch()) + p.fov() / 2)))) + 4;
			if (Math.abs(net.minecraft.util.Mth.wrapDegrees(Math.toDegrees(Math.atan2(-dx, dz)) - p.yaw())) < half) return true;
		}
		return false;
	}

	private static final boolean LOCKED = !"false".equals(System.getProperty("fwcine.lock"));

	/** Called once per frame from the camera, before it is placed. Works out where the camera is this frame. */
	public static Pose framePose(float partialTicks) {
		Cine c = instance;
		if (c == null || c.shot == null) return null;
		// until the frame clock has been reset for this shot (rollReset), hold the camera at the start
		double t = c.running && !c.rollReset ? (c.shotTicks + partialTicks) / 20.0 : 0;
		c.frameTime = t;
		c.pose = c.poseAt(t);
		Minecraft mc = Minecraft.getInstance();
		if (c.demo() != null && c.phase >= 4 && mc.player != null) { // the player's own eyes
			c.demo().look(mc, t);
			if (c.running) c.demo().frame(mc, t);
			var eye = mc.player.getEyePosition(partialTicks);
			c.pose = new Pose(eye.x, eye.y, eye.z, mc.player.getYRot(), mc.player.getXRot(), 70);
			c.updateLights(t);
			return null;
		}
		c.updateLights(t);
		return c.pose;
	}

	public static Pose currentPose() {
		Cine c = instance;
		return c == null || c.shot == null ? null : c.pose;
	}

	private Demo demo() {
		return shot == null ? null : shot.demo;
	}

	/** The skin of the player whose hands are filmed, or null. */
	public static net.minecraft.world.entity.player.PlayerSkin demoSkin() {
		return instance == null || instance.demo() == null ? null : Demo.skin();
	}

	public static void demoPointer(net.minecraft.client.gui.GuiGraphicsExtractor graphics) {
		if (instance != null && instance.demo() != null) Demo.pointer(graphics);
	}

	private volatile int demoTicks = -1;
	private volatile int serverTicks;

	/** On the server's thread, before a tick: in a demo, waits until the client's clock has caught up (never while the world loads). */
	public static void demoServerWait() {
		Cine c = instance;
		if (c == null || c.demoTicks < 0) {
			if (c != null) c.serverTicks = 0;
			return;
		}
		if (c.holdSince != 0) return;
		c.serverTicks++;
		long since = System.currentTimeMillis();
		while (c.serverTicks > c.demoTicks + 1 && c.demoTicks >= 0 && c.holdSince == 0 && System.currentTimeMillis() - since < 2000) {
			try {
				Thread.sleep(1);
			} catch (InterruptedException e) {
				return;
			}
		}
	}

	/** True while a film is being rendered. */
	public static boolean active() {
		return instance != null;
	}

	public static int particleCap() {
		Cine c = instance;
		return c == null || MOD_ONLY ? 0 : c.cap;
	}

	/** The size the mod picked for a shell's stars, replaced by the filmed shell's own star size. */
	public static float starSize(float modSize) {
		Cine c = instance;
		return c == null || c.exploding == null || MOD_ONLY ? modSize : c.exploding.star;
	}

	/** Every build spark passes here as it is set up: stars of a streaking shell get a tail. */
	public static void onSpark(com.fireworkwand.client.BuildSparkParticle spark, int rgb, Integer fade) {
		Cine c = instance;
		if (c == null || c.exploding == null) return;
		if (c.glowing != null) {
			c.glowing.sparks.add(spark);
			c.sparkGlow.put(spark, c.glowing);
		}
		if (MOD_ONLY) return;
		Look look = c.exploding.look;
		ParticleAccessor p = (ParticleAccessor) spark;
		if (look.life() > 0) spark.setLifetime((int) Math.round(look.life() * (0.9 + 0.2 * Math.random())));
		if (look.coast() > 0) {
			// the mod aims each star with velocity (target - here) * (1 - 0.91): the way to its target is |v| / 0.09
			double vx = p.fwcine$xd(), vy = p.fwcine$yd(), vz = p.fwcine$zd();
			double v = Math.sqrt(vx * vx + vy * vy + vz * vz);
			if (v > 1e-6) {
				// with dv/dt = -k v^2 a star covers ln(1 + k v0 t) / k: pick k and v0 so it reaches the target at coastTicks
				double way = v / (1 - 0.91);
				double k = Math.log(1 + look.coast() * look.coastTicks()) / way;
				double f = look.coast() / k / v;
				p.fwcine$setXd(vx * f);
				p.fwcine$setYd(vy * f);
				p.fwcine$setZd(vz * f);
				p.fwcine$setFriction(1);
				Coast co = new Coast(k, (int) (look.sinkAfter() * look.life()), look.sinkMax(), vx * f, vy * f, vz * f);
				if (look.dissolveAt() > 0) {
					// two fixed numbers per star, from its aim (each star's own; the same in every render)
					double u = frac(Math.sin(vx * 1291.3 + vy * 7823.7 + vz * 3771.9) * 43758.5453);
					double r = 0.5 + frac(Math.sin(vx * 5309.1 + vy * 2113.3 + vz * 8017.7) * 24634.6345);
					// (over a second, then 1.2 s more: a shape that hangs longer than the usual 4.8 s takes no longer to go)
					double going = Math.min(look.life(), look.dissolveOver());
					co.dissolveTick = (int) Math.round(look.life() * look.dissolveAt() + going * 0.2 * u);
					co.onset = Integer.MAX_VALUE;  // it sinks once it comes apart
					co.sinkMax *= r;
					co.pullScale = r;
					co.tail = look.dissolveTail();
					spark.setLifetime(co.dissolveTick + (int) Math.round(going * 0.25 * (0.9 + 0.2 * Math.random())));
				}
				c.coasting.put(spark, co);
			}
		} else if (look.drag() > 0) {
			// the mod aims each star with velocity (target - here) * (1 - 0.91); keep the same end point under the new drag
			double k = (1 - look.drag()) / (1 - 0.91);
			p.fwcine$setXd(p.fwcine$xd() * k);
			p.fwcine$setYd(p.fwcine$yd() * k);
			p.fwcine$setZd(p.fwcine$zd() * k);
			p.fwcine$setFriction(look.drag());
		}
		if (look.grav() != 1) p.fwcine$setGravity(p.fwcine$gravity() * look.grav());
		Coast co = c.coasting.get(spark);
		if (co != null) {
			// coast() makes its fall: vanilla pulls 0.04 * gravity blocks per tick per tick
			co.pull = 0.04 * p.fwcine$gravity() * co.pullScale;
			p.fwcine$setGravity(0);
		}
		if (look.henka() != null) c.henka.put(spark, look.henka()[c.palette % look.henka().length]);
		if (c.exploding.streak > 0) c.streaks.add(new Streak(spark, rgb, c.exploding.streak, c.exploding.streakLife,
				c.exploding.look.streakGap()));
	}

	/** A build spark starts or ends its tick (null): sparks made meanwhile are its trail. */
	public static void sparkTicking(com.fireworkwand.client.BuildSparkParticle spark) {
		Cine c = instance;
		if (c != null) c.tickingGlow = spark == null ? null : c.sparkGlow.get(spark);
	}

	/** Every build spark as it is made: one made while a star ticks is that star's trail, and lights with its burst. */
	public static void sparkMade(com.fireworkwand.client.BuildSparkParticle spark) {
		Cine c = instance;
		if (c != null && c.tickingGlow != null) c.tickingGlow.sparks.add(spark);
	}

	/** The exploding shell is about to make a star of this palette index. */
	public static void palette(int index) {
		Cine c = instance;
		if (c != null) c.palette = index;
	}

	/** A star's colour: the shell's exact colour for its palette index, if it has one. */
	public static int starColor(int rgb) {
		Cine c = instance;
		if (c == null || c.exploding == null || MOD_ONLY) return rgb;
		Look look = c.exploding.look;
		if (look.henka() != null) return look.henka()[c.palette % look.henka().length][0][1];
		if (look.hex() != null && c.palette < look.hex().length && look.hex()[c.palette] >= 0) return look.hex()[c.palette];
		return rgb;
	}

	private void holdTails() {
		int w = 0;
		for (int i = 0; i < tails.size(); i++) {
			Tail t = tails.get(i);
			if (!t.spark().isAlive()) continue;
			int age = shotTicks - t.born();
			if (age >= t.life()) {
				t.spark().remove();
				continue;
			}
			((ParticleAccessor) t.spark()).fwcine$setAge(0);
			float a = 0.99F * (1 - 0.85F * age / (float) t.life());
			((com.fireworkwand.cine.mixin.SingleQuadParticleAccessor) t.spark()).fwcine$setAlpha(a);
			tails.set(w++, t);
		}
		tails.subList(w, tails.size()).clear();
	}

	/** Colour-changing stars: each change blends in over a few ticks. */
	private void updateHenka() {
		var it = henka.entrySet().iterator();
		while (it.hasNext()) {
			var e = it.next();
			var spark = e.getKey();
			if (!spark.isAlive()) {
				it.remove();
				continue;
			}
			int[][] sched = e.getValue();
			int age = ((ParticleAccessor) spark).fwcine$age();
			int k = 0;
			while (k + 1 < sched.length && age >= sched[k + 1][0]) k++;
			int to = sched[k][1];
			int from = k > 0 ? sched[k - 1][1] : to;
			double f = k > 0 ? Math.min(1, (age - sched[k][0]) / 6.0) : 1;
			int r = (int) (((from >> 16) & 255) * (1 - f) + ((to >> 16) & 255) * f);
			int g = (int) (((from >> 8) & 255) * (1 - f) + ((to >> 8) & 255) * f);
			int b = (int) ((from & 255) * (1 - f) + (to & 255) * f);
			spark.setColor((r << 16) | (g << 8) | b);
		}
	}

	/** World size of something {@code px} pixels tall at distance {@code dist} in this frame. */
	private double pixelsToBlocks(double dist, double px) {
		Minecraft mc = Minecraft.getInstance();
		double h = Math.max(1, mc.getWindow().getHeight());
		float fov = pose == null ? 70 : pose.fov();
		return dist * px * 2 * Math.tan(Math.toRadians(fov) / 2) / h;
	}

	/** A spark's drawn size: its own, but never less than {@code min_px} pixels. */
	public static float screenSize(double x, double y, double z, float size) {
		Cine c = instance;
		if (c == null || c.pose == null || MOD_ONLY) return size;
		Pose p = c.pose;
		double dist = Math.sqrt((x - p.x()) * (x - p.x()) + (y - p.y()) * (y - p.y()) + (z - p.z()) * (z - p.z()));
		// quadSize is a half-width: a quad of size s is 2s across
		double lo = c.pixelsToBlocks(dist, c.shot == null ? c.minPx : c.shot.minPx()) / 2;
		double hi = c.pixelsToBlocks(dist, c.shot == null ? 8 : c.shot.maxPx()) / 2;
		return (float) Math.min(Math.max(size, lo), Math.max(lo, hi));
	}

	/** After a frame is drawn: save it if it is the next frame of the film. */
	public static void afterFrame() {
		Cine c = instance;
		if (c == null || !c.running || c.shot == null) return;
		c.capture();
	}

	// ---------------------------------------------------------------- camera path

	private Pose poseAt(double t) {
		List<Key> keys = shot.keys;
		double[] p, look;
		double fov;
		if (keys.size() == 1 || t <= keys.getFirst().t) {
			Key k = keys.getFirst();
			p = k.p; look = k.look; fov = k.fov;
		} else if (t >= keys.getLast().t) {
			Key k = keys.getLast();
			p = k.p; look = k.look; fov = k.fov;
		} else {
			int i = 0;
			while (keys.get(i + 1).t < t) i++;
			Key k1 = keys.get(i), k2 = keys.get(i + 1);
			Key k0 = keys.get(Math.max(0, i - 1)), k3 = keys.get(Math.min(keys.size() - 1, i + 2));
			double u = (t - k1.t) / (k2.t - k1.t);
			p = catmull(k0.p, k1.p, k2.p, k3.p, u);
			look = catmull(k0.look, k1.look, k2.look, k3.look, u);
			fov = catmull1(k0.fov, k1.fov, k2.fov, k3.fov, u);
		}
		double dx = look[0] - p[0], dy = look[1] - p[1], dz = look[2] - p[2];
		float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
		float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
		return new Pose(p[0], p[1], p[2], yaw, pitch, (float) fov);
	}

	private static double[] catmull(double[] a, double[] b, double[] c, double[] d, double u) {
		return new double[]{catmull1(a[0], b[0], c[0], d[0], u), catmull1(a[1], b[1], c[1], d[1], u), catmull1(a[2], b[2], c[2], d[2], u)};
	}

	private static double catmull1(double a, double b, double c, double d, double u) {
		double u2 = u * u, u3 = u2 * u;
		return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3);
	}

	// ---------------------------------------------------------------- frames

	private void capture() {
		if (rollReset) return; // the frame filming started in: its clock is not the film's yet
		double frameDt = 1.0 / fps;
		if (!shot.stills.isEmpty()) {
			if (nextStill < shot.stills.size() && frameTime >= shot.stills.get(nextStill)) {
				save(String.format("%s/still_%05.2f.png", shot.name, shot.stills.get(nextStill)));
				nextStill++;
			}
			return;
		}
		int total = (int) Math.round(shot.duration * fps);
		if (nextFrame >= total || frameTime + 1e-4 < nextFrame * frameDt) return;
		int frame = nextFrame;
		while (nextFrame < total && frameTime + 1e-4 >= nextFrame * frameDt) nextFrame++;
		int covered = nextFrame - frame;
		if (covered > 1) skipped += covered - 1;
		// a slow frame covers several film frames: save it once per frame it stands for
		for (int f = frame; f < nextFrame; f++) save(String.format("%s/f_%05d.png", shot.name, f));
	}

	private void save(String name) {
		Minecraft mc = Minecraft.getInstance();
		File dir = out.toFile();
		new File(new File(dir, "screenshots"), name).getParentFile().mkdirs();
		Screenshot.grab(dir, name, mc.gameRenderer.mainRenderTarget(), 1, msg -> {
		});
		saved++;
	}

	// ---------------------------------------------------------------- state machine

	private void tick(Minecraft mc) {
		ticks++;
		dismissPrompts(mc);
		switch (phase) {
			case 0 -> {
				if (mc.options.onboardAccessibility) {
					mc.options.onboardAccessibility = false;
					mc.options.save();
				}
				if (mc.gui.overlay() == null && mc.gui.screen() instanceof TitleScreen && mc.level == null) {
					LOG.info("FW-CINE INFO opening {}", world);
					mc.createWorldOpenFlows().openWorld(world, () -> LOG.info("FW-CINE FAIL world open cancelled"));
					phase = 1;
					ticks = 0;
				}
			}
			case 1 -> {
				if (mc.player != null && mc.level != null && mc.getSingleplayerServer() != null && ticks > 40) {
					// filming render distance: past the slider's 32 when asked (-Pfwcine.rd); set without the range check
					int rd = Integer.getInteger("fwcine.rd", 32);
					if (rd <= 32) mc.options.renderDistance().set(rd);
					else {
						// the integrated server reads the option every tick and widens the chunk radius it sends; Sodium
						// follows the effective render distance on its own
						((com.fireworkwand.cine.mixin.OptionInstanceAccessor) (Object) mc.options.renderDistance()).fwcine$setValue(rd);
						mc.options.broadcastOptions(); // the server sends chunks out to the distance the client asks for
					}
					LOG.info("FW-CINE INFO render distance {}", rd);
					mc.options.pauseOnLostFocus = false;
					if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
					ClientConfig.setSparkSize(ClientConfig.SparkSize.SCALED);
					// the film moves and sizes its stars itself, and keeps every star of its shapes (they are already
					// sized to the screen by their "cells"); mod-only films the mod's own look
					ClientConfig.filmOverride(MOD_ONLY ? null : 60000);
					command(mc, "gamemode spectator");
					command(mc, "gamerule advance_time false");
					command(mc, "gamerule advance_weather false");
					command(mc, "weather clear");
					command(mc, "tick rate 20");
					probe(mc);
					clearTrees(mc);
					dress(mc);
					phase = 2;
				}
			}
			case 2 -> nextShot(mc);
			case 3 -> {
				// settle: chunks, Distant Horizons LODs, clouds and the shader's temporal smoothing. First visit the camera
				// path, a stop every TOUR_STEP blocks (a camera that hardly moves needs none), so the chunks the camera will
				// reach are loaded too; then wait at the start for the rest.
				if (ticks % (LOAD_ONLY ? 40 : 200) == 0 && mc.level != null)
					LOG.info("FW-CINE INFO settle {} s: {} chunks loaded, effective distance {}, all in and built {}, distant scenery: {} drawing, {} building, {} reading; heap {} MB",
							ticks / 20, mc.level.getChunkSource().getLoadedChunksCount(), mc.options.getEffectiveRenderDistance(), worldReady(),
							distantTasks("getRenderLoadingExecutor"), distantTasks("getChunkToLodBuilderExecutor"), distantTasks("getFileHandlerExecutor"),
							(Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) >> 20);
				int visits = tourVisits;
				if (ticks % 40 == 0) {
					int k = ticks / 40;
					double t = k < visits ? shot.duration * Math.min(1.0, k / (double) Math.max(1, visits - 1)) : 0;
					moveServerPlayer(mc, poseAt(t));
				}
				// then stop waiting as soon as nothing is left to load, for 3 s in a row: every chunk around the camera is in
				// and built, and Distant Horizons has nothing queued. SETTLE_MIN gives the shader time to smooth out.
				if (ticks % 10 == 0) {
					calmChecks = ticks > visits * 40 && distantTasks() == 0 && worldReady() ? calmChecks + 1 : 0;
					int drawn = drawnSections();
					if (calmChecks == 1 || ticks <= visits * 40) mostDrawn = 0; // (afresh at the start, and once the chunks are in)
					drawnChecks = drawn > mostDrawn ? 0 : drawnChecks + 1;
					mostDrawn = Math.max(mostDrawn, drawn);
				}
				boolean built = drawnChecks >= (Integer.getInteger("fwcine.rd", 32) > 32 ? 16 : 8); // 8 s, 4 s
				boolean calm = calmChecks >= 6 && built && ticks >= SETTLE_MIN;
				// if that never comes (a chunk past the world's edge, a queue that never empties), the older, slower rule:
				// after half the settle time, the chunk count has not moved for several checks in a row and all is built
				if (ticks % 40 == 0 && mc.level != null) {
					int n = mc.level.getChunkSource().getLoadedChunksCount();
					stableChecks = (n == lastChunkCount && terrainComplete()) ? stableChecks + 1 : 0;
					lastChunkCount = n;
				}
				// (past 32 chunks for longer: a server busy placing set dressing stops sending chunks for several seconds)
				int stable = Integer.getInteger("fwcine.rd", 32) > 32 ? 8 : 3;
				boolean ready = ticks >= Math.max(400, settleTicks / 2 + 80) && stableChecks >= stable && built;
				if (calm || ready || ticks >= settleTicks) {
					LOG.info("FW-CINE INFO settled after {} s{} ({} path stops, distant scenery tasks {}, {} pieces of terrain drawn)", ticks / 20,
							calm ? " (everything loaded)" : ready ? " (nothing more arriving)" : " (out of time)", visits, distantTasks(), drawnSections());
					String hollow = hollowChunks();
					if (hollow != null) LOG.warn("FW-CINE WARN shot {} has a hole in the city: {}", shot.name, hollow);
					stableChecks = 0;
					calmChecks = 0;
					mostDrawn = drawnChecks = 0;
					lastChunkCount = -1;
					if (LOAD_ONLY) { // only timing the loading: on to the next shot, nothing is filmed
						phase = 2;
						return;
					}
					// frame-locked shots get their slow motion from the film clock, so the server keeps its full rate and
					// streams chunks to the moving camera at full speed; unlocked shots slow the game itself
					command(mc, "tick rate " + (demo() != null ? 200 : LOCKED && shot.stills.isEmpty() ? 20 : tps));
					if (demo() != null) onServer(mc, demo()::dress);
					phase = 4;
					ticks = 0;
				}
			}
			case 4 -> {
				// give the client a moment to receive the new tick rate; past 32 chunks the first seconds after the switch
				// stall (frames would repeat), so wait them out first (-Pfwcine.preroll, in ticks at the slow rate)
				if (ticks >= (demo() != null ? 60 : 3) + Integer.getInteger("fwcine.preroll", !LOCKED && Integer.getInteger("fwcine.rd", 32) > 32 ? 20 : 0)) {
					running = true;
					rollReset = LOCKED && shot.stills.isEmpty(); // stills are not frame-locked: nothing to reset
					shotTicks = 0;
					nextShell = 0;
					mostLit = 0;
					nextFrame = 0;
					nextStill = 0;
					saved = 0;
					skipped = 0;
					holdSince = 0;
					heldMs = 0;
					holdFrames = 0;
					holdGaveUp = false;
					peakParticles = 0;
					if (demo() != null) {
						demo().begin(mc);
						demoTicks = 0;
					}
					LOG.info("FW-CINE INFO shot {} rolling", shot.name);
					phase = 5;
				}
			}
			case 5 -> {
				shotTicks++;
				double t = shotTicks / 20.0;
				launchDue(mc, t);
				drawStreaks();
				coast();
				updateHenka();
				holdTails();
				peakParticles = Math.max(peakParticles, particleTotal(mc));
				if (demo() != null) {
					demoTicks = shotTicks;
					long since = System.currentTimeMillis(); // (and the client waits for the server, or what it does shows up late)
					while (serverTicks < shotTicks && holdSince == 0 && System.currentTimeMillis() - since < 3000) Thread.onSpinWait();
					if (System.currentTimeMillis() - since >= 3000) LOG.warn("FW-CINE WARN demo: the server is {} ticks behind", shotTicks - serverTicks);
					demo().check(mc, shotTicks);
					demo().tick(mc, t);
					demoTrail(mc);
				} else if (shotTicks % 2 == 0) moveServerPlayer(mc, poseAt(t));
				boolean done = shot.stills.isEmpty() ? nextFrame >= Math.round(shot.duration * fps) : nextStill >= shot.stills.size();
				if (done || t > shot.duration + 2) {
					running = false;
					demoTicks = -1;
					if (demo() != null) {
						demo().end(mc);
						command(mc, "gamemode spectator");
					}
					command(mc, "tick rate 20");
					LOG.info("FW-CINE INFO shot {} done: {} frames saved, {} repeated, {} particles at end (peak {}), waited {} s over {} frames for the world to load",
							shot.name, saved, skipped, mc.particleEngine.countParticles(), peakParticles, heldMs / 1000, holdFrames);
					phase = 2;
				}
			}
			case 9 -> {
				if (ticks > 60) mc.stop();
			}
			default -> {
			}
		}
	}

	private void nextShot(Minecraft mc) {
		shotIndex++;
		if (shotIndex >= shots.size()) {
			LOG.info("FW-CINE DONE");
			shot = null;
			phase = 9;
			ticks = 0;
			return;
		}
		shot = shots.get(shotIndex);
		running = false;
		mc.particleEngine.clearParticles();
		streaks.clear();
		coasting.clear();
		henka.clear();
		tails.clear();
		rising.clear();
		rocketLast.clear();
		// the last shot's lights go out and this one's old smoke is there while it settles, not when it starts filming: the
		// shader smooths clouds over many frames, so its first ones showed the last shot's colours
		glows.clear();
		sparkGlow.clear();
		seedSmoke();
		command(mc, "time set " + shot.time);
		Pose p = poseAt(0);
		moveServerPlayer(mc, p);
		pose = p;
		calmChecks = 0;
		tourVisits = tourStops();
		LOG.info("FW-CINE INFO shot {} ({} s, time {}) settling", shot.name, shot.duration, shot.time);
		phase = 3;
		ticks = 0;
	}

	// ---------------------------------------------------------------- fireworks

	private final List<Shell> rising = new ArrayList<>();

	private void launchDue(Minecraft mc, double t) {
		while (nextShell < shot.shells.size() && shot.shells.get(nextShell).t - shot.shells.get(nextShell).rise <= t) {
			rising.add(shot.shells.get(nextShell));
			nextShell++;
		}
		for (int i = rising.size() - 1; i >= 0; i--) {
			Shell s = rising.get(i);
			if (t >= s.t) {
				burst(mc, s);
				rising.remove(i);
			} else {
				riseSparks(s, t);
			}
		}
	}

	/** The rising shell: a bright head and a glittering tail, decelerating toward the burst point. */
	/** The film's golden trail behind the real rocket of a demo. */
	private void demoTrail(Minecraft mc) {
		for (var e : mc.level.entitiesForRendering()) {
			if (!(e instanceof net.minecraft.world.entity.projectile.FireworkRocketEntity)) continue;
			// (riseSparks' colours for a shell with nothing said; small, since it is only steps away)
			CineSparks.spark(e.getX(), e.getY(), e.getZ(), 0.2F, 0xFFC060, 2);
			trail(e.xo, e.yo, e.zo, e.getX(), e.getY(), e.getZ(), 0.12F, dim(0xFFC060, 0.8), 4, 0.8, null, 0.12F);
		}
	}

	private void riseSparks(Shell s, double t) {
		double u = Math.max(0, Math.min(1, (t - (s.t - s.rise)) / s.rise));
		double e = 1 - (1 - u) * (1 - u);
		double x = s.from[0] + (s.at[0] - s.from[0]) * e, y = s.from[1] + (s.at[1] - s.from[1]) * e, z = s.from[2] + (s.at[2] - s.from[2]) * e;
		double f = proxyFactor(s);
		if (f < 1) {
			double[] q = toward(new double[]{x, y, z}, f);
			x = q[0]; y = q[1]; z = q[2];
		}
		CineSparks.spark(x, y, z, s.look.rocketSize(), s.rocketColor, 2);
		double[] last = rocketLast.put(s, new double[]{x, y, z});
		if (last != null) trail(last[0], last[1], last[2], x, y, z, s.look.rocketSize() * 0.6F, dim(s.rocketColor, 0.8), s.look.tail(), 0.8, null, 1);
	}

	/** Sparks every so often from (ax, ay, az) to (bx, by, bz): the tail a fast star leaves in one tick. */
	private void trail(double ax, double ay, double az, double bx, double by, double bz, float size, int rgb, int life, double jitterLife,
			Glow glow, float gap) {
		double len = Math.sqrt((bx - ax) * (bx - ax) + (by - ay) * (by - ay) + (bz - az) * (bz - az));
		if (len < 1e-3) return;
		double mx = (ax + bx) / 2 - pose.x(), my = (ay + by) / 2 - pose.y(), mz = (az + bz) / 2 - pose.z();
		double dist = Math.sqrt(mx * mx + my * my + mz * mz);
		double step = Math.max(size * gap, pixelsToBlocks(dist, shot.minPx() * 0.8));
		int n = (int) Math.min(48, Math.ceil(len / step));
		for (int i = 1; i <= n; i++) {
			double f = i / (double) n;
			int l = life + (int) (Math.random() * life * jitterLife) - (int) ((1 - f) * 2);
			int life2 = Math.max(2, l);
			var copy = CineSparks.spark(ax + (bx - ax) * f, ay + (by - ay) * f, az + (bz - az) * f, size, rgb, life2 + 1000);
			if (copy != null) {
				tails.add(new Tail(copy, shotTicks, life2));
				if (glow != null) glow.sparks.add(copy); // a star's tail lights with its burst
			}
		}
	}

	/** Tails behind the stars of streaking shells, while they are still flying fast. */
	/** sRGB channel (0-255) to linear light. */
	private static double linear(int c) {
		return Math.pow(c / 255.0, 2.2);
	}

	/**
	 * Hands the shader this frame's burst lights: each burst at its real centre, as bright as its live stars (their
	 * current colours, the shell dimming as they burn out) plus a short flash as it opens. The brightest MAX are kept.
	 */
	private void updateLights(double t) {
		FireworkLights.clear();
		if (pose == null) return;
		List<double[]> lights = new ArrayList<>();
		for (var it = glows.iterator(); it.hasNext(); ) {
			Glow g = it.next();
			// each live star in its current colour, as bright as it looks: its sprite shrinks and it turns
			// translucent as it ages, exactly as drawn
			// the light sits where the glowing stars are and is as wide as their spread, so it opens out with them
			double r = 0, gr = 0, b = 0, w = 0, mx = 0, my = 0, mz = 0, m2 = 0;
			for (var spark : g.sparks) {
				if (!spark.isAlive()) continue;
				ParticleAccessor p = (ParticleAccessor) spark;
				double life = Math.max(1, spark.getLifetime());
				int step = (int) Math.min(SPRITE_GLOW.length - 1, p.fwcine$age() * (SPRITE_GLOW.length - 1) / life);
				double f = SPRITE_GLOW[step] * ((com.fireworkwand.cine.mixin.SingleQuadParticleAccessor) spark).fwcine$alpha();
				int rgb = currentColor(spark);
				r += f * linear((rgb >> 16) & 255);
				gr += f * linear((rgb >> 8) & 255);
				b += f * linear(rgb & 255);
				w += f;
				double dx = p.fwcine$x() - g.px, dy = p.fwcine$y() - g.py, dz = p.fwcine$z() - g.pz;
				mx += f * dx;
				my += f * dy;
				mz += f * dz;
				m2 += f * (dx * dx + dy * dy + dz * dz);
			}
			double cx = g.lx, cy = g.ly, cz = g.lz, radius = g.lw;
			if (w > 0) {
				cx = g.x;
				cy = g.y;
				cz = g.z;
				mx /= w;
				my /= w;
				mz /= w;
				// back to real size: the drawn copy is `scale` times as big
				cx += mx / g.scale;
				cy += my / g.scale;
				cz += mz / g.scale;
				radius = Math.max(LIGHT_MIN_WIDTH, Math.sqrt(Math.max(0, m2 / w - (mx * mx + my * my + mz * mz))) / g.scale);
				g.lx = cx;
				g.ly = cy;
				g.lz = cz;
				g.lw = radius;
			}
			double age = Math.max(0, t - g.born);
			// in proportion to how many stars still glow (levelling off for the densest), in their mean colour; the
			// flash goes with how many stars the shell opened with
			double k = w > 0 ? LIGHT / STARS_REF * STARS_FULL * (1 - Math.exp(-w / STARS_FULL)) / w : 0;
			double n = g.stars;
			double flash = w > 0 ? FLASH * Math.exp(-age / FLASH_FADE) * LIGHT / STARS_REF * STARS_FULL * (1 - Math.exp(-n / STARS_FULL)) : 0;
			double rise = 1 - sqr(1 - Math.min(1, age / RISE));
			k *= rise;
			double lr = k * r + (w > 0 ? flash * (0.5 + 0.5 * r / w) : 0);
			double lg = k * gr + (w > 0 ? flash * (0.5 + 0.5 * gr / w) : 0);
			double lb = k * b + (w > 0 ? flash * (0.5 + 0.5 * b / w) : 0);
			// up at once, down no faster than RELEASE
			if (g.at >= 0) {
				double keep = Math.exp(-Math.max(0, t - g.at) / RELEASE);
				lr = Math.max(lr, g.r * keep);
				lg = Math.max(lg, g.g * keep);
				lb = Math.max(lb, g.b * keep);
			}
			g.r = lr;
			g.g = lg;
			g.b = lb;
			g.at = t;
			if (w == 0 && lr + lg + lb < 0.005 * LIGHT) {
				for (var spark : g.sparks) sparkGlow.remove(spark);
				it.remove();
				continue;
			}
			lights.add(new double[]{cx - pose.x(), cy - pose.y(), cz - pose.z(), radius, lr, lg, lb, System.identityHashCode(g)});
		}
		// rising rockets: a small light at the head, in the rocket's colour, on its real path
		for (Shell s : rising) {
			double u = Math.max(0, Math.min(1, (t - (s.t - s.rise)) / s.rise));
			double e = 1 - (1 - u) * (1 - u);
			double k = LIGHT / STARS_REF * ROCKET_STARS;
			int rgb = s.rocketColor;
			lights.add(new double[]{s.from[0] + (s.at[0] - s.from[0]) * e - pose.x(), s.from[1] + (s.at[1] - s.from[1]) * e - pose.y(),
					s.from[2] + (s.at[2] - s.from[2]) * e - pose.z(), 3, k * linear((rgb >> 16) & 255), k * linear((rgb >> 8) & 255),
					k * linear(rgb & 255), 0});
		}
		lights.sort((a, c) -> Double.compare(c[4] + c[5] + c[6], a[4] + a[5] + a[6]));
		if (lights.size() > mostLit) {
			mostLit = lights.size();
			LOG.info("FW-CINE LIGHT {} lights at once{}", mostLit, mostLit > FireworkLights.MAX ? " (over the limit: the dimmest go unlit)" : "");
		}
		for (int i = 0; i < Math.min(FireworkLights.MAX, lights.size()); i++) {
			double[] l = lights.get(i);
			FireworkLights.set(i, l[0], l[1], l[2], l[3], l[4], l[5], l[6]);
		}
		updateSmoke(t);
	}

	/**
	 * The show was going before the shot: each shell of the shot also left smoke 12 to 42 seconds earlier (fixed per
	 * shell), already spread and drifted, so the sky has the haze of a show in progress from the first frame. Shells
	 * fired at the same spot share one shell's worth (stacked, six at one spot went white).
	 */
	private void seedSmoke() {
		smokes.clear();
		for (int i = 0; i < shot.shells.size(); i++) {
			Shell s = shot.shells.get(i);
			double age = 12 + 30 * frac(i * 0.618 + 0.3);
			double r = Math.max(3, shellRadius(s));
			int near = 0;
			for (Shell o : shot.shells) {
				double dx = o.at[0] - s.at[0], dy = o.at[1] - s.at[1], dz = o.at[2] - s.at[2];
				if (dx * dx + dy * dy + dz * dz < r * r) near++;
			}
			smokes.add(new Smoke(s.at, s.t - s.rise - age, smokeOf(s) / Math.max(1, near), r, r, null));
		}
	}

	/** Hands the shader the smoke clouds: where each is now, how big and how dense, how it drifts, and its wisps. */
	private void updateSmoke(double t) {
		List<double[]> out = new ArrayList<>();
		for (Smoke sm : smokes) {
			double age = t - sm.born;
			if (age < 0) continue;
			// as wide as its stars have gone (the smoke fills the sphere they swept), then spreading on its own
			sm.spreadMax = Math.max(sm.spreadMax, sm.glow != null && sm.glow.at >= 0 ? sm.glow.lw : sm.size0);
			double size = Math.sqrt(sqr(0.63 * sm.spreadMax) + 2 * sm.spreadRate * age);
			double cx = sm.x + sm.vx * age, cy = sm.y + sm.vy * age, cz = sm.z + sm.vz * age;
			// drawn out along its drift as it ages
			double stretch = 1 + sm.stretchRate * age;
			// builds up as the stars burn, then thins out; the same smoke over a bigger cloud is less dense
			double mass = sm.mass * (1 - Math.exp(-age / 0.7)) * Math.exp(-age / sm.life);
			double density = SMOKE * mass / (size * size * size * stretch);
			if (SMOKE_LOG && sm.glow != null)
				LOG.info("FW-CINE SMOKE t {} born {} spread {} size {} density {} lit {}", String.format("%.3f", t), String.format("%.2f", sm.born),
						String.format("%.1f", sm.spreadMax), String.format("%.1f", size), String.format("%.6f", density), sm.glow.at >= 0);
			if (density < 1e-7) continue;
			// (the shader lights it point by point from the bursts, so a new burst lights the side of a cloud near it)
			out.add(new double[]{cx - pose.x(), cy - pose.y(), cz - pose.z(), size, 0, 0, 0, density, density * size * stretch,
					sm.seed, age, Math.atan2(sm.vz, sm.vx), stretch});
		}
		// the thickest clouds first (density times size: how much smoke a line of sight through them meets)
		out.sort((a, c) -> Double.compare(c[8], a[8]));
		for (int i = 0; i < Math.min(FireworkLights.SMOKE_MAX, out.size()); i++) {
			double[] o = out.get(i);
			FireworkLights.setSmoke(i, o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], o[9], o[10], o[11], o[12]);
		}
	}

	/** How far a shell's stars reach from its centre, in blocks (its shape at its real size). */
	private static double shellRadius(Shell s) {
		BuildShape sh = s.shape;
		return Math.max(sh.sizeX(), Math.max(sh.sizeY(), sh.sizeZ())) * sh.scale() / 2;
	}

	/**
	 * How much smoke a shell leaves: by its size, as a real shell's bursting charge and casing go with its calibre (its
	 * stars burn mostly clean). Its area across, relative to a SMOKE_SHELL_REF-wide shell, up to 3. (It had a floor of a
	 * third, which gave the small figure shells, 30 to 50 blocks wide, 7 to 15 times their share: a glowing cloud
	 * several times the shape.)
	 */
	private static double smokeOf(Shell s) {
		return Math.max(0.01, Math.min(3, sqr(2 * shellRadius(s) / SMOKE_SHELL_REF)));
	}

	private static double sqr(double x) {
		return x * x;
	}

	private static int dim(int rgb, double f) {
		return ((int) (((rgb >> 16) & 255) * f) << 16) | ((int) (((rgb >> 8) & 255) * f) << 8) | (int) ((rgb & 255) * f);
	}

	private static int currentColor(com.fireworkwand.client.BuildSparkParticle spark) {
		var q = (com.fireworkwand.cine.mixin.SingleQuadParticleAccessor) spark;
		return ((int) (q.fwcine$r() * 255) << 16) | ((int) (q.fwcine$g() * 255) << 8) | (int) (q.fwcine$b() * 255);
	}

	/** Coasting stars: the outward speed v becomes v / (1 + k v) each tick, and after the onset the fall is added. */
	private static double frac(double x) {
		return x - Math.floor(x);
	}

	private void coast() {
		var it = coasting.entrySet().iterator();
		while (it.hasNext()) {
			var e = it.next();
			if (!e.getKey().isAlive()) {
				it.remove();
				continue;
			}
			ParticleAccessor p = (ParticleAccessor) e.getKey();
			Coast co = e.getValue();
			double f = 1 / (1 + co.k * Math.sqrt(co.ox * co.ox + co.oy * co.oy + co.oz * co.oz));
			co.ox *= f;
			co.oy *= f;
			co.oz *= f;
			if (co.dissolveTick >= 0 && p.fwcine$age() >= co.dissolveTick) {
				co.onset = p.fwcine$age();
				if (co.tail > 0) streaks.add(new Streak(e.getKey(), 0, 1000, co.tail, 1));
				co.dissolveTick = -1;
			}
			if (p.fwcine$age() >= co.onset) co.sink = Math.min(co.sinkMax, co.sink + co.pull);
			p.fwcine$setXd(co.ox);
			p.fwcine$setYd(co.oy - co.sink);
			p.fwcine$setZd(co.oz);
		}
	}

	private void drawStreaks() {
		if (pose == null) return;
		for (int i = streaks.size() - 1; i >= 0; i--) {
			Streak st = streaks.get(i);
			ParticleAccessor p = (ParticleAccessor) st.spark;
			double x = p.fwcine$x(), y = p.fwcine$y(), z = p.fwcine$z();
			if (st.started) trail(st.lx, st.ly, st.lz, x, y, z, st.spark.getQuadSize(0) * 0.6F, dim(currentColor(st.spark), 0.55), st.life, 0.5,
					sparkGlow.get(st.spark), st.gap);
			st.started = true;
			st.lx = x; st.ly = y; st.lz = z;
			if (--st.ticksLeft <= 0 || !st.spark.isAlive()) streaks.remove(i);
		}
	}

	/** How much a shell is pulled toward the camera (1 = not at all), so far shells stay inside the far plane. */
	private double proxyFactor(Shell s) {
		if (pose == null) return 1;
		double dx = s.at[0] - pose.x(), dy = s.at[1] - pose.y(), dz = s.at[2] - pose.z();
		double d = Math.sqrt(dx * dx + dy * dy + dz * dz);
		return d > shot.proxyBeyond() ? shot.proxyBeyond() / d : 1;
	}

	private double[] toward(double[] p, double f) {
		return new double[]{pose.x() + (p[0] - pose.x()) * f, pose.y() + (p[1] - pose.y()) * f, pose.z() + (p[2] - pose.z()) * f};
	}

	private void burst(Minecraft mc, Shell real) {
		double f = proxyFactor(real);
		Shell s = real;
		if (f < 1) {
			BuildShape sh = real.shape;
			BuildShape scaled = new BuildShape(sh.sizeX(), sh.sizeY(), sh.sizeZ(), sh.palette(), sh.voxels(), (float) (sh.scale() * f), sh.surfaceOnly());
			s = new Shell(real.t, toward(real.at, f), toward(real.from, f), real.rise, scaled, real.fades, real.trail, real.twinkle,
					(float) (real.star * f), real.rocketColor, real.streak, real.streakLife, real.look.scaled((float) f));
		}
		FireworkExplosion explosion = new FireworkExplosion(FireworkExplosion.Shape.LARGE_BALL, new IntArrayList(new int[]{0xFFFFFF}),
				s.fades, s.trail, s.twinkle);
		BuildFireworkStarter starter = new BuildFireworkStarter(mc.level, s.at[0], s.at[1], s.at[2],
				List.of(new BuildFireworkStarter.Pending(0, explosion, s.shape)), false);
		// explode right now, so this shell's sparks can be recognised as they are made
		Glow glow = new Glow(real.at, s.at, f, shotTicks / 20.0);
		exploding = s;
		glowing = glow;
		try {
			starter.tick();
		} finally {
			exploding = null;
			glowing = null;
		}
		glow.stars = glow.sparks.size();
		if (!glow.sparks.isEmpty()) {
			glows.add(glow);
			smokes.add(new Smoke(real.at, glow.born, smokeOf(real), 3, shellRadius(real), glow));
		}
		LOG.info("FW-CINE LIGHT burst at {} s: {} stars, {} blocks across, shell {} blocks wide, smoke {}", String.format("%.2f", real.t),
				glow.sparks.size(), real.star, String.format("%.0f", 2 * shellRadius(real)), String.format("%.2f", smokeOf(real)));
		rocketLast.remove(real);
	}

	// ---------------------------------------------------------------- helpers

	/** Removes logs and leaves in each box (this edits the world copy used for filming, never the original). */
	private void clearTrees(Minecraft mc) {
		if (clearTrees.isEmpty()) return;
		onServer(mc, player -> {
			var level = player.level();
			int removed = 0;
			for (int[] b : clearTrees) {
				for (int x = Math.min(b[0], b[3]); x <= Math.max(b[0], b[3]); x++)
					for (int z = Math.min(b[2], b[5]); z <= Math.max(b[2], b[5]); z++)
						for (int y = Math.min(b[1], b[4]); y <= Math.max(b[1], b[4]); y++) {
							var pos = new net.minecraft.core.BlockPos(x, y, z);
							var st = level.getBlockState(pos);
							if (st.is(net.minecraft.tags.BlockTags.LEAVES) || st.is(net.minecraft.tags.BlockTags.LOGS)) {
								level.setBlock(pos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 2 | 16);
								removed++;
							}
						}
			}
			LOG.info("FW-CINE INFO cleared {} tree blocks", removed);
		});
	}

	/** Applies the set dressing, in order. Each op: "clear" (a..b to air), "box", "disc" or "ring" of a block, "floodlight", "dim", "wash". */
	private void dress(Minecraft mc) {
		if (dress.isEmpty()) return;
		onServer(mc, player -> {
			var level = player.level();
			int changed = 0;
			for (JsonObject d : dress) {
				String op = d.get("op").getAsString();
				if (op.equals("blocks")) {
					changed += blocks(level, Path.of(d.get("file").getAsString()));
					continue;
				}
				if (op.equals("floodlight")) {
					if (filming(d)) changed += floodlight(level, d);
					continue;
				}
				if (op.equals("wash")) {
					if (filming(d)) changed += wash(level, d);
					continue;
				}
				if (op.equals("dim")) {
					if (filming(d)) changed += dim(level, d);
					continue;
				}
				var state = d.has("block")
						? net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(net.minecraft.resources.Identifier.parse(d.get("block").getAsString())).defaultBlockState()
						: net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
				if (op.equals("clear") || op.equals("box")) {
					double[] a = vec(d.getAsJsonArray("a")), b = vec(d.getAsJsonArray("b"));
					for (int x = (int) Math.min(a[0], b[0]); x <= (int) Math.max(a[0], b[0]); x++)
						for (int y = (int) Math.min(a[1], b[1]); y <= (int) Math.max(a[1], b[1]); y++)
							for (int z = (int) Math.min(a[2], b[2]); z <= (int) Math.max(a[2], b[2]); z++) {
								var pos = new net.minecraft.core.BlockPos(x, y, z);
								if (op.equals("clear") && level.getBlockState(pos).isAir()) continue;
								level.setBlock(pos, state, 2 | 16);
								changed++;
							}
				} else {
					double[] c = vec(d.getAsJsonArray("c"));
					double r0 = op.equals("ring") ? d.get("r0").getAsDouble() : -1, r1 = d.get("r").getAsDouble();
					int ri = (int) Math.ceil(r1);
					for (int x = -ri; x <= ri; x++)
						for (int z = -ri; z <= ri; z++) {
							double rr = Math.sqrt(x * x + z * z);
							if (rr <= r1 && rr >= r0) {
								level.setBlock(new net.minecraft.core.BlockPos((int) c[0] + x, (int) c[1], (int) c[2] + z), state, 2 | 16);
								changed++;
							}
						}
				}
			}
			LOG.info("FW-CINE INFO set dressing changed {} blocks", changed);
		});
	}

	/** True if this run films any of the shots a dressing op is for (all shots, if it names none). */
	private boolean filming(JsonObject d) {
		String only = System.getProperty("fwcine.only");
		if (!d.has("shots") || only == null || only.isBlank()) return true;
		List<String> names = List.of(only.split(","));
		for (JsonElement e : d.getAsJsonArray("shots")) if (names.contains(e.getAsString())) return true;
		return false;
	}

	/**
	 * Lights a bridge approach: invisible lights just off its side faces, every 3 blocks up and along and dim enough that
	 * they blend into an even wash (level 15 every 6 blocks made a grid of bright spots), and a row of lamps on the edges
	 * of its deck every 12 blocks. "path": the middle of the deck (x, z), "half": how far either side to
	 * look, "y": the heights to light. Only fills air (or resets a light already there), and running it again changes nothing.
	 */
	private static int floodlight(net.minecraft.server.level.ServerLevel level, JsonObject d) {
		JsonArray path = d.getAsJsonArray("path");
		double half = d.get("half").getAsDouble();
		int y0 = d.getAsJsonArray("y").get(0).getAsInt(), y1 = d.getAsJsonArray("y").get(1).getAsInt();
		var unlit = net.minecraft.world.level.block.Blocks.LIGHT.defaultBlockState();
		var lamp = net.minecraft.world.level.block.Blocks.SEA_LANTERN.defaultBlockState();
		var pos = new net.minecraft.core.BlockPos.MutableBlockPos();
		var registry = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
		var dark = registry.getValue(net.minecraft.resources.Identifier.parse("minecraft:cyan_terracotta"));
		var gray = registry.getValue(net.minecraft.resources.Identifier.parse("minecraft:light_gray_concrete"));
		var brick = registry.getValue(net.minecraft.resources.Identifier.parse("minecraft:stone_bricks"));
		var pale = registry.getValue(net.minecraft.resources.Identifier.parse("minecraft:white_concrete")).defaultBlockState();
		java.util.Set<Long> seen = new java.util.HashSet<>();
		int changed = 0, recolored = 0;
		double along = 0;
		for (int i = 0; i + 1 < path.size(); i++) {
			double[] a = {path.get(i).getAsJsonArray().get(0).getAsDouble(), path.get(i).getAsJsonArray().get(1).getAsDouble()};
			double[] b = {path.get(i + 1).getAsJsonArray().get(0).getAsDouble(), path.get(i + 1).getAsJsonArray().get(1).getAsDouble()};
			double len = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / len, uz = (b[1] - a[1]) / len;
			for (int x = (int) Math.floor(Math.min(a[0], b[0]) - half); x <= Math.max(a[0], b[0]) + half; x++) {
				for (int z = (int) Math.floor(Math.min(a[1], b[1]) - half); z <= Math.max(a[1], b[1]) + half; z++) {
					double s = (x - a[0]) * ux + (z - a[1]) * uz, off = Math.abs((x - a[0]) * uz - (z - a[1]) * ux);
					if (s < (i == 0 ? 0 : -8) || s > len + 8 || off > half) continue;
					if (!seen.add(net.minecraft.core.BlockPos.asLong(x, 0, z))) continue;
					// the city data builds these in stone bricks and cyan terracotta, brown in lamplight (as light grey concrete
					// does, less so) next to the pale bridge: use the white concrete of its towers
					for (int y = y0; y <= y1; y++) {
						var wall = level.getBlockState(pos.set(x, y, z));
						if (!wall.is(dark) && !wall.is(gray) && !wall.is(brick)) continue;
						level.setBlock(new net.minecraft.core.BlockPos(x, y, z), pale, 2 | 16);
						recolored++;
					}
					boolean gx = Math.floorMod(x, 3) == 0, gz = Math.floorMod(z, 3) == 0;
					if (gx || gz) {
						for (int y = y0; y <= y1; y++) {
							if (Math.floorMod(y, 3) != 0) continue;
							// strongest at the water, fading upward: the real anchorages are lit from below
							var light = unlit.setValue(net.minecraft.world.level.block.LightBlock.LEVEL, Math.max(8, 12 - (y - y0) / 14));
							var here = level.getBlockState(pos.set(x, y, z));
							if (here == light || !here.isAir() && !here.is(unlit.getBlock())) continue;
							// a wall to the north or south is lit on every 3rd x, one to the east or west on every 3rd z
							boolean wall = gx && (built(level, pos.set(x, y, z - 1)) || built(level, pos.set(x, y, z + 1)))
									|| gz && (built(level, pos.set(x - 1, y, z)) || built(level, pos.set(x + 1, y, z)));
							if (!wall) continue;
							level.setBlock(new net.minecraft.core.BlockPos(x, y, z), light, 2 | 16);
							changed++;
						}
					}
					// lamps along the deck edges
					if (Math.floorMod((long) Math.floor(along + s), 12L) != 0) continue;
					int top = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, x, z) - 1;
					if (top < y0 + 14 || top > y1 || level.getBlockState(pos.set(x, top, z)).is(lamp.getBlock()) || !built(level, pos)) continue;
					boolean edge = false;
					for (int[] n : new int[][]{{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
						int h = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, x + n[0], z + n[1]) - 1;
						edge |= h < top - 5;
					}
					if (!edge) continue;
					level.setBlock(new net.minecraft.core.BlockPos(x, top + 1, z), lamp, 2 | 16);
					changed++;
				}
			}
			along += len;
		}
		LOG.info("FW-CINE INFO floodlight: {} columns, {} lights and lamps, {} walls repainted", seen.size(), changed, recolored);
		return changed + recolored;
	}

	/**
	 * Thins out a building's invisible lights in the box a..b: a share "keep" of its bays (6 blocks wide, 5 high) stay lit,
	 * at "level"; the rest go dark. The same bays every time, so running it again changes nothing.
	 */
	private static int dim(net.minecraft.server.level.ServerLevel level, JsonObject d) {
		double[] a = vec(d.getAsJsonArray("a")), b = vec(d.getAsJsonArray("b"));
		double keep = d.get("keep").getAsDouble();
		var lit = net.minecraft.world.level.block.Blocks.LIGHT.defaultBlockState()
				.setValue(net.minecraft.world.level.block.LightBlock.LEVEL, d.get("level").getAsInt());
		var air = net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
		var pos = new net.minecraft.core.BlockPos.MutableBlockPos();
		int changed = 0, kept = 0;
		for (int x = (int) a[0]; x <= b[0]; x++)
			for (int z = (int) a[2]; z <= b[2]; z++)
				for (int y = (int) a[1]; y <= b[1]; y++) {
					var st = level.getBlockState(pos.set(x, y, z));
					if (!st.is(net.minecraft.world.level.block.Blocks.LIGHT)) continue;
					double u = frac(Math.sin(Math.floorDiv(x, 6) * 127.1 + Math.floorDiv(y, 5) * 311.7 + Math.floorDiv(z, 6) * 74.7) * 43758.5453);
					var to = u < keep ? lit : air;
					if (u < keep) kept++;
					if (st == to) continue;
					level.setBlock(new net.minecraft.core.BlockPos(x, y, z), to, 2 | 16);
					changed++;
				}
		LOG.info("FW-CINE INFO dim: {} lights changed, {} kept", changed, kept);
		return changed;
	}

	/**
	 * Places the blocks listed in a file (cine/showcase.py): the length of the table of block names, the number of blocks, the
	 * names, one a line, and x, y, z and place in the table for each. Once per world and file: a note in the world's folder says so.
	 */
	private static int blocks(net.minecraft.server.level.ServerLevel level, Path file) {
		try {
			Path note = level.getServer().getWorldPath(net.minecraft.world.level.storage.LevelResource.ROOT).resolve("fwcine_" + file.getFileName() + ".txt");
			byte[] all = Files.readAllBytes(file);
			String sum = String.valueOf(java.util.Arrays.hashCode(all));
			if (Files.exists(note) && Files.readString(note).equals(sum)) return 0;
			var in = java.nio.ByteBuffer.wrap(all).order(java.nio.ByteOrder.LITTLE_ENDIAN);
			byte[] text = new byte[in.getInt()];
			int n = in.getInt(), changed = 0;
			in.get(text);
			var states = java.util.Arrays.stream(new String(text, java.nio.charset.StandardCharsets.UTF_8).split("\n"))
					.map(s -> { // ("light:8" is a light block of that level)
						String[] p = s.split(":");
						var b = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(net.minecraft.resources.Identifier.parse("minecraft:" + p[0])).defaultBlockState();
						return p.length == 1 ? b : b.setValue(net.minecraft.world.level.block.LightBlock.LEVEL, Integer.parseInt(p[1]));
					})
					.toArray(net.minecraft.world.level.block.state.BlockState[]::new);
			for (int i = 0; i < n; i++) {
				var pos = new net.minecraft.core.BlockPos(in.getInt(), in.getInt(), in.getInt());
				if (level.setBlock(pos, states[in.getInt()], 2 | 16)) changed++;
				if (i % 400_000 == 0) LOG.info("FW-CINE INFO placing {}: {} of {}", file.getFileName(), i, n);
			}
			Files.writeString(note, sum);
			return changed;
		} catch (IOException e) {
			LOG.error("FW-CINE ERROR cannot place {}: {}", file, e.toString());
			return 0;
		}
	}

	/**
	 * Evens out a floodlit building in the box a..b: takes away its full-strength invisible lights and lights every open
	 * cell against its outside walls instead, from "level"[0] at the bottom to "level"[1] at the top. Lights under a roof
	 * are turned down to match; dimmer ones (lit windows) stay. Running it again changes nothing.
	 */
	private static int wash(net.minecraft.server.level.ServerLevel level, JsonObject d) {
		double[] a = vec(d.getAsJsonArray("a")), b = vec(d.getAsJsonArray("b"));
		double low = d.getAsJsonArray("level").get(0).getAsDouble(), high = d.getAsJsonArray("level").get(1).getAsDouble();
		var strength = net.minecraft.world.level.block.LightBlock.LEVEL;
		var unlit = net.minecraft.world.level.block.Blocks.LIGHT.defaultBlockState();
		var air = net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
		var pos = new net.minecraft.core.BlockPos.MutableBlockPos();
		int removed = 0, placed = 0;
		for (int y = (int) a[1]; y <= b[1]; y++) {
			var light = unlit.setValue(strength, (int) Math.round(low + (high - low) * (y - a[1]) / Math.max(1, b[1] - a[1])));
			for (int x = (int) a[0]; x <= b[0]; x++)
				for (int z = (int) a[2]; z <= b[2]; z++) {
					var here = level.getBlockState(pos.set(x, y, z));
					boolean old = here.is(unlit.getBlock());
					if (!here.isAir() && !old) continue;
					boolean wall = built(level, pos.set(x - 1, y, z)) || built(level, pos.set(x + 1, y, z))
							|| built(level, pos.set(x, y, z - 1)) || built(level, pos.set(x, y, z + 1));
					if (wall && outside(level, x, y, z)) {
						if (here == light) continue;
						level.setBlock(new net.minecraft.core.BlockPos(x, y, z), light, 2 | 16);
						placed++;
					} else if (old && here.getValue(strength) == 15) {
						level.setBlock(new net.minecraft.core.BlockPos(x, y, z), outside(level, x, y, z) ? air : light, 2 | 16);
						removed++;
					}
				}
		}
		LOG.info("FW-CINE INFO wash: {} lights placed, {} bright ones removed or turned down", placed, removed);
		return placed + removed;
	}

	/** True for a cell open to the sky, or within 3 blocks of one that is (below a cornice, in a shallow porch). */
	private static boolean outside(net.minecraft.server.level.ServerLevel level, int x, int y, int z) {
		var pos = new net.minecraft.core.BlockPos.MutableBlockPos();
		for (int[] n : new int[][]{{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
			for (int k = 0; k <= 3; k++) {
				int xx = x + n[0] * k, zz = z + n[1] * k;
				if (k > 0 && built(level, pos.set(xx, y, zz))) break;
				if (level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, xx, zz) <= y) return true;
			}
		return false;
	}

	/** True for a block of a structure: not air, water, a light, a lamp or a tree. */
	private static boolean built(net.minecraft.server.level.ServerLevel level, net.minecraft.core.BlockPos pos) {
		var st = level.getBlockState(pos);
		return !st.isAir() && st.getFluidState().isEmpty() && !st.is(net.minecraft.world.level.block.Blocks.LIGHT)
				&& !st.is(net.minecraft.world.level.block.Blocks.SEA_LANTERN)
				&& !st.is(net.minecraft.tags.BlockTags.LEAVES) && !st.is(net.minecraft.tags.BlockTags.LOGS);
	}

	/** -Dfwcine.probe=x,z;x,z;... logs the top solid block of each column (for placing cameras and shells). */
	private void probe(Minecraft mc) {
		String spec = System.getProperty("fwcine.probe");
		if (spec == null || spec.isBlank()) return;
		onServer(mc, player -> {
			for (String part : spec.split(";")) {
				String[] xz = part.split(",");
				int x = Integer.parseInt(xz[0].trim()), z = Integer.parseInt(xz[1].trim());
				var level = player.level();
				level.getChunk(x >> 4, z >> 4); // loads it
				int top = level.getMinY();
				for (int y = level.getMaxY(); y > level.getMinY(); y--) {
					if (!level.getBlockState(new net.minecraft.core.BlockPos(x, y, z)).isAir()) {
						top = y;
						break;
					}
				}
				LOG.info("FW-CINE PROBE {} {} top={}", x, z, top);
			}
		});
	}

	private void moveServerPlayer(Minecraft mc, Pose p) {
		onServer(mc, player -> player.connection.teleport(p.x(), p.y(), p.z(), p.yaw(), p.pitch()));
	}

	private void command(Minecraft mc, String cmd) {
		LOG.info("FW-CINE INFO /{}", cmd);
		onServer(mc, player -> player.level().getServer().getCommands()
				.performPrefixedCommand(player.createCommandSourceStack().withSuppressedOutput(), cmd));
	}

	private void onServer(Minecraft mc, Consumer<ServerPlayer> task) {
		MinecraftServer server = mc.getSingleplayerServer();
		if (server == null || mc.player == null) return;
		server.execute(() -> {
			ServerPlayer p = server.getPlayerList().getPlayer(mc.player.getUUID());
			if (p != null) task.accept(p);
		});
	}

	/** Opening a world with a height datapack asks for confirmation in 26.4: accept without a backup. */
	private void dismissPrompts(Minecraft mc) {
		net.minecraft.client.gui.screens.Screen s = mc.gui.screen();
		if (s == null || s == lastPrompt) return;
		try {
			if (s instanceof net.minecraft.client.gui.screens.BackupConfirmScreen b) {
				lastPrompt = s;
				var f = net.minecraft.client.gui.screens.BackupConfirmScreen.class.getDeclaredField("onProceed");
				f.setAccessible(true);
				((net.minecraft.client.gui.screens.BackupConfirmScreen.Listener) f.get(b)).proceed(false, false);
			} else if (s instanceof net.minecraft.client.gui.screens.ConfirmScreen c) {
				lastPrompt = s;
				var f = net.minecraft.client.gui.screens.ConfirmScreen.class.getDeclaredField("callback");
				f.setAccessible(true);
				((it.unimi.dsi.fastutil.booleans.BooleanConsumer) f.get(c)).accept(true);
			}
		} catch (ReflectiveOperationException e) {
			LOG.info("FW-CINE FAIL prompt {}", e.toString());
		}
	}
}
