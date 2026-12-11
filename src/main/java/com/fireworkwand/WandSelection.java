package com.fireworkwand;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** The two corners picked with a Firework Wand. Stored on the wand item so the client can draw the box. */
public record WandSelection(Optional<GlobalPos> first, Optional<GlobalPos> second) {
	public static final WandSelection EMPTY = new WandSelection(Optional.empty(), Optional.empty());

	public static final Codec<WandSelection> CODEC = RecordCodecBuilder.create(i -> i.group(
			GlobalPos.CODEC.optionalFieldOf("first").forGetter(WandSelection::first),
			GlobalPos.CODEC.optionalFieldOf("second").forGetter(WandSelection::second)
	).apply(i, WandSelection::new));

	public static final StreamCodec<ByteBuf, WandSelection> STREAM_CODEC = StreamCodec.composite(
			ByteBufCodecs.optional(GlobalPos.STREAM_CODEC), WandSelection::first,
			ByteBufCodecs.optional(GlobalPos.STREAM_CODEC), WandSelection::second,
			WandSelection::new);

	public WandSelection withFirst(GlobalPos pos) {
		return new WandSelection(Optional.of(pos), second);
	}

	public WandSelection withSecond(GlobalPos pos) {
		return new WandSelection(first, Optional.of(pos));
	}

	/** Both corners set and in the same dimension. */
	public boolean isComplete() {
		return first.isPresent() && second.isPresent() && first.get().dimension().equals(second.get().dimension());
	}

	public BlockPos min() {
		BlockPos a = first.orElseThrow().pos(), b = second.orElseThrow().pos();
		return new BlockPos(Math.min(a.getX(), b.getX()), Math.min(a.getY(), b.getY()), Math.min(a.getZ(), b.getZ()));
	}

	public BlockPos max() {
		BlockPos a = first.orElseThrow().pos(), b = second.orElseThrow().pos();
		return new BlockPos(Math.max(a.getX(), b.getX()), Math.max(a.getY(), b.getY()), Math.max(a.getZ(), b.getZ()));
	}

	public int sizeX() { return max().getX() - min().getX() + 1; }
	public int sizeY() { return max().getY() - min().getY() + 1; }
	public int sizeZ() { return max().getZ() - min().getZ() + 1; }
}
