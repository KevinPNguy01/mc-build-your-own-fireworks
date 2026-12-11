package com.fireworkwand.client;

import com.fireworkwand.FireworkWand;
import com.fireworkwand.WandSelection;
import net.fabricmc.api.ClientModInitializer;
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

/** Client entry point: the spark particle provider and the wand's selection outline. */
public class FireworkWandClient implements ClientModInitializer {
	private static final int BOX_COLOR = 0xFFE6E6E6;
	private static final int FIRST_COLOR = 0xFFFFA12B;
	private static final int SECOND_COLOR = 0xFF3FD7FF;

	@Override
	public void onInitializeClient() {
		ParticleProviderRegistry.getInstance().register(FireworkWand.BUILD_SPARK,
				sprites -> (options, level, x, y, z, xa, ya, za, random) -> new BuildSparkParticle(level, x, y, z, sprites));

		LevelRenderEvents.BEFORE_GIZMOS.register(context -> drawSelection());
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
