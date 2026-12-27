package com.ashbill.niijima.clienttest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraftforge.fml.loading.FMLPaths;
import org.lwjgl.glfw.GLFW;

import java.nio.file.Files;

/** Runs the installed Yukisaki picker. No Net Music account, audio device or file chooser. */
final class C13VoiceTest {
    private static final String DISC = "com.ashbill.yukisaki.disc.";

    private C13VoiceTest() {}

    static boolean step(Minecraft mc, String action) {
        try {
            if ("open".equals(action) && mc.screen == null) {
                if (mc.getOverlay() != null) return false;
                check(Files.notExists(FMLPaths.CONFIGDIR.get().resolve("yukisaki/disc-voice.properties")),
                        "Expected a fresh test instance without voice preferences");
                mc.setScreen(new Preview());
                return false;
            }
            if (!(mc.screen instanceof Preview screen)) throw new IllegalStateException("C13 preview is not active");
            if (screen.failure != null) throw screen.failure;
            if (!screen.rendered) return false;
            return switch (action) {
                case "open" -> true;
                case "bottom" -> {
                    if (!screen.bottom) {
                        screen.picker.toBottom();
                        screen.bottom = true;
                        screen.rendered = false;
                        yield false;
                    }
                    yield true;
                }
                case "verify" -> {
                    check(screen.bottom, "Missing the bottom page");
                    screen.picker.verify();
                    LogUtils.getLogger().info("C13: nine groups, hover, two scales, scrolling, language preferences and legacy voice passed");
                    checkComputerInput(mc);
                    mc.setScreen(null);
                    yield true;
                }
                default -> throw new IllegalArgumentException("Unknown C13 action: " + action);
            };
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Cannot exercise Yukisaki VoicePicker", e);
        }
    }

    private static void check(boolean condition, String message) {
        if (!condition) throw new IllegalStateException("C13: " + message);
    }

    // Exercise the installed mixin without opening a real container or requesting a service.
    // The URL box is underneath the click. Never touch the file chooser or the craft button.
    private static void checkComputerInput(Minecraft mc) {
        try {
            String netMusic = "com.github.tartaricacid.netmusic.";
            Class<?> menuType = Class.forName(netMusic + "inventory.ComputerMenu");
            Class<?> screenType = Class.forName(netMusic + "client.gui.ComputerMenuScreen");
            Inventory inventory = mc.player.getInventory();
            Object menu = menuType.getConstructor(int.class, Inventory.class).newInstance(0, inventory);
            var screen = (AbstractContainerScreen<?>) screenType.getConstructor(menuType, Inventory.class, Component.class)
                    .newInstance(menu, inventory, Component.empty());
            screen.init(mc, mc.screen.width, mc.screen.height);
            screen.setFocused(null);
            Class<?> api = Class.forName(DISC + "VoiceCatalog");
            Object choices = api.getMethod("parse", String.class).invoke(null, catalog());
            screenType.getMethod("yukisaki$voices", api).invoke(screen, choices);
            var field = screenType.getDeclaredField("yukisaki$picker");
            field.setAccessible(true);
            Object picker = field.get(screen);
            var click = picker.getClass().getMethod("click", double.class, double.class, int.class);
            var open = picker.getClass().getField("open");
            check((boolean) click.invoke(picker, 12.0, 60.0, 0), "Cannot open in computer");
            check(screen.charTyped('x', 0), "Text passed through dropdown");
            check(screen.keyPressed(GLFW.GLFW_KEY_ESCAPE, 0, 0) && !open.getBoolean(picker), "Esc passed through dropdown");
            check((boolean) click.invoke(picker, 12.0, 60.0, 0), "Cannot reopen in computer");
            double x = screen.getGuiLeft() + 20, y = screen.getGuiTop() + 21;
            check(screen.mouseClicked(x, y, 0) && !open.getBoolean(picker), "Outside click was not consumed");
            check(screen.mouseReleased(x, y, 0) && screen.getFocused() == null, "Release or focus passed to URL box");
            C13SourcesTest.check(mc, screen);
            LogUtils.getLogger().info("C13 computer input: passed (text, Esc, outside click, release, focus)");
        } catch (ReflectiveOperationException | RuntimeException | LinkageError failure) {
            LogUtils.getLogger().error("C13 computer input: failed", failure);
            throw new IllegalStateException("C13 computer input failed", failure);
        }
    }

    private static String catalog() {
        JsonArray voices = new JsonArray();
        for (int i = 0; i < 8; i++) {
            for (String language : new String[]{"ja", "zh", "en"}) {
                JsonObject voice = new JsonObject();
                voice.addProperty("id", "test" + i + "-" + language);
                voice.addProperty("name", "Test " + (i + 1));
                voice.addProperty("group", "test" + i);
                voice.addProperty("language", language);
                voices.add(voice);
            }
        }
        // Old single-language service response has neither a name nor a group.
        JsonObject legacy = new JsonObject();
        legacy.addProperty("id", "shizuka");
        legacy.addProperty("language", "ja");
        voices.add(legacy);
        JsonObject response = new JsonObject();
        response.add("voices", voices);
        return response.toString();
    }

    // The helper has no compile-time dependency on the installed mod's version.
    private static final class Picker {
        final Class<?> type = Class.forName(DISC + "client.VoicePicker");
        final Object target;

        Picker() throws ReflectiveOperationException {
            Class<?> api = Class.forName(DISC + "VoiceCatalog");
            Object voices = api.getMethod("parse", String.class).invoke(null, catalog());
            target = type.getConstructor(api).newInstance(voices);
        }

        Component draw(GuiGraphics g, Font font, int x, int y) throws ReflectiveOperationException {
            return (Component) type.getMethod("render", GuiGraphics.class, Font.class, int.class, int.class, boolean.class)
                    .invoke(target, g, font, x, y, true);
        }

        boolean click(double x, double y) throws ReflectiveOperationException {
            return (boolean) type.getMethod("click", double.class, double.class, int.class).invoke(target, x, y, 0);
        }

        void expect(String id) throws ReflectiveOperationException {
            Object actual = type.getMethod("id").invoke(target);
            check(id.equals(actual), "Expected " + id + ", got " + actual);
        }

        void toBottom() throws ReflectiveOperationException {
            for (int i = 0; i < 4; i++) type.getMethod("wheel", double.class).invoke(target, -1.0);
            check(click(16, 169), "Last row did not accept selection");
            expect("shizuka");
        }

        void verify() throws ReflectiveOperationException {
            check(!click(117, 169), "Single language cell accepted a change");
            expect("shizuka");
            check(!click(0, 0) && !type.getField("open").getBoolean(target), "Outside click did not dismiss list");
            check(click(12, 60) && click(16, 89), "Could not reopen and select top row");
            expect("test0-ja");
            check(click(98, 89), "Chinese cell");
            expect("test0-zh");
            check(click(98, 89), "Cycle current language");
            expect("test0-en");
            check(click(98, 109), "Set another group's preference");
            expect("test0-en");
            check(click(16, 109), "Choose second group");
            expect("test1-zh");
            type.getMethod("key", int.class).invoke(target, GLFW.GLFW_KEY_ESCAPE);
            check(!type.getField("open").getBoolean(target), "Esc did not dismiss list");
            Picker restored = new Picker();
            restored.expect("test1-zh");
            check(restored.click(12, 60) && restored.click(16, 89), "Restore first group");
            restored.expect("test0-en");
        }
    }

    private static final class Preview extends Screen {
        final Picker picker;
        boolean initial = true, bottom, rendered;
        RuntimeException failure;

        Preview() throws ReflectiveOperationException {
            super(Component.literal("C13"));
            picker = new Picker();
            picker.expect("test0-ja");
        }

        @Override public boolean isPauseScreen() { return false; }

        @Override public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
            if (failure != null) return;
            try {
                g.fill(0, 0, width, height, 0xff20252a);
                float base = Math.min(1f, Math.min(width / 350f, height / 240f));
                if (initial) {
                    Component tip = picker.draw(g, font, 12, 60);
                    check(tip != null && "Test 1（JA）".equals(tip.getString()), "Incorrect hover label");
                    check(picker.click(12, 60), "Cannot open picker");
                    initial = false;
                }
                for (int i = 0; i < 2; i++) {
                    float scale = i == 0 ? base : base * 1.25f;
                    g.pose().pushPose();
                    try {
                        g.pose().translate(width * (i == 0 ? 0.25f : 0.75f) - 74 * scale, (height - 183 * scale) / 2, 0);
                        g.pose().scale(scale, scale, 1);
                        picker.draw(g, font, 98, 109);
                    } finally {
                        g.pose().popPose();
                    }
                }
                rendered = true;
            } catch (ReflectiveOperationException | RuntimeException e) {
                failure = new IllegalStateException("C13 render failed", e);
            }
        }
    }
}
