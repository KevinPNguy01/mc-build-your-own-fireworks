package com.fireworkwand;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeSerializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Common entry point. Registers the wand, the three item data components, the spark particle type and the
 * trail/twinkle recipe serializer, then hooks up the creative tab, the {@code /fireworkstar} command and the
 * wand's left click. See docs/ARCHITECTURE.md for how the pieces fit together.
 */
public class FireworkWand implements ModInitializer {
	public static final String MOD_ID = "fireworkwand";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	public static final DataComponentType<WandSelection> WAND_SELECTION = Registry.register(
			BuiltInRegistries.DATA_COMPONENT_TYPE, id("wand_selection"),
			DataComponentType.<WandSelection>builder().persistent(WandSelection.CODEC).networkSynchronized(WandSelection.STREAM_CODEC).build());

	public static final DataComponentType<BuildShape> BUILD_SHAPE = Registry.register(
			BuiltInRegistries.DATA_COMPONENT_TYPE, id("build_shape"),
			DataComponentType.<BuildShape>builder().persistent(BuildShape.CODEC).networkSynchronized(BuildShape.STREAM_CODEC).cacheEncoding().build());

	public static final DataComponentType<BuildShapes> BUILD_SHAPES = Registry.register(
			BuiltInRegistries.DATA_COMPONENT_TYPE, id("build_shapes"),
			DataComponentType.<BuildShapes>builder().persistent(BuildShapes.CODEC).networkSynchronized(BuildShapes.STREAM_CODEC).cacheEncoding().build());

	public static final Item FIREWORK_WAND = registerItem("firework_wand", FireworkWandItem::new,
			new Item.Properties().stacksTo(1).component(WAND_SELECTION, WandSelection.EMPTY));

	/** The spark each block of a build turns into. Client only: never sent over the network. */
	public static final SimpleParticleType BUILD_SPARK = Registry.register(
			BuiltInRegistries.PARTICLE_TYPE, id("build_spark"), FabricParticleTypes.simple(true));

	public static final RecipeSerializer<FireworkStarEffectsRecipe> STAR_EFFECTS_SERIALIZER = Registry.register(
			BuiltInRegistries.RECIPE_SERIALIZER, id("crafting_special_firework_star_effects"), FireworkStarEffectsRecipe.SERIALIZER);

	public static Identifier id(String path) {
		return Identifier.fromNamespaceAndPath(MOD_ID, path);
	}

	private static Item registerItem(String name, java.util.function.Function<Item.Properties, Item> factory, Item.Properties properties) {
		ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, id(name));
		return Registry.register(BuiltInRegistries.ITEM, key, factory.apply(properties.setId(key)));
	}

	@Override
	public void onInitialize() {
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.TOOLS_AND_UTILITIES).register(output -> output.accept(FIREWORK_WAND));

		PayloadTypeRegistry.clientboundPlay().registerLarge(BuildBurstPayload.TYPE, BuildBurstPayload.STREAM_CODEC, BuildBurstPayload.MAX_BYTES);

		CommandRegistrationCallback.EVENT.register((dispatcher, context, selection) -> FireworkStarCommand.register(dispatcher));

		// Left click a block with the wand: first corner. Fires on the client (cancels breaking) and then on the server.
		AttackBlockCallback.EVENT.register((player, level, hand, pos, direction) -> {
			ItemStack stack = player.getItemInHand(hand);
			if (hand != InteractionHand.MAIN_HAND || !stack.is(FIREWORK_WAND) || player.isSpectator()) {
				return InteractionResult.PASS;
			}
			if (!level.isClientSide()) {
				FireworkWandItem.setCorner(player, stack, GlobalPos.of(level.dimension(), pos.immutable()), true);
			}
			return InteractionResult.SUCCESS;
		});

		LOGGER.info("Build Your Own Fireworks loaded");
	}
}
