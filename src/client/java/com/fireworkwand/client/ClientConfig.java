package com.fireworkwand.client;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.mojang.logging.LogUtils;
import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;

/**
 * Client-side settings, kept in {@code config/fireworkwand-client.json}. They only change how this player sees build
 * fireworks; other players keep their own.
 */
public final class ClientConfig {
	private static final Logger LOG = LogUtils.getLogger();
	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
	private static final String FILE = "fireworkwand-client.json";

	/** A setting with a few named choices. */
	public interface Choice {
		String name();

		default String id() {
			return name().toLowerCase(Locale.ROOT);
		}
	}

	/** How big each spark of a build firework is drawn. */
	public enum SparkSize implements Choice {
		/** Vanilla's random spark size (0.075 to 0.15), whatever the star's scale. */
		VANILLA,
		/** Sized to the star's scale, so the build reads as a solid shape. */
		SCALED
	}

	/** How the sparks of a build firework move. */
	public enum Style implements Choice {
		/**
		 * Like a display shell: stars coast out to the shape and hold it, then thin out one by one with short tails.
		 * Trail stars streak. Far sparks are never drawn smaller than a pixel or two.
		 */
		SHOW,
		/** Like a vanilla firework: stars fly out, then sink and fade within about 3 seconds. */
		CLASSIC
	}

	/** Which colours the sparks take. */
	public enum Colors implements Choice {
		/** The average colour of each block's texture. */
		BLOCK,
		/** The block colours, more saturated and brighter, as a burning star would look. */
		VIVID
	}

	/** How many sparks build fireworks may use. */
	public enum Sparks implements Choice {
		/** Up to 9,000 sparks per shape, inside vanilla's limit of 16,384 particles. */
		NORMAL(9000, 0),
		/** Every block of a build (up to 32,768) and up to 120,000 build sparks at once. Needs a strong computer. */
		FESTIVAL(32768, 120000);

		/** Most sparks one shape spawns. */
		public final int perShape;
		/** Most build sparks at once (0: vanilla's limit). */
		public final int total;

		Sparks(int perShape, int total) {
			this.perShape = perShape;
			this.total = total;
		}
	}

	private static SparkSize sparkSize = SparkSize.VANILLA;
	private static Style style = Style.SHOW;
	private static Colors colors = Colors.BLOCK;
	private static Sparks sparks = Sparks.NORMAL;

	/**
	 * Set by a tool that draws its own fireworks (the cinematic renderer): it moves and sizes the sparks itself, so
	 * the mod keeps to the classic motion and the given spark budget. Never saved.
	 */
	private static Integer filmBudget;

	private ClientConfig() {
	}

	public static SparkSize sparkSize() {
		return sparkSize;
	}

	public static Style style() {
		return filmBudget != null ? Style.CLASSIC : style;
	}

	public static Colors colors() {
		return colors;
	}

	public static Sparks sparks() {
		return sparks;
	}

	/** Most sparks one shape spawns. */
	public static int sparksPerShape() {
		return filmBudget != null ? filmBudget : sparks.perShape;
	}

	/** Whether far sparks keep a minimum size on screen and far bursts are drawn closer (the show style). */
	public static boolean showDrawing() {
		return filmBudget == null && style == Style.SHOW;
	}

	/** See {@link #filmBudget}. */
	public static void filmOverride(Integer budget) {
		filmBudget = budget;
	}

	public static void setSparkSize(SparkSize v) {
		sparkSize = v;
		save();
	}

	public static void setStyle(Style v) {
		style = v;
		save();
	}

	public static void setColors(Colors v) {
		colors = v;
		save();
	}

	public static void setSparks(Sparks v) {
		sparks = v;
		save();
	}

	private static Path path() {
		return FabricLoader.getInstance().getConfigDir().resolve(FILE);
	}

	private static <E extends Enum<E>> E read(JsonObject json, String key, Class<E> type, E def) {
		if (!json.has(key)) return def;
		try {
			return Enum.valueOf(type, json.get(key).getAsString().toUpperCase(Locale.ROOT));
		} catch (RuntimeException e) {
			LOG.warn("Unknown {} in {}: {}", key, FILE, json.get(key));
			return def;
		}
	}

	public static void load() {
		Path path = path();
		if (!Files.exists(path)) {
			save();
			return;
		}
		try (Reader reader = Files.newBufferedReader(path)) {
			JsonObject json = GSON.fromJson(reader, JsonObject.class);
			if (json != null) {
				sparkSize = read(json, "sparkSize", SparkSize.class, sparkSize);
				style = read(json, "style", Style.class, style);
				colors = read(json, "colors", Colors.class, colors);
				sparks = read(json, "sparks", Sparks.class, sparks);
			}
		} catch (IOException | RuntimeException e) {
			LOG.warn("Could not read {}, using defaults: {}", path, e.toString());
		}
	}

	private static void save() {
		JsonObject json = new JsonObject();
		json.addProperty("sparkSize", sparkSize.id());
		json.addProperty("style", style.id());
		json.addProperty("colors", colors.id());
		json.addProperty("sparks", sparks.id());
		try {
			Files.createDirectories(path().getParent());
			try (Writer writer = Files.newBufferedWriter(path())) {
				GSON.toJson(json, writer);
			}
		} catch (IOException e) {
			LOG.warn("Could not save {}: {}", path(), e.toString());
		}
	}
}
