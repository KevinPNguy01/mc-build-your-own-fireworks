package com.fireworkwand;

import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.world.item.component.FireworkExplosion;

/**
 * Server to client: a rocket's build stars went off at (x, y, z). Vanilla only tells players that track the rocket
 * (within 64 blocks, 160 for build rockets, and never past the server's view distance); a shape in the sky can be seen
 * from much further, so the server sends this to every player within {@link #RANGE} blocks. Vanilla stars of the same
 * rocket still go off through vanilla's entity event.
 *
 * @param rocket the rocket's entity id: a client that tracks it has its vanilla stars (and their sound) already
 * @param vanillaStars whether the rocket also carries vanilla stars
 */
public record BuildBurstPayload(double x, double y, double z, int rocket, boolean vanillaStars, List<Burst> bursts)
		implements CustomPacketPayload {
	/** Players this far from a build burst (in blocks) see it. */
	public static final double RANGE = 512;
	/** A rocket can carry several stars of up to about 160 KB each. */
	public static final int MAX_BYTES = 8 * 1024 * 1024;

	public static final Type<BuildBurstPayload> TYPE = new Type<>(FireworkWand.id("build_burst"));

	/** One build star of the rocket, by its index in the rocket's explosions. */
	public record Burst(int explosionIndex, FireworkExplosion explosion, BuildShape shape) {
		public static final StreamCodec<RegistryFriendlyByteBuf, Burst> STREAM_CODEC = StreamCodec.composite(
				ByteBufCodecs.VAR_INT, Burst::explosionIndex,
				FireworkExplosion.STREAM_CODEC, Burst::explosion,
				BuildShape.STREAM_CODEC, Burst::shape,
				Burst::new);
	}

	public static final StreamCodec<RegistryFriendlyByteBuf, BuildBurstPayload> STREAM_CODEC = StreamCodec.composite(
			ByteBufCodecs.DOUBLE, BuildBurstPayload::x,
			ByteBufCodecs.DOUBLE, BuildBurstPayload::y,
			ByteBufCodecs.DOUBLE, BuildBurstPayload::z,
			ByteBufCodecs.VAR_INT, BuildBurstPayload::rocket,
			ByteBufCodecs.BOOL, BuildBurstPayload::vanillaStars,
			Burst.STREAM_CODEC.apply(ByteBufCodecs.list()), BuildBurstPayload::bursts,
			BuildBurstPayload::new);

	@Override
	public Type<? extends CustomPacketPayload> type() {
		return TYPE;
	}
}
