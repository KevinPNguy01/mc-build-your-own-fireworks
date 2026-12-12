package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import com.fireworkwand.client.BuildSparkParticle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Tells the renderer about every spark a shell makes, so it can draw streaks behind them. */
@Mixin(value = BuildSparkParticle.class, remap = false)
public abstract class BuildSparkParticleMixin {
	@Inject(method = "configure", at = @At("HEAD"))
	private void fwcine$born(double tx, double ty, double tz, float size, int rgb, Integer fadeRgb, boolean trail,
			boolean twinkle, float trailChance, CallbackInfo ci) {
		Cine.onSpark((BuildSparkParticle) (Object) this, rgb, fadeRgb);
	}
}
