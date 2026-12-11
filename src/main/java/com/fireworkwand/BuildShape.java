package com.fireworkwand;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A captured build, in viewer-local coordinates: x to the viewer's right, y up, z away from the viewer.
 * The block at local z = 0 is the face the player was looking at when the star was made.
 *
 * <p>{@code voxels} packs 5 bytes per block: x, y, z (unsigned, 0..255) and a big-endian 16-bit palette index.
 * Colours are not stored: each client averages the block textures, so resource packs apply.
 *
 * @param scale sky blocks per build block
 * @param surfaceOnly true if hidden interior blocks were left out when captured
 */
public record BuildShape(int sizeX, int sizeY, int sizeZ, List<BlockState> palette, byte[] voxels, float scale, boolean surfaceOnly) {
	public static final int BYTES_PER_VOXEL = 5;
	/** Largest selection along any axis (coordinates are stored in one byte). */
	public static final int MAX_AXIS = 256;
	/** Most blocks a star can hold. About 160 KB of item data. */
	public static final int MAX_VOXELS = 32768;

	public static final Codec<BuildShape> CODEC = RecordCodecBuilder.create(i -> i.group(
			Codec.INT.fieldOf("size_x").forGetter(BuildShape::sizeX),
			Codec.INT.fieldOf("size_y").forGetter(BuildShape::sizeY),
			Codec.INT.fieldOf("size_z").forGetter(BuildShape::sizeZ),
			BlockState.CODEC.listOf().fieldOf("palette").forGetter(BuildShape::palette),
			Codec.BYTE_BUFFER.xmap(BuildShape::toArray, ByteBuffer::wrap).fieldOf("voxels").forGetter(BuildShape::voxels),
			Codec.FLOAT.optionalFieldOf("scale", 1.0F).forGetter(BuildShape::scale),
			Codec.BOOL.optionalFieldOf("surface_only", true).forGetter(BuildShape::surfaceOnly)
	).apply(i, BuildShape::new));

	private static final StreamCodec<RegistryFriendlyByteBuf, BlockState> STATE_STREAM_CODEC =
			ByteBufCodecs.idMapper(Block::stateById, Block::getId).cast();

	public static final StreamCodec<RegistryFriendlyByteBuf, BuildShape> STREAM_CODEC = StreamCodec.of(
			(buf, s) -> {
				buf.writeVarInt(s.sizeX);
				buf.writeVarInt(s.sizeY);
				buf.writeVarInt(s.sizeZ);
				buf.writeVarInt(s.palette.size());
				for (BlockState state : s.palette) STATE_STREAM_CODEC.encode(buf, state);
				buf.writeByteArray(s.voxels);
				buf.writeFloat(s.scale);
				buf.writeBoolean(s.surfaceOnly);
			},
			buf -> {
				int sx = buf.readVarInt(), sy = buf.readVarInt(), sz = buf.readVarInt();
				int n = buf.readVarInt();
				BlockState[] palette = new BlockState[n];
				for (int j = 0; j < n; j++) palette[j] = STATE_STREAM_CODEC.decode(buf);
				byte[] voxels = buf.readByteArray(MAX_VOXELS * BYTES_PER_VOXEL);
				return new BuildShape(sx, sy, sz, List.of(palette), voxels, buf.readFloat(), buf.readBoolean());
			});

	private static byte[] toArray(ByteBuffer buffer) {
		byte[] out = new byte[buffer.remaining()];
		buffer.duplicate().get(out);
		return out;
	}

	public int voxelCount() {
		return voxels.length / BYTES_PER_VOXEL;
	}

	public int x(int i) { return voxels[i * BYTES_PER_VOXEL] & 0xFF; }
	public int y(int i) { return voxels[i * BYTES_PER_VOXEL + 1] & 0xFF; }
	public int z(int i) { return voxels[i * BYTES_PER_VOXEL + 2] & 0xFF; }
	public int paletteIndex(int i) {
		return ((voxels[i * BYTES_PER_VOXEL + 3] & 0xFF) << 8) | (voxels[i * BYTES_PER_VOXEL + 4] & 0xFF);
	}

	/** "Build Shape (12×8×3, 523 blocks)" */
	public net.minecraft.network.chat.MutableComponent describe() {
		return Component.translatable("fireworkwand.shape.name", sizeX, sizeY, sizeZ, voxelCount());
	}

	// byte[] needs value equality, or stars with the same build would never stack or compare equal.
	@Override
	public boolean equals(Object o) {
		return o instanceof BuildShape s && sizeX == s.sizeX && sizeY == s.sizeY && sizeZ == s.sizeZ
				&& Float.compare(scale, s.scale) == 0 && surfaceOnly == s.surfaceOnly
				&& palette.equals(s.palette) && Arrays.equals(voxels, s.voxels);
	}

	@Override
	public int hashCode() {
		return 31 * (31 * (31 * sizeX + sizeY) + sizeZ) + palette.hashCode() * 17 + Arrays.hashCode(voxels);
	}

	@Override
	public String toString() {
		return "BuildShape[" + sizeX + "x" + sizeY + "x" + sizeZ + ", " + voxelCount() + " voxels, scale " + scale + "]";
	}
}
