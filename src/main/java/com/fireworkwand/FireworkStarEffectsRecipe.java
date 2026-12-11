package com.fireworkwand;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CustomRecipe;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.TransmuteRecipe;
import net.minecraft.world.level.Level;

/**
 * Firework star + diamond (trail) and/or glowstone dust (twinkle) = the same star with those effects.
 * Vanilla only adds effects while making a new star, which a build star never goes through.
 * Fade colours already work through vanilla's star + dye recipe.
 */
public class FireworkStarEffectsRecipe extends CustomRecipe {
	public static final MapCodec<FireworkStarEffectsRecipe> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
			Ingredient.CODEC.fieldOf("target").forGetter(o -> o.target),
			Ingredient.CODEC.fieldOf("trail").forGetter(o -> o.trail),
			Ingredient.CODEC.fieldOf("twinkle").forGetter(o -> o.twinkle),
			ItemStackTemplate.CODEC.fieldOf("result").forGetter(o -> o.result)
	).apply(i, FireworkStarEffectsRecipe::new));
	public static final StreamCodec<RegistryFriendlyByteBuf, FireworkStarEffectsRecipe> STREAM_CODEC = StreamCodec.composite(
			Ingredient.CONTENTS_STREAM_CODEC, o -> o.target,
			Ingredient.CONTENTS_STREAM_CODEC, o -> o.trail,
			Ingredient.CONTENTS_STREAM_CODEC, o -> o.twinkle,
			ItemStackTemplate.STREAM_CODEC, o -> o.result,
			FireworkStarEffectsRecipe::new);
	public static final RecipeSerializer<FireworkStarEffectsRecipe> SERIALIZER = new RecipeSerializer<>(MAP_CODEC, STREAM_CODEC);

	private final Ingredient target;
	private final Ingredient trail;
	private final Ingredient twinkle;
	private final ItemStackTemplate result;

	public FireworkStarEffectsRecipe(Ingredient target, Ingredient trail, Ingredient twinkle, ItemStackTemplate result) {
		this.target = target;
		this.trail = trail;
		this.twinkle = twinkle;
		this.result = result;
	}

	@Override
	public boolean matches(CraftingInput input, Level level) {
		ItemStack star = null;
		boolean addTrail = false, addTwinkle = false;
		for (int slot = 0; slot < input.size(); slot++) {
			ItemStack stack = input.getItem(slot);
			if (stack.isEmpty()) continue;
			if (trail.test(stack)) {
				if (addTrail) return false;
				addTrail = true;
			} else if (twinkle.test(stack)) {
				if (addTwinkle) return false;
				addTwinkle = true;
			} else if (target.test(stack) && stack.has(DataComponents.FIREWORK_EXPLOSION)) {
				if (star != null) return false;
				star = stack;
			} else {
				return false;
			}
		}
		if (star == null || !(addTrail || addTwinkle)) return false;
		// Only match when it actually adds something new.
		FireworkExplosion e = star.get(DataComponents.FIREWORK_EXPLOSION);
		return (addTrail && !e.hasTrail()) || (addTwinkle && !e.hasTwinkle());
	}

	@Override
	public ItemStack assemble(CraftingInput input) {
		ItemStack star = null;
		boolean addTrail = false, addTwinkle = false;
		for (int slot = 0; slot < input.size(); slot++) {
			ItemStack stack = input.getItem(slot);
			if (stack.isEmpty()) continue;
			if (trail.test(stack)) addTrail = true;
			else if (twinkle.test(stack)) addTwinkle = true;
			else if (target.test(stack)) star = stack;
		}
		if (star == null) return ItemStack.EMPTY;
		boolean t = addTrail, w = addTwinkle;
		ItemStack out = TransmuteRecipe.createWithOriginalComponents(result, star);
		out.update(DataComponents.FIREWORK_EXPLOSION, FireworkExplosion.DEFAULT, e -> new FireworkExplosion(
				e.shape(), e.colors(), e.fadeColors(), e.hasTrail() || t, e.hasTwinkle() || w));
		return out;
	}

	@Override
	public RecipeSerializer<FireworkStarEffectsRecipe> getSerializer() {
		return SERIALIZER;
	}
}
