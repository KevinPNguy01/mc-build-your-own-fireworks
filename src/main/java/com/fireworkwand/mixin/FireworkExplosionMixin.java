package com.fireworkwand.mixin;

import com.fireworkwand.BuildShape;
import com.fireworkwand.FireworkWand;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentGetter;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.FireworkExplosion;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Star tooltip: show the build instead of "Large Ball" and a list of "Custom" colours. */
@Mixin(FireworkExplosion.class)
public class FireworkExplosionMixin {
	@Inject(method = "addToTooltip", at = @At("HEAD"), cancellable = true)
	private void fireworkwand$buildTooltip(Item.TooltipContext context, Consumer<Component> consumer, TooltipFlag flag,
			DataComponentGetter components, CallbackInfo ci) {
		BuildShape shape = components.get(FireworkWand.BUILD_SHAPE);
		if (shape == null) return;
		consumer.accept(shape.describe().withStyle(ChatFormatting.GRAY));
		fireworkwand$effects((FireworkExplosion) (Object) this, consumer);
		ci.cancel();
	}

	/** Vanilla's extra lines minus the colour list (the build has its own colours). */
	private static void fireworkwand$effects(FireworkExplosion e, Consumer<Component> consumer) {
		consumer.accept(Component.translatable("fireworkwand.shape.colors").withStyle(ChatFormatting.GRAY));
		new FireworkExplosion(e.shape(), it.unimi.dsi.fastutil.ints.IntList.of(), e.fadeColors(), e.hasTrail(), e.hasTwinkle())
				.addAdditionalTooltip(consumer);
	}
}
