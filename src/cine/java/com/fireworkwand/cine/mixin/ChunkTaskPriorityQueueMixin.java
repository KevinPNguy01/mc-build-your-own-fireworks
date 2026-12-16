package com.fireworkwand.cine.mixin;

import net.minecraft.server.level.ChunkTaskPriorityQueue;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * Chunk task priorities come from the player distance, and past 32 chunks they run off the end of the queue's
 * priority list; far chunks all share the lowest priority instead.
 */
@Mixin(ChunkTaskPriorityQueue.class)
public abstract class ChunkTaskPriorityQueueMixin {
	private static int fwcine$clamp(int p) {
		return Math.max(0, Math.min(p, ChunkTaskPriorityQueue.PRIORITY_LEVEL_COUNT - 1));
	}

	@ModifyVariable(method = "submit", at = @At("HEAD"), argsOnly = true, ordinal = 0)
	private int fwcine$submitPriority(int p) {
		return fwcine$clamp(p);
	}

	@ModifyVariable(method = "resortChunkTasks", at = @At("HEAD"), argsOnly = true, ordinal = 0)
	private int fwcine$oldPriority(int p) {
		return fwcine$clamp(p);
	}

	@ModifyVariable(method = "resortChunkTasks", at = @At("HEAD"), argsOnly = true, ordinal = 1)
	private int fwcine$newPriority(int p) {
		return fwcine$clamp(p);
	}
}
