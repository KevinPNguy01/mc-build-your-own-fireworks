package com.fireworkwand.cine.mixin;

import net.minecraft.server.level.ChunkMap;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/** Lets the integrated server load chunks past the usual 32-chunk view distance while filming. */
@Mixin(ChunkMap.class)
public abstract class ChunkMapMixin {
	@ModifyConstant(method = "setServerViewDistance", constant = @Constant(intValue = 32))
	private int fwcine$viewDistanceCap(int cap) {
		return Math.max(cap, Integer.getInteger("fwcine.rd", 32));
	}
}
