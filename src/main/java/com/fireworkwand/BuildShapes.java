package com.fireworkwand;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** On a firework rocket: which of its explosions (by index into {@code Fireworks.explosions}) are build shapes. */
public record BuildShapes(List<Entry> entries) {
	public record Entry(int explosionIndex, BuildShape shape) {
		public static final Codec<Entry> CODEC = RecordCodecBuilder.create(i -> i.group(
				Codec.INT.fieldOf("explosion").forGetter(Entry::explosionIndex),
				BuildShape.CODEC.fieldOf("shape").forGetter(Entry::shape)
		).apply(i, Entry::new));
		public static final StreamCodec<RegistryFriendlyByteBuf, Entry> STREAM_CODEC = StreamCodec.composite(
				ByteBufCodecs.VAR_INT, Entry::explosionIndex,
				BuildShape.STREAM_CODEC, Entry::shape,
				Entry::new);
	}

	public static final Codec<BuildShapes> CODEC = Entry.CODEC.listOf().xmap(BuildShapes::new, BuildShapes::entries);
	public static final StreamCodec<RegistryFriendlyByteBuf, BuildShapes> STREAM_CODEC =
			Entry.STREAM_CODEC.apply(ByteBufCodecs.list()).map(BuildShapes::new, BuildShapes::entries);

	public Optional<BuildShape> forExplosion(int index) {
		for (Entry e : entries) {
			if (e.explosionIndex() == index) return Optional.of(e.shape());
		}
		return Optional.empty();
	}
}
