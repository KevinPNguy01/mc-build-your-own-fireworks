package com.fireworkwand.cine.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Past 32 chunks, stops Sodium shuffling built terrain between its GPU buffers every frame to save memory. Whole regions
 * (128x64x128 blocks), always the most detailed ones, went missing from some runs and not others: most of the Skytree,
 * half of Rainbow Bridge. Their chunks were loaded and built. Filming has the memory to spare.
 */
@Pseudo
@Mixin(targets = "net.caffeinemc.mods.sodium.client.gpu.arena.ArenaAggregator", remap = false)
public abstract class SodiumArenaMixin {
	@Inject(method = "update", at = @At("HEAD"), cancellable = true)
	private void fwcine$keepTerrainInPlace(CallbackInfo ci) {
		if (Integer.getInteger("fwcine.rd", 32) > 32) ci.cancel();
	}
}
