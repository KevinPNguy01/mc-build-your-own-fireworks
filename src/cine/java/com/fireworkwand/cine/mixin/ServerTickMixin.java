package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import java.util.function.BooleanSupplier;
import net.minecraft.server.MinecraftServer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** While a demo is filmed the server keeps step with the film's clock, however slowly frames are drawn: a rocket flies as long as it should. */
@Mixin(MinecraftServer.class)
public abstract class ServerTickMixin {
	@Inject(method = "tickServer", at = @At("HEAD"))
	private void fwcine$inStep(BooleanSupplier haveTime, CallbackInfo ci) {
		Cine.demoServerWait();
	}
}
