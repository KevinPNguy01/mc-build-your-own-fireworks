package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import net.minecraft.client.Camera;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Puts the camera on the shot's keyframed path every frame. */
@Mixin(Camera.class)
public abstract class CameraMixin {
	@Shadow
	protected abstract void setPosition(double x, double y, double z);

	@Shadow
	protected abstract void setRotation(float yRot, float xRot);

	// Camera.update computes the FOV first, then aligns with the entity: work out this frame's pose here.
	@Inject(method = "calculateFov", at = @At("RETURN"), cancellable = true)
	private void fwcine$fov(float partialTicks, CallbackInfoReturnable<Float> cir) {
		Cine.Pose pose = Cine.framePose(partialTicks);
		if (pose != null) cir.setReturnValue(pose.fov());
	}

	@Inject(method = "alignWithEntity", at = @At("RETURN"))
	private void fwcine$pose(float partialTicks, CallbackInfo ci) {
		Cine.Pose pose = Cine.currentPose();
		if (pose != null) {
			setRotation(pose.yaw(), pose.pitch());
			setPosition(pose.x(), pose.y(), pose.z());
		}
	}
}
