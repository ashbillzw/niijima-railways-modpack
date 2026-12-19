package com.ashbill.niijima.clienttest.mixin;

import com.ashbill.niijima.clienttest.ClientTest;
import com.mojang.logging.LogUtils;
import java.util.Arrays;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Pseudo
@Mixin(targets = "com.cinemamod.mcef.CefUtil", remap = false)
abstract class TestBrowserAudioMixin {
    @ModifyArg(method = "init", index = 0, at = @At(value = "INVOKE",
            target = "Lorg/cef/CefApp;getInstance([Ljava/lang/String;Lorg/cef/CefSettings;)Lorg/cef/CefApp;"))
    private static String[] niijimaTest$browserArgs(String[] args) {
        if (!ClientTest.muteBrowser) return args;
        String[] muted = Arrays.copyOf(args, args.length + 1);
        muted[args.length] = "--mute-audio";
        LogUtils.getLogger().info("Client test: requesting Chromium --mute-audio");
        return muted;
    }
}
