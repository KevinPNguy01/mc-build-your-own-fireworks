package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** A rocket in a demo leaves the film's trail (Cine.demoTrail) instead of the game's white stars. */
@Mixin(FireworkRocketEntity.class)
public abstract class RocketTrailMixin {
	@Redirect(method = "tick", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/Level;addParticle(Lnet/minecraft/core/particles/ParticleOptions;DDDDDD)V"))
	private void fwcine$trail(Level level, ParticleOptions kind, double x, double y, double z, double xd, double yd, double zd) {
		if (Cine.demoSkin() == null) level.addParticle(kind, x, y, z, xd, yd, zd);
	}
}
