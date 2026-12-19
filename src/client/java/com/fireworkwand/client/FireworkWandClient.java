package com.fireworkwand.client;

import com.fireworkwand.BuildBurstPayload;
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
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import java.util.function.Supplier;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;

/**
 * Client entry point: settings, the spark particle provider, the wand's selection outline, the client command and
 * build bursts sent by the server.
 */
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
		ClientCommandRegistrationCallback.EVENT.register((dispatcher, buildContext) -> dispatcher.register(ClientCommands.literal("fireworkwand")
				.then(setting("sparksize", ClientConfig.SparkSize.values(), ClientConfig::sparkSize, ClientConfig::setSparkSize))
				.then(setting("style", ClientConfig.Style.values(), ClientConfig::style, ClientConfig::setStyle))
				.then(setting("colors", ClientConfig.Colors.values(), ClientConfig::colors, ClientConfig::setColors))
				.then(setting("sparks", ClientConfig.Sparks.values(), ClientConfig::sparks, ClientConfig::setSparks))));
		ClientPlayNetworking.registerGlobalReceiver(BuildBurstPayload.TYPE, (payload, context) -> burst(payload));
	}

	/** {@code /fireworkwand <name> [choice]}: shows or changes one client setting. */
	private static <E extends ClientConfig.Choice> LiteralArgumentBuilder<FabricClientCommandSource> setting(String name, E[] choices,
			Supplier<E> get, Consumer<E> set) {
		Component title = Component.translatable("fireworkwand.setting." + name);
		LiteralArgumentBuilder<FabricClientCommandSource> node = ClientCommands.literal(name).executes(ctx -> {
			ctx.getSource().sendFeedback(Component.translatable("fireworkwand.setting.current", title,
					Component.translatable("fireworkwand." + name + "." + get.get().id())));
			return 1;
		});
		for (E choice : choices) {
			node.then(ClientCommands.literal(choice.id()).executes(ctx -> {
				set.accept(choice);
				ctx.getSource().sendFeedback(Component.translatable("fireworkwand.setting.set", title,
						Component.translatable("fireworkwand." + name + "." + choice.id())));
				return 1;
			}));
		}
		return node;
	}

	/**
	 * A rocket's build stars went off. A player who tracks the rocket already heard its vanilla stars go off (if it has
	 * any); anyone else hears the blast from the build stars.
	 */
	private static void burst(BuildBurstPayload payload) {
		ClientLevel level = Minecraft.getInstance().level;
		if (level == null) return;
		List<BuildFireworkStarter.Pending> pending = new ArrayList<>();
		for (BuildBurstPayload.Burst b : payload.bursts()) {
			pending.add(new BuildFireworkStarter.Pending(b.explosionIndex(), b.explosion(), b.shape()));
		}
		boolean vanillaHeard = payload.vanillaStars() && level.getEntity(payload.rocket()) != null;
		Minecraft.getInstance().particleEngine.add(new BuildFireworkStarter(level, payload.x(), payload.y(), payload.z(), pending, !vanillaHeard));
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
