package com.fireworkwand.mixin;

import com.fireworkwand.BuildShape;
import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.FireworkRocketRecipe;
import net.minecraft.world.item.crafting.Ingredient;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Carries each build star's shape onto the rocket, keyed by the index vanilla gives its explosion. */
@Mixin(FireworkRocketRecipe.class)
public class FireworkRocketRecipeMixin {
	@Shadow @Final private Ingredient fuel;
	@Shadow @Final private Ingredient star;

	@Inject(method = "assemble(Lnet/minecraft/world/item/crafting/CraftingInput;)Lnet/minecraft/world/item/ItemStack;", at = @At("RETURN"))
	private void fireworkwand$addBuildShapes(CraftingInput input, CallbackInfoReturnable<ItemStack> cir) {
		List<BuildShapes.Entry> entries = new ArrayList<>();
		int explosionIndex = 0;
		// Same walk as vanilla's assemble, so indices line up with Fireworks.explosions().
		for (int slot = 0; slot < input.size(); slot++) {
			ItemStack stack = input.getItem(slot);
			if (stack.isEmpty() || this.fuel.test(stack) || !this.star.test(stack)) continue;
			if (!stack.has(DataComponents.FIREWORK_EXPLOSION)) continue;
			BuildShape shape = stack.get(FireworkWand.BUILD_SHAPE);
			if (shape != null) entries.add(new BuildShapes.Entry(explosionIndex, shape));
			explosionIndex++;
		}
		if (!entries.isEmpty() && !cir.getReturnValue().isEmpty()) {
			cir.getReturnValue().set(FireworkWand.BUILD_SHAPES, new BuildShapes(List.copyOf(entries)));
		}
	}
}
