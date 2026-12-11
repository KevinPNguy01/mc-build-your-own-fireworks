package com.fireworkwand.client.mixin;

import com.fireworkwand.BuildShape;
import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import com.fireworkwand.client.BuildFireworkStarter;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** When a rocket carrying build stars explodes, vanilla stars explode as usual and build stars get our starter. */
@Mixin(FireworkRocketEntity.class)
public abstract class FireworkRocketEntityMixin {
	@Redirect(method = "handleEntityEvent",
			at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/Level;createFireworks(DDDDDDLjava/util/List;Z)V"))
	private void fireworkwand$createFireworks(Level level, double x, double y, double z, double xd, double yd, double zd,
			List<FireworkExplosion> explosions, boolean playSound) {
		FireworkRocketEntity self = (FireworkRocketEntity) (Object) this;
		BuildShapes shapes = self.getItem().get(FireworkWand.BUILD_SHAPES);
		if (shapes == null || shapes.entries().isEmpty() || !(level instanceof ClientLevel clientLevel)) {
			level.createFireworks(x, y, z, xd, yd, zd, explosions, playSound);
			return;
		}

		List<FireworkExplosion> vanilla = new ArrayList<>();
		List<BuildFireworkStarter.Pending> custom = new ArrayList<>();
		for (int i = 0; i < explosions.size(); i++) {
			Optional<BuildShape> shape = shapes.forExplosion(i);
			if (shape.isPresent()) {
				custom.add(new BuildFireworkStarter.Pending(i, explosions.get(i), shape.get()));
			} else {
				vanilla.add(explosions.get(i));
			}
		}
		if (!vanilla.isEmpty()) {
			level.createFireworks(x, y, z, xd, yd, zd, vanilla, playSound);
		}
		if (!custom.isEmpty()) {
			// Vanilla's starter already plays the blast if it ran.
			Minecraft.getInstance().particleEngine.add(new BuildFireworkStarter(clientLevel, x, y, z, custom, playSound && vanilla.isEmpty()));
		}
	}
}
