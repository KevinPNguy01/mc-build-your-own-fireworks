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

	@Accessor("age")
	void fwcine$setAge(int age);

	@Accessor("xd")
	double fwcine$xd();

	@Accessor("yd")
	double fwcine$yd();

	@Accessor("zd")
	double fwcine$zd();

	@Accessor("xd")
	void fwcine$setXd(double v);

	@Accessor("yd")
	void fwcine$setYd(double v);

	@Accessor("zd")
	void fwcine$setZd(double v);

	@Accessor("friction")
	void fwcine$setFriction(float v);

	@Accessor("gravity")
	float fwcine$gravity();

	@Accessor("gravity")
	void fwcine$setGravity(float v);
}
