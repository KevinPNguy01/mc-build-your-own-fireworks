package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import com.fireworkwand.client.BuildSparkParticle;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.SpriteSet;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Tells the renderer about every spark a shell makes (once it is set up), for streaks, colour changes and burn time. */
@Mixin(value = BuildSparkParticle.class, remap = false)
public abstract class BuildSparkParticleMixin {
	@Inject(method = "configure", at = @At("RETURN"))
	private void fwcine$born(double tx, double ty, double tz, float size, int rgb, Integer fadeRgb, boolean trail,
			boolean twinkle, float trailChance, CallbackInfo ci) {
		Cine.onSpark((BuildSparkParticle) (Object) this, rgb, fadeRgb);
	}

	/** While a spark ticks, any spark it makes is its trail (lights with its burst). */
	@Inject(method = "tick", at = @At("HEAD"))
	private void fwcine$tickStart(CallbackInfo ci) {
		Cine.sparkTicking((BuildSparkParticle) (Object) this);
	}

	@Inject(method = "tick", at = @At("RETURN"))
	private void fwcine$tickEnd(CallbackInfo ci) {
		Cine.sparkTicking(null);
	}

	@Inject(method = "<init>", at = @At("RETURN"))
	private void fwcine$made(ClientLevel level, double x, double y, double z, SpriteSet sprites, CallbackInfo ci) {
		Cine.sparkMade((BuildSparkParticle) (Object) this);
	}
}
