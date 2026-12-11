package com.fireworkwand;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The Firework Wand. Right click sets corner 2 here; left click (corner 1) is handled by the
 * {@code AttackBlockCallback} in {@link FireworkWand}. Corners are stored on the item in
 * {@link FireworkWand#WAND_SELECTION}, which also lets the client draw the outline.
 */
public class FireworkWandItem extends Item {
	public FireworkWandItem(Properties properties) {
		super(properties);
	}

	/** Right click a block: second corner. */
	@Override
	public InteractionResult useOn(UseOnContext context) {
		Player player = context.getPlayer();
		if (player == null) return InteractionResult.PASS;
		Level level = context.getLevel();
		if (!level.isClientSide()) {
			setCorner(player, context.getItemInHand(), GlobalPos.of(level.dimension(), context.getClickedPos().immutable()), false);
		}
		return InteractionResult.SUCCESS;
	}

	/** Never breaks blocks, even in creative. */
	@Override
	public boolean canDestroyBlock(ItemStack stack, BlockState state, Level level, BlockPos pos, LivingEntity user) {
		return false;
	}

	static void setCorner(Player player, ItemStack wand, GlobalPos pos, boolean first) {
		WandSelection old = wand.getOrDefault(FireworkWand.WAND_SELECTION, WandSelection.EMPTY);
		if (first && old.first().filter(pos::equals).isPresent()) {
			return; // holding left click keeps re-firing on the same block
		}
		WandSelection sel = first ? old.withFirst(pos) : old.withSecond(pos);
		wand.set(FireworkWand.WAND_SELECTION, sel);

		BlockPos p = pos.pos();
		Component msg = Component.translatable(first ? "fireworkwand.corner.first" : "fireworkwand.corner.second", p.getX(), p.getY(), p.getZ())
				.withStyle(first ? ChatFormatting.GOLD : ChatFormatting.AQUA);
		if (sel.isComplete()) {
			msg = Component.empty().append(msg).append(Component.translatable("fireworkwand.corner.size",
					sel.sizeX(), sel.sizeY(), sel.sizeZ()).withStyle(ChatFormatting.GRAY));
		}
		player.sendOverlayMessage(msg);
	}
}
