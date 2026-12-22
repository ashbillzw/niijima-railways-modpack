package com.ashbill.niijima.clienttest;

import com.google.gson.JsonObject;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import org.lwjgl.glfw.GLFW;

import java.lang.reflect.Field;
import java.lang.reflect.Method;

/** One downward notch per observation pair, routed through Minecraft and Forge. */
final class C06Scroll {
    private enum Hand {
        EMPTY(0, "minecraft:air"), STORAGE(1, "maid_storage_manager:storage_define_bauble"),
        GUIDE(3, "maid_storage_manager:craft_guide"), PAD(4, "maid_storage_manager:progress_pad"),
        STONE(5, "minecraft:stone"), LOGISTICS(6, "maid_storage_manager:logistics_guide");

        final int slot;
        final String id;

        Hand(int slot, String id) {
            this.slot = slot;
            this.id = id;
        }
    }

    private enum Keys {
        PLAIN(false, false), ALT(false, true), BOTH(true, true), SNEAK(true, false);

        final boolean sneak, alt;

        Keys(boolean sneak, boolean alt) {
            this.sneak = sneak;
            this.alt = alt;
        }
    }

    private enum Effect { SLOT, ITEM, THROTTLE }

    private final Minecraft mc;
    private final C06Storage run;
    private final C06Train train = new C06Train();
    private Method onScroll;
    private Field altSpecial;
    private int readyTick;
    private Keys held = Keys.PLAIN;
    private JsonObject beforeKeys;
    private JsonObject before;
    private Double lastThrottle;
    private C06Train.State cabBefore;
    private ServerReading server;

    private record ServerReading(JsonObject item, int slot, boolean sneak, C06Train.State cab) {}

    C06Scroll(Minecraft mc, C06Storage run) {
        this.mc = mc;
        this.run = run;
    }

    void walking() {
        run.after("scroll inputs", 0, () -> {
            try {
                onScroll = MouseHandler.class.getDeclaredMethod("onScroll", long.class, double.class, double.class);
            } catch (NoSuchMethodException production) {
                onScroll = MouseHandler.class.getDeclaredMethod("m_91526_", long.class, double.class, double.class);
            }
            onScroll.setAccessible(true);
            altSpecial = Class.forName("studio.fantasyit.maid_storage_manager.event.InputEvent")
                    .getDeclaredField("pressingSpecialKey");
            altSpecial.setAccessible(true);
        });
        for (Hand hand : Hand.values()) {
            String label = hand.name().toLowerCase(java.util.Locale.ROOT);
            Effect alt = hand == Hand.GUIDE || hand == Hand.PAD ? Effect.ITEM : Effect.SLOT;
            Effect sneak = hand == Hand.EMPTY || hand == Hand.STONE ? Effect.SLOT : Effect.ITEM;
            // Both orders, including lifting the first key while keeping the second held.
            walk("plain-" + label, hand, Keys.PLAIN, Effect.SLOT);
            walk("alt-" + label, hand, Keys.ALT, alt);
            walk("alt-then-shift-" + label, hand, Keys.BOTH, sneak);
            walk("keep-shift-" + label, hand, Keys.SNEAK, sneak);
            walk("shift-then-alt-" + label, hand, Keys.BOTH, sneak);
            walk("keep-alt-" + label, hand, Keys.ALT, alt);
            walk(label + "-after-release", hand, Keys.PLAIN, Effect.SLOT);
        }
    }

    void driving() {
        run.until("take train controls", () -> train.enter(mc));
        drive("drive-empty", Hand.EMPTY, Keys.PLAIN, Effect.THROTTLE);
        drive("drive-guide", Hand.GUIDE, Keys.PLAIN, Effect.THROTTLE);
        drive("drive-alt-guide", Hand.GUIDE, Keys.ALT, Effect.ITEM);
        drive("drive-alt-stone", Hand.STONE, Keys.ALT, Effect.THROTTLE);
        drive("drive-alt-empty", Hand.EMPTY, Keys.ALT, Effect.THROTTLE);
        drive("drive-alt-storage", Hand.STORAGE, Keys.ALT, Effect.THROTTLE);
        drive("drive-alt-logistics", Hand.LOGISTICS, Keys.ALT, Effect.THROTTLE);
        drive("drive-alt-pad", Hand.PAD, Keys.ALT, Effect.ITEM);
        drive("drive-after-release", Hand.PAD, Keys.PLAIN, Effect.THROTTLE);
        run.until("leave train controls", () -> train.leave(mc));
        wheel("after-driving", Hand.STONE, Keys.PLAIN, Effect.SLOT, true, false);
    }

    private void walk(String name, Hand hand, Keys keys, Effect effect) {
        wheel(name, hand, keys, effect, false, false);
    }

    private void drive(String name, Hand hand, Keys keys, Effect effect) {
        wheel(name, hand, keys, effect, true, true);
    }

    private void wheel(String name, Hand hand, Keys keys, Effect effect, boolean hasTrain, boolean driving) {
        run.after(name + " prepare", 0, () -> {
            mc.player.getInventory().selected = hand.slot;
            beforeKeys = C06Items.state(mc.player.getInventory().getItem(hand.slot));
            if (held.alt != keys.alt) TestKeys.setModifier(mc, GLFW.GLFW_KEY_LEFT_ALT, keys.alt);
            if (held.sneak != keys.sneak) TestKeys.setModifier(mc, GLFW.GLFW_KEY_LEFT_SHIFT, keys.sneak);
            held = keys;
            readyTick = mc.player.tickCount + 3;
        });
        run.until(name + " ready", () -> {
            if (mc.player.tickCount < readyTick) return false;
            readServer(hand, hasTrain);
            return true;
        });
        run.after(name + " scroll", 0, () -> {
            before = observe(name + "-before", hand, keys, effect, hand.slot, driving);
            if (!hand.id.equals(before.get("id").getAsString()))
                throw new IllegalStateException(name + ": unexpected starting item " + before);
            run.check(beforeKeys.equals(before), name + ": item changed before scrolling, was " + beforeKeys);
            cabBefore = server.cab();
            if (hasTrain && lastThrottle != null)
                run.check(Math.abs(cabBefore.throttle() - lastThrottle) < 1e-5,
                        name + ": throttle changed between notches, was " + lastThrottle);
            if (driving && cabBefore.throttle() <= 2.0 / 18)
                throw new IllegalStateException(name + ": no throttle headroom");
            onScroll.invoke(mc.mouseHandler, mc.getWindow().getWindow(), 0.0, -1.0);
            // Create batches TrainHUD edits for five ticks before sending them to the server.
            readyTick = mc.player.tickCount + (hasTrain ? 10 : 4);
        });
        run.until(name + " settle", () -> {
            if (mc.player.tickCount < readyTick) return false;
            readServer(hand, hasTrain);
            return true;
        });
        run.after(name + " verify", 0, () -> {
            int slot = hand.slot + (effect == Effect.SLOT ? 1 : 0);
            JsonObject after = observe(name + "-after", hand, keys, effect, slot, driving);
            String mismatch = C06Items.mismatch(before, after, keys.sneak, keys.alt);
            if (mismatch != null) run.check(false, name + ": " + mismatch);
            if (hasTrain) {
                double expected = cabBefore.throttle() - (effect == Effect.THROTTLE ? 1f / 18 : 0);
                lastThrottle = server.cab().throttle();
                run.check(Math.abs(server.cab().throttle() - expected) < 1e-5,
                        name + ": expected throttle " + expected + ", got " + server.cab().throttle());
            }
        });
    }

    private void readServer(Hand hand, boolean hasTrain) {
        run.server(player -> server = new ServerReading(C06Items.state(player.getInventory().getItem(hand.slot)),
                player.getInventory().selected, player.isShiftKeyDown(), hasTrain ? train.serverState(player) : null));
    }

    private JsonObject observe(String name, Hand hand, Keys keys, Effect effect, int expectedSlot, boolean driving)
            throws ReflectiveOperationException {
        JsonObject row = run.sample(name, expectedSlot, keys.alt);
        // A successful hotbar scroll changes the selected stack. Always inspect the original slot.
        JsonObject item = C06Items.state(mc.player.getInventory().getItem(hand.slot));
        boolean alt = altSpecial.getBoolean(null);
        boolean sneak = mc.player.isShiftKeyDown();
        row.addProperty("expected", effect.name());
        row.addProperty("sourceSlot", hand.slot);
        row.add("item", item);
        row.addProperty("alt", alt);
        row.addProperty("sneak", sneak);
        row.addProperty("crouching", mc.player.isCrouching());
        row.addProperty("serverSneak", server.sneak());
        row.addProperty("serverSlot", server.slot());
        if (!server.item().equals(item)) {
            row.add("serverItem", server.item());
            run.check(false, name + ": client and server disagree on the source item");
        }
        run.check(server.slot() == expectedSlot, name + ": expected server slot " + expectedSlot);
        if (alt != keys.alt || sneak != keys.sneak || server.sneak() != keys.sneak
                || mc.player.isCrouching() != keys.sneak)
            throw new IllegalStateException(name + ": modifier state does not match " + keys);
        if (server.cab() != null) {
            C06Train.State client = train.clientState(mc);
            row.addProperty("driving", client.driving());
            row.addProperty("serverDriving", server.cab().driving());
            row.addProperty("target", client.target());
            row.addProperty("serverThrottle", server.cab().throttle());
            if (client.driving() != driving || server.cab().driving() != driving)
                throw new IllegalStateException(name + ": unexpected control state");
            run.check(Math.abs(client.target() - server.cab().throttle()) < 1e-5,
                    name + ": HUD target differs from server throttle");
        }
        return item;
    }
}
