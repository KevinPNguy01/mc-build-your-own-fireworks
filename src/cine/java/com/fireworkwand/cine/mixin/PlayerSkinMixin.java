package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.world.entity.player.PlayerSkin;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** In a shot played by a player, that player wears the skin in assets/fireworkwand_cine (a development game has no account to take one from). */
@Mixin(AbstractClientPlayer.class)
public abstract class PlayerSkinMixin {
	@Inject(method = "getSkin", at = @At("HEAD"), cancellable = true)
	private void fwcine$skin(CallbackInfoReturnable<PlayerSkin> cir) {
		PlayerSkin skin = Cine.demoSkin();
		if (skin != null) cir.setReturnValue(skin);
	}
}
