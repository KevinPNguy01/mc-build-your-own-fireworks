package com.fireworkwand.mixin;

import com.fireworkwand.BuildShape;
import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import it.unimi.dsi.fastutil.ints.IntList;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentGetter;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.item.component.Fireworks;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Rocket tooltip: name build stars by their build instead of "Large Ball". */
@Mixin(Fireworks.class)
public class FireworksMixin {
	@Shadow @Final private int flightDuration;
	@Shadow @Final private List<FireworkExplosion> explosions;

	@Inject(method = "addToTooltip", at = @At("HEAD"), cancellable = true)
	private void fireworkwand$buildTooltip(Item.TooltipContext context, Consumer<Component> consumer, TooltipFlag flag,
			DataComponentGetter components, CallbackInfo ci) {
		BuildShapes shapes = components.get(FireworkWand.BUILD_SHAPES);
		if (shapes == null) return;
		if (flightDuration > 0) {
			consumer.accept(Component.translatable("item.minecraft.firework_rocket.flight_duration", flightDuration).withStyle(ChatFormatting.GRAY));
		}
		Consumer<Component> indented = c -> consumer.accept(Component.literal("  ").append(c));
		for (int i = 0; i < explosions.size(); i++) {
			FireworkExplosion e = explosions.get(i);
			Optional<BuildShape> shape = shapes.forExplosion(i);
			if (shape.isPresent()) {
				consumer.accept(Component.translatable("item.minecraft.firework_rocket.single_star", shape.get().describe()).withStyle(ChatFormatting.GRAY));
				new FireworkExplosion(e.shape(), IntList.of(), e.fadeColors(), e.hasTrail(), e.hasTwinkle()).addAdditionalTooltip(indented);
			} else {
				consumer.accept(Component.translatable("item.minecraft.firework_rocket.single_star", e.shape().getName()).withStyle(ChatFormatting.GRAY));
				e.addAdditionalTooltip(indented);
			}
		}
		ci.cancel();
	}
}
