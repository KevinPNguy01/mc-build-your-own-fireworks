package com.fireworkwand.mixin;

import com.fireworkwand.BuildBurstPayload;
import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.item.component.Fireworks;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** As a rocket carrying build stars explodes, the server sends its build stars to every player in sight of them. */
@Mixin(FireworkRocketEntity.class)
public abstract class FireworkRocketEntityMixin {
	@Inject(method = "explode", at = @At("HEAD"))
	private void fireworkwand$sendBuildBurst(ServerLevel level, CallbackInfo ci) {
		FireworkRocketEntity self = (FireworkRocketEntity) (Object) this;
		BuildShapes shapes = self.getItem().get(FireworkWand.BUILD_SHAPES);
		Fireworks fireworks = self.getItem().get(DataComponents.FIREWORKS);
		if (shapes == null || shapes.entries().isEmpty() || fireworks == null) return;
		List<FireworkExplosion> explosions = fireworks.explosions();
		List<BuildBurstPayload.Burst> bursts = new ArrayList<>();
		for (int i = 0; i < explosions.size(); i++) {
			int index = i;
			shapes.forExplosion(i).ifPresent(shape -> bursts.add(new BuildBurstPayload.Burst(index, explosions.get(index), shape)));
		}
		if (bursts.isEmpty()) return;
		BuildBurstPayload payload = new BuildBurstPayload(self.getX(), self.getY(), self.getZ(), self.getId(),
				bursts.size() < explosions.size(), bursts);
		for (ServerPlayer player : PlayerLookup.around(level, self.position(), BuildBurstPayload.RANGE)) {
			if (ServerPlayNetworking.canSend(player, BuildBurstPayload.TYPE)) {
				ServerPlayNetworking.send(player, payload);
			}
		}
	}
}
