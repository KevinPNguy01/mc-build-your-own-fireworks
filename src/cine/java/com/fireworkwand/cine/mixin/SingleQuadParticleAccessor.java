package com.fireworkwand.cine.mixin;

import net.minecraft.client.particle.SingleQuadParticle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** A star's current colour, so its tail can follow colour changes. */
@Mixin(SingleQuadParticle.class)
public interface SingleQuadParticleAccessor {
	@Accessor("rCol")
	float fwcine$r();

	@Accessor("gCol")
	float fwcine$g();

	@Accessor("bCol")
	float fwcine$b();

	@Accessor("alpha")
	float fwcine$alpha();

	@Accessor("alpha")
	void fwcine$setAlpha(float a);
}
