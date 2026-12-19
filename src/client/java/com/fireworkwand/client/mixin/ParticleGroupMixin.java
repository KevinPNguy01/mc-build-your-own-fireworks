package com.fireworkwand.client.mixin;

import com.fireworkwand.client.BuildSparkParticle;
import com.fireworkwand.client.ClientConfig;
import java.util.Queue;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleGroup;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Festival sparks: build sparks may fill their group past vanilla's 16,384 particles, up to
 * {@link ClientConfig.Sparks#total}. Other particles keep vanilla's limit.
 */
@Mixin(ParticleGroup.class)
public abstract class ParticleGroupMixin {
	@Shadow
	@Final
	protected Queue<Particle> particles;

	@Inject(method = "add", at = @At("HEAD"), cancellable = true)
	private void fireworkwand$festival(Particle particle, CallbackInfoReturnable<Boolean> cir) {
		int total = ClientConfig.sparks().total;
		if (total <= 0 || !(particle instanceof BuildSparkParticle)) return;
		if (particles.size() >= total) {
			cir.setReturnValue(false);
		} else {
			particles.add(particle);
			cir.setReturnValue(true);
		}
	}
}
