package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import com.fireworkwand.client.BuildSparkParticle;
import net.minecraft.client.particle.SingleQuadParticle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A real firework star is a few centimetres wide but glows to a few pixels on any camera. Build sparks keep their
 * physical size up close and never shrink below a couple of pixels far away.
 */
@Mixin(SingleQuadParticle.class)
public abstract class SingleQuadParticleMixin {
	@Inject(method = "getQuadSize", at = @At("RETURN"), cancellable = true)
	private void fwcine$minPixels(float partialTicks, CallbackInfoReturnable<Float> cir) {
		if (!((Object) this instanceof BuildSparkParticle)) return;
		ParticleAccessor p = (ParticleAccessor) this;
		float size = Cine.screenSize(p.fwcine$x(), p.fwcine$y(), p.fwcine$z(), cir.getReturnValue());
		cir.setReturnValue(size);
	}
}
