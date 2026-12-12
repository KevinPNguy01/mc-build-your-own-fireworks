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

	/** How big each spark of a build firework is drawn. */
	public enum SparkSize {
		/** Vanilla's random spark size (0.075 to 0.15), whatever the star's scale. */
		VANILLA,
		/** Sized to the star's scale, so the build reads as a solid shape. */
		SCALED;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}
	}

	private static SparkSize sparkSize = SparkSize.VANILLA;

	private ClientConfig() {
	}

	public static SparkSize sparkSize() {
		return sparkSize;
	}

	public static void setSparkSize(SparkSize size) {
		sparkSize = size;
		save();
	}

	private static Path path() {
		return FabricLoader.getInstance().getConfigDir().resolve(FILE);
	}

	public static void load() {
		Path path = path();
		if (!Files.exists(path)) {
			save();
			return;
		}
		try (Reader reader = Files.newBufferedReader(path)) {
			JsonObject json = GSON.fromJson(reader, JsonObject.class);
			if (json != null && json.has("sparkSize")) {
				sparkSize = SparkSize.valueOf(json.get("sparkSize").getAsString().toUpperCase(Locale.ROOT));
			}
		} catch (IOException | RuntimeException e) {
			LOG.warn("Could not read {}, using defaults: {}", path, e.toString());
		}
	}

	private static void save() {
		JsonObject json = new JsonObject();
		json.addProperty("sparkSize", sparkSize.id());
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
