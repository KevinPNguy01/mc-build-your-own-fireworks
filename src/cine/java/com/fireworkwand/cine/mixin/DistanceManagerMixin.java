package com.fireworkwand.cine.mixin;

import net.minecraft.server.level.DistanceManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/**
 * The server only places player loading tickets out to 32 chunks, whatever the view distance; widen that tracker
 * when filming past 32 (its distances are bytes, so at most 120).
 */
@Mixin(DistanceManager.class)
public abstract class DistanceManagerMixin {
	@ModifyConstant(method = "<init>", constant = @Constant(intValue = 32))
	private int fwcine$playerTicketRange(int range) {
		return Math.min(120, Math.max(range, Integer.getInteger("fwcine.rd", 32)));
	}
}
