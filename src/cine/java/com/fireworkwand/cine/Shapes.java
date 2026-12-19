package com.fireworkwand.cine;

import com.fireworkwand.BuildShape;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Firework shells built in code: the same {@link BuildShape} a player gets from {@code /fireworkstar}, but drawn
 * from formulas instead of captured from blocks. Local axes are the mod's: x right, y up, z away from the viewer.
 */
public final class Shapes {
	private Shapes() {
	}

	/** Colour names map to blocks, so the mod samples their textures just as it does for a real build. */
	public static BlockState block(String name) {
		String n = name.toLowerCase(Locale.ROOT);
		return switch (n) {
			case "gold" -> Blocks.GOLD_BLOCK.defaultBlockState();
			case "glow" -> Blocks.GLOWSTONE.defaultBlockState();
			case "silver" -> Blocks.SEA_LANTERN.defaultBlockState();
			case "ice" -> Blocks.PACKED_ICE.defaultBlockState();
			case "amethyst" -> Blocks.AMETHYST_BLOCK.defaultBlockState();
			case "emerald" -> Blocks.EMERALD_BLOCK.defaultBlockState();
			case "diamond" -> Blocks.DIAMOND_BLOCK.defaultBlockState();
			case "redstone" -> Blocks.REDSTONE_BLOCK.defaultBlockState();
			case "lapis" -> Blocks.LAPIS_BLOCK.defaultBlockState();
			default -> {
				if (n.startsWith("wool_")) {
					DyeColor wool = DyeColor.byName(n.substring(5), null);
					if (wool != null) yield Blocks.WOOL.pick(wool).defaultBlockState();
				}
				DyeColor dye = DyeColor.byName(n, null);
				if (dye == null) throw new IllegalArgumentException("unknown firework colour " + name);
				yield Blocks.CONCRETE.pick(dye).defaultBlockState();
			}
		};
	}

	/**
	 * Rough average texture colours of the common coloured blocks (concrete, wool and a few bright ones). The mod
	 * samples the real textures; these only choose the block a player would reach for.
	 */
	private static final Object[][] BLOCK_COLOURS = {
			{"white", 0xCFD5D6}, {"orange", 0xE06101}, {"magenta", 0xA9309F}, {"light_blue", 0x2389C7}, {"yellow", 0xF1AF15},
			{"lime", 0x5EA918}, {"pink", 0xD5658E}, {"gray", 0x373A3E}, {"light_gray", 0x7D7D73}, {"cyan", 0x157788},
			{"purple", 0x64209C}, {"blue", 0x2C2E8F}, {"brown", 0x603C20}, {"green", 0x495B24}, {"red", 0x8E2121},
			{"black", 0x080A0F},
			{"wool_white", 0xE9ECEC}, {"wool_orange", 0xF07613}, {"wool_magenta", 0xBD44B3}, {"wool_light_blue", 0x3AAFD9},
			{"wool_yellow", 0xF8C527}, {"wool_lime", 0x70B919}, {"wool_pink", 0xED8DAC}, {"wool_light_gray", 0x8E8E86},
			{"wool_cyan", 0x158991}, {"wool_purple", 0x792AAC}, {"wool_blue", 0x35399D}, {"wool_red", 0xA02722},
			{"gold", 0xF6D03D}, {"glow", 0xAB8354}, {"silver", 0xACC7BE}, {"ice", 0x8DB4FA}, {"amethyst", 0x8562BF},
			{"emerald", 0x2ACB58}, {"diamond", 0x62EDE4}, {"redstone", 0xAF1805}, {"lapis", 0x1F438C}};

	/** The coloured block nearest to an exact colour (red-mean distance, a cheap perceptual one). */
	public static String nearestBlock(int rgb) {
		int r = (rgb >> 16) & 255, g = (rgb >> 8) & 255, b = rgb & 255;
		String best = "white";
		double bestD = Double.MAX_VALUE;
		for (Object[] e : BLOCK_COLOURS) {
			int c = (Integer) e[1];
			int r2 = (c >> 16) & 255, g2 = (c >> 8) & 255, b2 = c & 255;
			double rm = (r + r2) / 2.0, dr = r - r2, dg = g - g2, db = b - b2;
			double d = (2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db;
			if (d < bestD) {
				bestD = d;
				best = (String) e[0];
			}
		}
		return best;
	}

	/** Collects voxels, one colour each, then packs them into a BuildShape. */
	static final class Canvas {
		final Map<Long, Integer> cells = new LinkedHashMap<>();
		final List<BlockState> palette = new ArrayList<>();

		Canvas(List<String> colors) {
			for (String c : colors) palette.add(block(c));
		}

		int color(int i) {
			return Math.floorMod(i, palette.size());
		}

		void set(int x, int y, int z, int color) {
			cells.put(key(x, y, z), color(color));
		}

		void setRounded(double x, double y, double z, int color) {
			set((int) Math.round(x), (int) Math.round(y), (int) Math.round(z), color);
		}

		/** A dotted line, one voxel about every {@code step}. */
		void line(double x0, double y0, double x1, double y1, double step, int color) {
			double len = Math.hypot(x1 - x0, y1 - y0);
			int n = Math.max(1, (int) Math.round(len / step));
			for (int i = 0; i <= n; i++) {
				double t = i / (double) n;
				setRounded(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0, color);
			}
		}

		/** A dotted ellipse arc from angle a0 to a1 (radians, 0 = right, counter-clockwise). */
		void arc(double cx, double cy, double rx, double ry, double a0, double a1, double step, int color) {
			double len = Math.abs(a1 - a0) * (rx + ry) / 2;
			int n = Math.max(2, (int) Math.round(len / step));
			for (int i = 0; i <= n; i++) {
				double a = a0 + (a1 - a0) * i / n;
				setRounded(cx + rx * Math.cos(a), cy + ry * Math.sin(a), 0, color);
			}
		}

		static long key(int x, int y, int z) {
			return ((long) (x + 1024) << 22) | ((long) (y + 1024) << 11) | (z + 1024);
		}

		BuildShape build(float scale) {
			int minX = Integer.MAX_VALUE, minY = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE;
			int maxX = Integer.MIN_VALUE, maxY = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;
			for (long k : cells.keySet()) {
				int x = (int) (k >> 22) - 1024, y = (int) ((k >> 11) & 2047) - 1024, z = (int) (k & 2047) - 1024;
				minX = Math.min(minX, x); maxX = Math.max(maxX, x);
				minY = Math.min(minY, y); maxY = Math.max(maxY, y);
				minZ = Math.min(minZ, z); maxZ = Math.max(maxZ, z);
			}
			if (maxX - minX >= BuildShape.MAX_AXIS || maxY - minY >= BuildShape.MAX_AXIS || maxZ - minZ >= BuildShape.MAX_AXIS) {
				throw new IllegalArgumentException("shape too big for a star");
			}
			byte[] voxels = new byte[cells.size() * BuildShape.BYTES_PER_VOXEL];
			int i = 0;
			for (Map.Entry<Long, Integer> e : cells.entrySet()) {
				long k = e.getKey();
				int x = (int) (k >> 22) - 1024, y = (int) ((k >> 11) & 2047) - 1024, z = (int) (k & 2047) - 1024;
				voxels[i++] = (byte) (x - minX);
				voxels[i++] = (byte) (y - minY);
				voxels[i++] = (byte) (z - minZ);
				voxels[i++] = (byte) (e.getValue() >> 8);
				voxels[i++] = (byte) (int) e.getValue();
			}
			return new BuildShape(maxX - minX + 1, maxY - minY + 1, maxZ - minZ + 1, List.copyOf(palette), voxels, scale, true);
		}
	}

	/**
	 * Builds the named shell.
	 *
	 * @param r      radius in voxels (the shell is about 2r voxels across)
	 * @param scale  blocks per voxel in the sky
	 * @param colors colour names; each shape documents what its colours are for
	 */
	public static BuildShape make(String name, int r, float scale, List<String> colors) {
		return make(name, r, scale, colors, 400);
	}

	/** @param stars how many stars a spherical shell has (real shells: a few hundred) */
	public static BuildShape make(String name, int r, float scale, List<String> colors, int stars) {
		Canvas c = new Canvas(colors);
		switch (name) {
			// a real shell: a few hundred stars spread evenly over a sphere. colours: stars, then optional core (pistil)
			case "peony" -> {
				stars(c, r, stars, 0);
				if (colors.size() > 1) stars(c, r * 0.42, Math.max(12, stars / 4), 1);
			}
			// colours: outer shell, inner shell
			case "double" -> {
				stars(c, r, stars, 0);
				stars(c, r * 0.6, Math.max(12, stars / 2), 1);
			}
			// solid voxel shell (every block of a sphere's surface). colours: shell, optional core
			case "ball" -> {
				sphere(c, r, 0);
				if (colors.size() > 1) sphere(c, Math.max(2, (int) Math.round(r * 0.45)), 1);
			}
			// colours: shell colours cycled by latitude band
			case "bands" -> {
				for (long k : sphereCells(r)) {
					int y = (int) ((k >> 11) & 2047) - 1024;
					int band = (int) Math.floor((y + r) / (2.0 * r + 1) * colors.size());
					c.cells.put(k, c.color(band));
				}
			}
			// colours: planet, ring
			case "saturn" -> {
				sphere(c, Math.max(3, r / 2), 0);
				double tilt = Math.toRadians(22);
				int n = (int) (2 * Math.PI * r * 1.4);
				for (int i = 0; i < n; i++) {
					double a = 2 * Math.PI * i / n;
					for (double rr : new double[]{r * 0.85, r}) {
						double x = rr * Math.cos(a), z = rr * Math.sin(a);
						c.setRounded(x, -z * Math.sin(tilt), z * Math.cos(tilt), 1);
					}
				}
			}
			// colours: outline
			case "heart" -> {
				int n = (int) (r * 9);
				for (int i = 0; i < n; i++) {
					double t = 2 * Math.PI * i / n;
					double x = 16 * Math.pow(Math.sin(t), 3);
					double y = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t);
					c.setRounded(x * r / 16.0, y * r / 16.0, 0, 0);
				}
			}
			// colours: face outline, eyes and smile
			case "smiley" -> {
				c.arc(0, 0, r, r, 0, 2 * Math.PI, 1.0, 0);
				disc(c, -r * 0.35, r * 0.3, r * 0.1, 1);
				disc(c, r * 0.35, r * 0.3, r * 0.1, 1);
				c.arc(0, 0, r * 0.55, r * 0.55, Math.toRadians(200), Math.toRadians(340), 1.0, 1);
			}
			// colours: face outline, eyes, nose and whiskers (Japanese "neko" shell)
			case "cat" -> {
				c.arc(0, -r * 0.1, r, r * 0.85, Math.toRadians(-30), Math.toRadians(210), 1.0, 0);
				c.arc(0, -r * 0.1, r, r * 0.85, Math.toRadians(210), Math.toRadians(330), 1.0, 0);
				// ears
				c.line(-r * 0.86, r * 0.32, -r * 0.75, r * 1.15, 1.0, 0);
				c.line(-r * 0.75, r * 1.15, -r * 0.3, r * 0.72, 1.0, 0);
				c.line(r * 0.86, r * 0.32, r * 0.75, r * 1.15, 1.0, 0);
				c.line(r * 0.75, r * 1.15, r * 0.3, r * 0.72, 1.0, 0);
				disc(c, -r * 0.38, r * 0.12, r * 0.1, 1);
				disc(c, r * 0.38, r * 0.12, r * 0.1, 1);
				disc(c, 0, -r * 0.2, r * 0.06, 1);
				for (int s : new int[]{-1, 1}) {
					c.line(s * r * 0.25, -r * 0.28, s * r * 1.05, -r * 0.15, 1.0, 1);
					c.line(s * r * 0.25, -r * 0.36, s * r * 1.05, -r * 0.45, 1.0, 1);
				}
			}
			// colours: doll, ribbon, face (the "teru teru bozu" charm that wishes for sunshine)
			case "teruteru" -> {
				double hr = r * 0.55, hy = r * 0.35;
				c.arc(0, hy, hr, hr, Math.toRadians(-60), Math.toRadians(240), 1.0, 0);
				// skirt flaring out from the neck
				double ny = hy - hr * 0.87;
				for (int s : new int[]{-1, 1}) c.line(s * hr * 0.5, ny, s * r * 0.95, -r * 0.95, 1.0, 0);
				c.arc(0, -r * 0.55, r * 0.95, r * 0.4, Math.toRadians(195), Math.toRadians(345), 1.0, 0);
				c.line(-hr * 0.5, ny, hr * 0.5, ny, 1.0, 1);
				disc(c, 0, ny, r * 0.07, 1);
				disc(c, -hr * 0.4, hy + hr * 0.1, r * 0.06, 2);
				disc(c, hr * 0.4, hy + hr * 0.1, r * 0.06, 2);
				c.arc(0, hy - hr * 0.05, hr * 0.45, hr * 0.35, Math.toRadians(205), Math.toRadians(335), 1.0, 2);
			}
			// colours: disc, rays
			case "sun" -> {
				for (int y = -r / 2; y <= r / 2; y++)
					for (int x = -r / 2; x <= r / 2; x++)
						if (x * x + y * y <= (r / 2) * (r / 2) && (x + y) % 2 == 0) c.set(x, y, 0, 0);
				for (int k = 0; k < 12; k++) {
					double a = 2 * Math.PI * k / 12;
					c.line(Math.cos(a) * r * 0.65, Math.sin(a) * r * 0.65, Math.cos(a) * r, Math.sin(a) * r, 1.0, 1);
				}
			}
			// colours: petals, centre
			case "sakura" -> {
				int n = (int) (r * 14);
				for (int i = 0; i < n; i++) {
					double t = 2 * Math.PI * i / n;
					double lobe = Math.abs(Math.cos(2.5 * t));
					double notch = Math.pow(lobe, 40) * 0.22;
					double rr = r * (0.45 + 0.55 * Math.pow(lobe, 0.6) - notch);
					c.setRounded(Math.cos(t + Math.PI / 2) * rr, Math.sin(t + Math.PI / 2) * rr, 0, 0);
				}
				disc(c, 0, 0, r * 0.12, 1);
				for (int k = 0; k < 5; k++) {
					double a = Math.PI / 2 + 2 * Math.PI * k / 5;
					c.line(0, 0, Math.cos(a) * r * 0.35, Math.sin(a) * r * 0.35, 1.0, 1);
				}
			}
			// colours: outline
			case "star" -> {
				double[][] pts = new double[10][];
				for (int k = 0; k < 10; k++) {
					double a = Math.PI / 2 + Math.PI * k / 5;
					double rr = k % 2 == 0 ? r : r * 0.42;
					pts[k] = new double[]{Math.cos(a) * rr, Math.sin(a) * rr};
				}
				for (int k = 0; k < 10; k++) c.line(pts[k][0], pts[k][1], pts[(k + 1) % 10][0], pts[(k + 1) % 10][1], 1.0, 0);
			}
			// colours: canopy, handle, heart (the "ai-ai gasa" umbrella that pairs two names)
			case "umbrella" -> {
				c.arc(0, 0, r, r * 0.7, 0, Math.PI, 1.0, 0);
				for (int k = 0; k < 4; k++) {
					double x0 = -r + k * r / 2.0;
					c.arc(x0 + r / 4.0, 0, r / 4.0, r * 0.12, Math.PI, 2 * Math.PI, 1.0, 0);
				}
				c.line(0, r * 0.7, 0, -r * 0.9, 1.0, 1);
				c.arc(-r * 0.12, -r * 0.9, r * 0.12, r * 0.12, Math.PI, 2 * Math.PI, 1.0, 1);
				c.line(0, r * 0.95, 0, r * 0.7, 1.0, 0);
				if (colors.size() > 2) {
					int n = (int) (r * 3);
					for (int i = 0; i < n; i++) {
						double t = 2 * Math.PI * i / n;
						double x = 16 * Math.pow(Math.sin(t), 3);
						double y = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t);
						c.setRounded(x * r / 80.0, r * 0.95 + 0.2 * r + y * r / 80.0, 0, 2);
					}
				}
			}
			// colours: ring colours, cycled around
			case "ring" -> {
				int n = (int) (2 * Math.PI * r * 1.2);
				for (int i = 0; i < n; i++) {
					double a = 2 * Math.PI * i / n;
					c.setRounded(Math.cos(a) * r, Math.sin(a) * r, 0, i * colors.size() / n);
				}
			}
			default -> throw new IllegalArgumentException("unknown firework shape " + name);
		}
		return c.build(scale);
	}

	/**
	 * A shell from a file: a flat picture (cine/zodiac.py, points [x, y, colour]) or a 3D model (cine/zodiac3d.py,
	 * points [x, y, z, colour] with z toward the model's right side). {"colors": [names], "points": [...]}, y up.
	 * Colours given here replace the file's, in order (cycling). {@code yaw} turns a 3D model so its nose (+x) swings
	 * toward the viewer by that many degrees; before that, {@code roll} banks it about its length (right side down)
	 * and {@code pitch} raises its nose. Points are placed on a grid finer than the model's, so turned models keep
	 * every star; {@code scale} stays blocks per model cell.
	 */
	public static BuildShape image(java.nio.file.Path file, float scale, List<String> override, double yaw) throws java.io.IOException {
		return image(file, scale, override, yaw, 0, 0, 0);
	}

	/**
	 * As above; {@code cells} (if above 0) resamples the model to that many grid cells across its widest extent, so a
	 * shape small on screen gets fewer, larger stars instead of a clump, and a big one keeps its detail.
	 */
	public static BuildShape image(java.nio.file.Path file, float scale, List<String> override, double yaw, double pitch,
			double roll, int cells) throws java.io.IOException {
		com.google.gson.JsonObject j = com.google.gson.JsonParser.parseString(java.nio.file.Files.readString(file)).getAsJsonObject();
		List<String> cols = new ArrayList<>();
		for (var e : j.getAsJsonArray("colors")) cols.add(e.getAsString());
		if (override != null && !override.isEmpty()) {
			for (int i = 0; i < cols.size(); i++) cols.set(i, override.get(i % override.size()));
		}
		var pts = j.getAsJsonArray("points");
		int n = pts.size();
		double[] px = new double[n], py = new double[n], pz = new double[n];
		int[] pc = new int[n];
		double sx = 0, sy = 0, sz = 0;
		for (int i = 0; i < n; i++) {
			var a = pts.get(i).getAsJsonArray();
			boolean solid = a.size() == 4;
			px[i] = a.get(0).getAsInt();
			py[i] = a.get(1).getAsInt();
			pz[i] = solid ? a.get(2).getAsInt() : 0;
			pc[i] = a.get(solid ? 3 : 2).getAsInt();
			sx += px[i];
			sy += py[i];
			sz += pz[i];
		}
		double mx = sx / n, my = sy / n, mz = sz / n, cos = Math.cos(Math.toRadians(yaw)), sin = Math.sin(Math.toRadians(yaw));
		double cp = Math.cos(Math.toRadians(pitch)), sp = Math.sin(Math.toRadians(pitch));
		double cr = Math.cos(Math.toRadians(roll)), sr = Math.sin(Math.toRadians(roll));
		double[] rx = new double[n], ry = new double[n], rz = new double[n];
		double ext = 1;
		for (int i = 0; i < n; i++) {
			double x = px[i] - mx, y = py[i] - my, z = pz[i] - mz;
			double y1 = y * cr - z * sr, z1 = y * sr + z * cr; // roll about the length (x)
			double x2 = x * cp - y1 * sp, y2 = x * sp + y1 * cp; // pitch about the side (z)
			rx[i] = x2 * cos + z1 * sin;
			ry[i] = y2;
			rz[i] = -x2 * sin + z1 * cos;
			ext = Math.max(ext, Math.max(Math.abs(rx[i]), Math.max(Math.abs(rz[i]), Math.abs(ry[i]))) * 2);
		}
		boolean turned = yaw != 0 || pitch != 0 || roll != 0;
		double fine = turned ? Math.min(2.0, (BuildShape.MAX_AXIS - 6) / ext) : 1;
		if (cells > 0) fine = Math.min((BuildShape.MAX_AXIS - 6) / ext, cells / ext);
		Canvas c = new Canvas(cols);
		// the mod's z points away from the viewer, the model's toward its right side: the viewer sees its left side
		for (int i = 0; i < n; i++) c.setRounded(rx[i] * fine, ry[i] * fine, rz[i] * fine, pc[i]);
		return c.build((float) (scale / fine));
	}

	private static List<Long> sphereCells(int r) {
		List<Long> out = new ArrayList<>();
		for (int x = -r; x <= r; x++)
			for (int y = -r; y <= r; y++)
				for (int z = -r; z <= r; z++) {
					double d = Math.sqrt(x * x + y * y + z * z);
					if (Math.abs(d - r) < 0.5) out.add(Canvas.key(x, y, z));
				}
		return out;
	}

	/** n stars spread evenly over a sphere of radius r (a Fibonacci lattice). */
	private static void stars(Canvas c, double r, int n, int color) {
		double golden = Math.PI * (3 - Math.sqrt(5));
		for (int i = 0; i < n; i++) {
			double y = 1 - 2 * (i + 0.5) / n;
			double ring = Math.sqrt(1 - y * y);
			double a = golden * i;
			c.setRounded(r * ring * Math.cos(a), r * y, r * ring * Math.sin(a), color);
		}
	}

	private static void sphere(Canvas c, int r, int color) {
		for (long k : sphereCells(r)) c.cells.put(k, c.color(color));
	}

	private static void disc(Canvas c, double cx, double cy, double rad, int color) {
		int rr = (int) Math.ceil(rad);
		for (int y = -rr; y <= rr; y++)
			for (int x = -rr; x <= rr; x++)
				if (x * x + y * y <= rad * rad + 0.5) c.setRounded(cx + x, cy + y, 0, color);
	}
}
