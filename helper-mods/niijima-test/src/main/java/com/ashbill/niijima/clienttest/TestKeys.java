package com.ashbill.niijima.clienttest;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.Minecraft;
import org.lwjgl.glfw.GLFW;

import java.util.Locale;
import java.util.concurrent.TimeUnit;

/** One chord in the local test window. Never sends input to the desktop. */
public final class TestKeys {
    private static final int[] held = new int[5];
    private static int count;
    private static long window;
    private static int modifiers;
    private static long releaseAt;

    private TestKeys() {}

    public static boolean isHeld(long handle, int key) {
        if (handle != window) return false;
        for (int i = 0; i < count; i++) if (held[i] == key) return true;
        return false;
    }

    private static int modifier(int key) {
        return switch (key) {
            case GLFW.GLFW_KEY_LEFT_CONTROL, GLFW.GLFW_KEY_RIGHT_CONTROL -> GLFW.GLFW_MOD_CONTROL;
            case GLFW.GLFW_KEY_LEFT_ALT, GLFW.GLFW_KEY_RIGHT_ALT -> GLFW.GLFW_MOD_ALT;
            case GLFW.GLFW_KEY_LEFT_SHIFT, GLFW.GLFW_KEY_RIGHT_SHIFT -> GLFW.GLFW_MOD_SHIFT;
            case GLFW.GLFW_KEY_LEFT_SUPER, GLFW.GLFW_KEY_RIGHT_SUPER -> GLFW.GLFW_MOD_SUPER;
            default -> 0;
        };
    }

    static boolean step(Minecraft mc, String chord, long holdMs) {
        if (count == 0) {
            if (holdMs < 0) throw new IllegalArgumentException("Negative holdMs");
            String[] parts = chord.toLowerCase(Locale.ROOT).split("\\+", -1);
            if (parts.length > held.length) throw new IllegalArgumentException("Too many keys: " + chord);
            int mask = 0;
            for (int i = 0; i < parts.length; i++) {
                String name = switch (parts[i].trim()) {
                    case "ctrl", "control" -> "left.control";
                    case "alt", "shift", "super" -> "left." + parts[i].trim();
                    default -> parts[i].trim();
                };
                int key = InputConstants.getKey("key.keyboard." + name).getValue();
                int flag = modifier(key);
                if (key == GLFW.GLFW_KEY_UNKNOWN || (flag & mask) != 0 || (flag == 0 && i < parts.length - 1))
                    throw new IllegalArgumentException("Invalid chord: " + chord);
                held[i] = key;
                mask |= flag;
            }
            window = mc.getWindow().getWindow();
            while (count < parts.length) {
                int key = held[count++];
                modifiers |= modifier(key);
                mc.keyboardHandler.keyPress(window, key, GLFW.glfwGetKeyScancode(key), GLFW.GLFW_PRESS, modifiers);
            }
            releaseAt = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(holdMs);
            return false;
        }
        if (System.nanoTime() < releaseAt) return false;
        release(mc);
        return true;
    }

    // C06 must lift either modifier without faking a release/press of the other one.
    static void setModifier(Minecraft mc, int key, boolean down) {
        int flag = modifier(key);
        long handle = mc.getWindow().getWindow();
        if (flag == 0 || (count > 0 && window != handle) || isHeld(handle, key) == down)
            throw new IllegalStateException("Invalid test modifier transition: " + key);
        if (down) {
            if (count == held.length || (modifiers & flag) != 0)
                throw new IllegalStateException("Duplicate or excess test modifier: " + key);
            window = handle;
            held[count++] = key;
            modifiers |= flag;
        } else {
            int i = 0;
            while (held[i] != key) i++;
            System.arraycopy(held, i + 1, held, i, --count - i);
            modifiers &= ~flag;
        }
        mc.keyboardHandler.keyPress(handle, key, GLFW.glfwGetKeyScancode(key),
                down ? GLFW.GLFW_PRESS : GLFW.GLFW_RELEASE, modifiers);
        if (count == 0) window = 0;
    }

    static void release(Minecraft mc) {
        try {
            while (count > 0) {
                int key = held[--count];
                modifiers &= ~modifier(key);
                mc.keyboardHandler.keyPress(window, key, GLFW.glfwGetKeyScancode(key), GLFW.GLFW_RELEASE, modifiers);
            }
        } finally {
            count = modifiers = 0;
            window = 0;
        }
    }
}
