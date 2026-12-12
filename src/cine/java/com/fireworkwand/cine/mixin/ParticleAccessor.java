package com.fireworkwand.cine.mixin;

import net.minecraft.client.particle.Particle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(Particle.class)
public interface ParticleAccessor {
	@Accessor("x")
	double fwcine$x();

	@Accessor("y")
	double fwcine$y();

	@Accessor("z")
	double fwcine$z();

	@Accessor("age")
	int fwcine$age();
}
