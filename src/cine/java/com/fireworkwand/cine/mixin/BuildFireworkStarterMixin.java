package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import com.fireworkwand.client.BuildFireworkStarter;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.Redirect;
import com.fireworkwand.BuildShape;

/**
 * Each filmed shell sets its own star size (in blocks) and may swap in exact colours; the renderer then keeps far
 * stars a few pixels wide.
 */
@Mixin(value = BuildFireworkStarter.class, remap = false)
public abstract class BuildFireworkStarterMixin {
	@ModifyArg(method = "explode", at = @At(value = "INVOKE",
			target = "Lcom/fireworkwand/client/BuildSparkParticle;configure(DDDFILjava/lang/Integer;ZZF)V"), index = 3)
	private float fwcine$size(float size) {
		return Cine.starSize(size);
	}

	@ModifyArg(method = "explode", at = @At(value = "INVOKE",
			target = "Lcom/fireworkwand/client/BuildSparkParticle;configure(DDDFILjava/lang/Integer;ZZF)V"), index = 4)
	private int fwcine$color(int rgb) {
		return Cine.starColor(rgb);
	}

	/**
	 * The mod samples big builds down to 9000 sparks. Filmed shapes are already sized to the screen (their "cells"),
	 * so they keep every star.
	 */
	@ModifyConstant(method = "explode", constant = @Constant(floatValue = 9000.0F))
	private float fwcine$budget(float budget) {
		return Cine.active() ? 60000.0F : budget;
	}

	@Redirect(method = "explode", at = @At(value = "INVOKE", target = "Lcom/fireworkwand/BuildShape;paletteIndex(I)I"))
	private int fwcine$palette(BuildShape shape, int i) {
		int p = shape.paletteIndex(i);
		Cine.palette(p);
		return p;
	}
}
