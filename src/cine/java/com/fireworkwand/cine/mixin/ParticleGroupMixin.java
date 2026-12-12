package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import java.util.Queue;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleGroup;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** A festival finale needs more than vanilla's 16,384 particles per group. */
@Mixin(ParticleGroup.class)
public abstract class ParticleGroupMixin {
	@Shadow
	@Final
	protected Queue<Particle> particles;

	@Inject(method = "add", at = @At("HEAD"), cancellable = true)
	private void fwcine$raiseCap(Particle particle, CallbackInfoReturnable<Boolean> cir) {
		int cap = Cine.particleCap();
		if (cap > 0) {
			if (particles.size() >= cap) {
				cir.setReturnValue(false);
			} else {
				particles.add(particle);
				cir.setReturnValue(true);
			}
		}
	}
}
