package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.FireworkLights;
import net.irisshaders.iris.gl.uniform.UniformHolder;
import net.irisshaders.iris.gl.uniform.UniformUpdateFrequency;
import net.irisshaders.iris.uniforms.FrameUpdateNotifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Hands the shader the bursts lighting the scene and their smoke (FireworkLights), as uniforms every program can declare. */
@Pseudo
@Mixin(targets = "net.irisshaders.iris.uniforms.IrisExclusiveUniforms", remap = false)
public abstract class IrisUniformsMixin {
	@Inject(method = "addIrisExclusiveUniforms", at = @At("TAIL"), require = 0)
	private static void fwcine$fireworkLights(UniformHolder uniforms, FrameUpdateNotifier notifier, CallbackInfo ci) {
		for (int i = 0; i < FireworkLights.MAX; i++) {
			int k = i;
			uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME, "fw_light_pos" + k, () -> FireworkLights.pos(k));
			uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME, "fw_light_col" + k, () -> FireworkLights.col(k));
		}
		for (int i = 0; i < FireworkLights.SMOKE_MAX; i++) {
			int k = i;
			uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME, "fw_smoke_pos" + k, () -> FireworkLights.smokePos(k));
			uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME, "fw_smoke_col" + k, () -> FireworkLights.smokeCol(k));
			uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME, "fw_smoke_ext" + k, () -> FireworkLights.smokeExt(k));
		}
	}
}
