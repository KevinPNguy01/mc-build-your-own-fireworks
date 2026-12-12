package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** After each rendered frame, lets the recorder save it. */
@Mixin(GameRenderer.class)
public abstract class GameRendererMixin {
	@Inject(method = "render", at = @At("RETURN"))
	private void fwcine$afterFrame(CallbackInfo ci) {
		Cine.afterFrame();
	}
}
