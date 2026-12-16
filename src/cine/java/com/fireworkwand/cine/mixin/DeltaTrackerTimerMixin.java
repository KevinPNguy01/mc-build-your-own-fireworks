package com.fireworkwand.cine.mixin;

import com.fireworkwand.cine.Cine;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * While a shot is filmed, every rendered frame advances the client clock by exactly one film frame instead of by the
 * real time that passed: frames take as long as they need, and none is skipped or repeated.
 */
@Mixin(targets = "net.minecraft.client.DeltaTracker$Timer")
public abstract class DeltaTrackerTimerMixin {
	@Shadow private float deltaTicks;
	@Shadow private float deltaTickResidual;
	@Shadow private long lastMs;

	@Inject(method = "advanceGameTime", at = @At("HEAD"), cancellable = true)
	private void fwcine$lockedStep(long timeMs, CallbackInfoReturnable<Integer> cir) {
		float step = Cine.lockedStepTicks();
		if (step == -1) return;
		lastMs = timeMs;
		if (step == -3) { // holding for the world to load: no ticks, film time stays put
			deltaTicks = 0;
			cir.setReturnValue(0);
			return;
		}
		if (step < 0) { // the first frame of a shot: no ticks, nothing left over
			deltaTicks = 0;
			deltaTickResidual = 0;
			cir.setReturnValue(0);
			return;
		}
		deltaTicks = step;
		deltaTickResidual += step;
		int whole = (int) deltaTickResidual;
		deltaTickResidual -= whole;
		cir.setReturnValue(whole);
	}
}
