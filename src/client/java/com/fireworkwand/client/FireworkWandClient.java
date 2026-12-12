package com.fireworkwand.client;

import com.fireworkwand.FireworkWand;
import com.fireworkwand.WandSelection;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import net.minecraft.network.chat.Component;
import net.fabricmc.fabric.api.client.particle.v1.ParticleProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;

/** Client entry point: settings, the spark particle provider, the wand's selection outline and the client command. */
public class FireworkWandClient implements ClientModInitializer {
	private static final int BOX_COLOR = 0xFFE6E6E6;
	private static final int FIRST_COLOR = 0xFFFFA12B;
	private static final int SECOND_COLOR = 0xFF3FD7FF;

	@Override
	public void onInitializeClient() {
		ClientConfig.load();
		ParticleProviderRegistry.getInstance().register(FireworkWand.BUILD_SPARK,
				sprites -> (options, level, x, y, z, xa, ya, za, random) -> new BuildSparkParticle(level, x, y, z, sprites));

		LevelRenderEvents.BEFORE_GIZMOS.register(context -> drawSelection());
		ClientCommandRegistrationCallback.EVENT.register((dispatcher, buildContext) -> dispatcher.register(sparkSizeCommand()));
	}

	/** {@code /fireworkwand sparksize [vanilla|scaled]}: shows or changes how big build-firework sparks are drawn. */
	private static LiteralArgumentBuilder<FabricClientCommandSource> sparkSizeCommand() {
		LiteralArgumentBuilder<FabricClientCommandSource> sparkSize = ClientCommands.literal("sparksize")
				.executes(ctx -> {
					ctx.getSource().sendFeedback(Component.translatable("fireworkwand.sparksize.current",
							Component.translatable("fireworkwand.sparksize." + ClientConfig.sparkSize().id())));
					return 1;
				});
		for (ClientConfig.SparkSize size : ClientConfig.SparkSize.values()) {
			sparkSize.then(ClientCommands.literal(size.id()).executes(ctx -> {
				ClientConfig.setSparkSize(size);
				ctx.getSource().sendFeedback(Component.translatable("fireworkwand.sparksize.set",
						Component.translatable("fireworkwand.sparksize." + size.id())));
				return 1;
			}));
		}
		return ClientCommands.literal("fireworkwand").then(sparkSize);
	}

	/** Structure-block-style outline of the wand selection, while a wand is in either hand. */
	private static void drawSelection() {
		Minecraft mc = Minecraft.getInstance();
		LocalPlayer player = mc.player;
		if (player == null || mc.level == null) return;
		WandSelection sel = null;
		for (InteractionHand hand : InteractionHand.values()) {
			ItemStack stack = player.getItemInHand(hand);
			if (stack.is(FireworkWand.FIREWORK_WAND)) {
				sel = stack.get(FireworkWand.WAND_SELECTION);
				break;
			}
		}
		if (sel == null) return;
		var dim = mc.level.dimension();

		if (sel.isComplete() && sel.first().get().dimension().equals(dim)) {
			BlockPos min = sel.min(), max = sel.max();
			Gizmos.cuboid(new AABB(min.getX(), min.getY(), min.getZ(), max.getX() + 1, max.getY() + 1, max.getZ() + 1),
					GizmoStyle.stroke(BOX_COLOR), true);
		}
		sel.first().filter(p -> p.dimension().equals(dim)).ifPresent(p ->
				Gizmos.cuboid(p.pos(), 0.02F, GizmoStyle.strokeAndFill(FIRST_COLOR, 2.5F, 0x30FFA12B)));
		sel.second().filter(p -> p.dimension().equals(dim)).ifPresent(p ->
				Gizmos.cuboid(p.pos(), 0.02F, GizmoStyle.strokeAndFill(SECOND_COLOR, 2.5F, 0x303FD7FF)));
	}
}
