package com.ashbill.niijima.clienttest.mixin;

import com.ashbill.niijima.clienttest.TestKeys;
import com.mojang.blaze3d.platform.InputConstants;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(InputConstants.class)
abstract class InputConstantsMixin {
    // Forge checks modifiers by polling isKeyDown, independently of the keyboard callback.
    @Inject(method = {"isKeyDown(JI)Z", "m_84830_(JI)Z"}, at = @At("HEAD"), cancellable = true, remap = false)
    private static void niijimaTest$held(long window, int key, CallbackInfoReturnable<Boolean> result) {
        if (TestKeys.isHeld(window, key)) result.setReturnValue(true);
    }
}
