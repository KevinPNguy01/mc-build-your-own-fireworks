package com.fireworkwand;

import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.arguments.FloatArgument;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import it.unimi.dsi.fastutil.ints.IntList;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.FireworkExplosion;

/**
 * {@code /fireworkstar [scale] [surface|all]}: turns the selection on the wand you hold into a firework star.
 * Without a scale the build is fitted to roughly the size of a vanilla large-ball burst.
 */
public final class FireworkStarCommand {
	private FireworkStarCommand() {
	}

	public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
		dispatcher.register(Commands.literal("fireworkstar")
				.executes(ctx -> run(ctx, Float.NaN, true))
				.then(Commands.literal("surface").executes(ctx -> run(ctx, Float.NaN, true)))
				.then(Commands.literal("all").executes(ctx -> run(ctx, Float.NaN, false)))
				.then(Commands.argument("scale", FloatArgument.floatArg(0.01F, 8.0F))
						.executes(ctx -> run(ctx, FloatArgument.getFloat(ctx, "scale"), true))
						.then(Commands.literal("surface").executes(ctx -> run(ctx, FloatArgument.getFloat(ctx, "scale"), true)))
						.then(Commands.literal("all").executes(ctx -> run(ctx, FloatArgument.getFloat(ctx, "scale"), false)))));
	}

	private static int run(CommandContext<CommandSourceStack> ctx, float scale, boolean surfaceOnly) throws CommandSyntaxException {
		CommandSourceStack source = ctx.getSource();
		ServerPlayer player = source.getPlayerOrException();
		ItemStack wand = findWand(player);
		if (wand == null) {
			source.sendFailure(Component.translatable("fireworkwand.command.no_wand"));
			return 0;
		}
		WandSelection sel = wand.getOrDefault(FireworkWand.WAND_SELECTION, WandSelection.EMPTY);
		if (!sel.isComplete()) {
			source.sendFailure(Component.translatable("fireworkwand.command.no_selection"));
			return 0;
		}
		ServerLevel level = player.level();
		if (!sel.first().orElseThrow().dimension().equals(level.dimension())) {
			source.sendFailure(Component.translatable("fireworkwand.command.wrong_dimension"));
			return 0;
		}
		int max = BuildShape.MAX_AXIS;
		if (sel.sizeX() > max || sel.sizeY() > max || sel.sizeZ() > max) {
			source.sendFailure(Component.translatable("fireworkwand.command.too_big", sel.sizeX(), sel.sizeY(), sel.sizeZ(), max));
			return 0;
		}
		BlockPos min = sel.min(), maxPos = sel.max();
		if (!level.hasChunksAt(min, maxPos)) {
			source.sendFailure(Component.translatable("fireworkwand.command.unloaded"));
			return 0;
		}

		BuildCapture.Result result = BuildCapture.capture(level, min, maxPos, player.getDirection(), scale, surfaceOnly);
		if (result instanceof BuildCapture.TooMany(int count)) {
			source.sendFailure(Component.translatable(surfaceOnly ? "fireworkwand.command.too_many" : "fireworkwand.command.too_many_all",
					count, BuildShape.MAX_VOXELS));
			return 0;
		}
		BuildCapture.Ok ok = (BuildCapture.Ok) result;
		if (ok.shape().voxelCount() == 0) {
			source.sendFailure(Component.translatable("fireworkwand.command.empty"));
			return 0;
		}

		ItemStack star = createStar(ok.shape(), ok.colors());
		player.getInventory().placeItemBackInInventory(star, net.minecraft.util.Prediction.SERVER_ONLY);
		BuildShape shape = ok.shape();
		source.sendSuccess(() -> Component.translatable("fireworkwand.command.created",
				shape.describe(), String.format("%.2f", shape.scale()),
				Component.translatable(surfaceOnly ? "fireworkwand.mode.surface" : "fireworkwand.mode.all"))
				.withStyle(ChatFormatting.GREEN), false);
		return shape.voxelCount();
	}

	public static ItemStack createStar(BuildShape shape, IntList colors) {
		ItemStack star = new ItemStack(Items.FIREWORK_STAR);
		// LARGE_BALL gives the big blast sound; the shape itself comes from BUILD_SHAPE.
		star.set(DataComponents.FIREWORK_EXPLOSION, new FireworkExplosion(FireworkExplosion.Shape.LARGE_BALL, colors, IntList.of(), false, false));
		star.set(FireworkWand.BUILD_SHAPE, shape);
		star.set(DataComponents.ITEM_NAME, Component.translatable("item.fireworkwand.build_star"));
		return star;
	}

	private static ItemStack findWand(ServerPlayer player) {
		for (InteractionHand hand : InteractionHand.values()) {
			ItemStack stack = player.getItemInHand(hand);
			if (stack.is(FireworkWand.FIREWORK_WAND)) return stack;
		}
		for (ItemStack stack : player.getInventory()) {
			if (stack.is(FireworkWand.FIREWORK_WAND)) return stack;
		}
		return null;
	}
}
