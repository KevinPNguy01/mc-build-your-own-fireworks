package com.fireworkwand.client.mixin;

import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * When a rocket carrying build stars explodes, its vanilla stars explode as usual. Its build stars come separately,
 * in a {@link com.fireworkwand.BuildBurstPayload} the server sends to everyone in sight (see BuildBursts).
 */
@Mixin(FireworkRocketEntity.class)
public abstract class FireworkRocketEntityMixin {
	@Redirect(method = "handleEntityEvent",
			at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/Level;createFireworks(DDDDDDLjava/util/List;Z)V"))
	private void fireworkwand$createFireworks(Level level, double x, double y, double z, double xd, double yd, double zd,
			List<FireworkExplosion> explosions, boolean playSound) {
		FireworkRocketEntity self = (FireworkRocketEntity) (Object) this;
		BuildShapes shapes = self.getItem().get(FireworkWand.BUILD_SHAPES);
		if (shapes == null || shapes.entries().isEmpty()) {
			level.createFireworks(x, y, z, xd, yd, zd, explosions, playSound);
			return;
		}
		List<FireworkExplosion> vanilla = new ArrayList<>();
		for (int i = 0; i < explosions.size(); i++) {
			if (shapes.forExplosion(i).isEmpty()) vanilla.add(explosions.get(i));
		}
		if (!vanilla.isEmpty()) {
			level.createFireworks(x, y, z, xd, yd, zd, vanilla, playSound);
		}
	}
}
