package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Draws the mouse pointer on inventory screens while a demo is filmed, over the item it carries (every such screen draws that last). */
@Mixin(AbstractContainerScreen.class)
public abstract class ContainerScreenMixin {
	@Inject(method = "extractCarriedItem", at = @At("TAIL"))
	private void fwcine$pointer(GuiGraphicsExtractor graphics, CallbackInfo ci) {
		Cine.demoPointer(graphics);
	}
}
