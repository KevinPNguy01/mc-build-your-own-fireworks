package com.fireworkwand.cine;

import org.joml.Vector4f;

/**
 * The bursts lighting the scene this frame, for the shader: up to {@link #MAX} lights, each a position relative to the
 * camera with the burst's radius, and a linear colour intensity (zero: off). Read by the Iris uniforms fw_light_posN and
 * fw_light_colN.
 */
public final class FireworkLights {
	public static final int MAX = 32;
	/** Smoke clouds the shader draws and lights: up to SMOKE_MAX, each a centre relative to the camera with its size. */
	public static final int SMOKE_MAX = 48;
	private static final Vector4f[] POS = new Vector4f[MAX], COL = new Vector4f[MAX];
	private static final Vector4f[] SMOKE_POS = new Vector4f[SMOKE_MAX], SMOKE_COL = new Vector4f[SMOKE_MAX], SMOKE_EXT = new Vector4f[SMOKE_MAX];

	static {
		for (int i = 0; i < MAX; i++) {
			POS[i] = new Vector4f();
			COL[i] = new Vector4f();
		}
		for (int i = 0; i < SMOKE_MAX; i++) {
			SMOKE_POS[i] = new Vector4f();
			SMOKE_COL[i] = new Vector4f();
			SMOKE_EXT[i] = new Vector4f();
		}
	}

	private FireworkLights() {
	}

	public static Vector4f pos(int i) {
		return POS[i];
	}

	public static Vector4f col(int i) {
		return COL[i];
	}

	public static Vector4f smokePos(int i) {
		return SMOKE_POS[i];
	}

	public static Vector4f smokeCol(int i) {
		return SMOKE_COL[i];
	}

	public static Vector4f smokeExt(int i) {
		return SMOKE_EXT[i];
	}

	static void clear() {
		for (int i = 0; i < MAX; i++) {
			POS[i].zero();
			COL[i].zero();
		}
		for (int i = 0; i < SMOKE_MAX; i++) {
			SMOKE_POS[i].zero();
			SMOKE_COL[i].zero();
			SMOKE_EXT[i].zero();
		}
	}

	/**
	 * A smoke cloud: centre (x, y, z) relative to the camera, its size (density falls by e at that distance), the
	 * light it scatters per unit of smoke (rgb), its density at the centre, a number of its own and its age in seconds
	 * (its wisps: fixed to the cloud, slowly churning), and the way it drifts (an angle in the horizontal, from +x
	 * toward +z) and how many times longer it is that way than across.
	 */
	static void setSmoke(int i, double x, double y, double z, double size, double r, double g, double b, double density, double seed,
			double age, double driftAngle, double stretch) {
		SMOKE_POS[i].set((float) x, (float) y, (float) z, (float) size);
		SMOKE_COL[i].set((float) (r * density), (float) (g * density), (float) (b * density), (float) density);
		SMOKE_EXT[i].set((float) seed, (float) age, (float) driftAngle, (float) stretch);
	}

	static void set(int i, double x, double y, double z, double radius, double r, double g, double b) {
		POS[i].set((float) x, (float) y, (float) z, (float) radius);
		COL[i].set((float) r, (float) g, (float) b, 0);
	}
}
