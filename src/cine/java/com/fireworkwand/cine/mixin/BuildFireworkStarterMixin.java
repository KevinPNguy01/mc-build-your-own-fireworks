package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import com.fireworkwand.client.BuildFireworkStarter;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.Redirect;
import com.fireworkwand.BuildShape;

/**
 * Each filmed shell sets its own star size (in blocks) and may swap in exact colours (its spark budget is set through
 * ClientConfig.filmOverride); the renderer then keeps far stars a few pixels wide.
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

	@Redirect(method = "explode", at = @At(value = "INVOKE", target = "Lcom/fireworkwand/BuildShape;paletteIndex(I)I"))
	private int fwcine$palette(BuildShape shape, int i) {
		int p = shape.paletteIndex(i);
		Cine.palette(p);
		return p;
	}
}
