package com.ashbill.niijima.clienttest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** C06 / K3. Only called by ClientTest after its private test-world check. */
final class C06Storage {
    private static final String STORAGE = "maid_storage_manager:storage_define_bauble";
    private static final String GUIDE = "maid_storage_manager:craft_guide";
    private static final String PAD = "maid_storage_manager:progress_pad";
    private static final String JETPACK = "create_jetpack:jetpack";

    private interface Action { void execute() throws IOException, ReflectiveOperationException; }
    private record Stage(String name, int delayMs, Action action) {}
    private final ArrayDeque<Stage> stages = new ArrayDeque<>();
    private final JsonArray observations = new JsonArray();
    private final JsonArray failures = new JsonArray();
    private CompletableFuture<Void> job;
    private int syncDelay;
    private BlockPos origin;
    private long ready;
    private boolean initialEngine;
    private Path output;
    private Minecraft mc;

    boolean tick(Minecraft client, Path run) throws IOException {
        if (origin == null) {
            mc = client;
            output = Files.createDirectory(run.resolve("C06"));
            origin = new BlockPos(mc.player.getBlockX(), 276, mc.player.getBlockZ());
            schedule();
        } else if (!output.getParent().equals(run)) {
            throw new IllegalStateException("C06 requires a fresh test session");
        }
        if (job != null) {
            if (!job.isDone()) return false;
            job.join();
            job = null;
            ready = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(syncDelay);
        }
        if (System.nanoTime() < ready) return false;
        if (stages.isEmpty()) {
            if (failures.size() != 0) throw new IllegalStateException("C06: " + failures);
            return true;
        }

        Stage stage = stages.remove();
        try {
            stage.action().execute();
        } catch (ReflectiveOperationException | RuntimeException e) {
            failures.add(stage.name() + ": " + e);
            throw new IllegalStateException("C06 " + stage.name(), e);
        } finally {
            JsonObject progress = new JsonObject();
            progress.addProperty("stage", stage.name());
            progress.addProperty("platform", origin.toShortString());
            progress.add("observations", observations);
            progress.add("failures", failures);
            Files.writeString(output.resolve("checks.json"), progress.toString());
        }
        if (job != null) syncDelay = stage.delayMs();
        else ready = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(stage.delayMs());
        return false;
    }

    private void after(String name, int delay, Action action) {
        stages.add(new Stage(name, delay, action));
    }

    private void check(boolean ok, String condition) {
        if (!ok) failures.add(condition);
    }

    private void select(int slot) {
        after("select " + slot, 450, () -> mc.player.getInventory().selected = slot);
    }

    private void press(String key, int delay) {
        after(key, delay, () -> TestKeys.step(mc, key, delay));
    }

    private void release() {
        after("release", 400, () -> TestKeys.release(mc));
    }

    private void schedule() {
        after("build", 1400, () -> {
            mc.player.getInventory().selected = 0;
            server(player -> build(player, origin));
        });
        after("verify fixture", 150, () -> {
            if (!origin.equals(mc.player.blockPosition()) || !mc.player.onGround()
                    || !mc.level.getBlockState(origin.offset(2, 1, 4)).is(Blocks.CHEST)
                    || !mc.level.getBlockState(origin.offset(-2, 1, 4)).is(Blocks.CHEST)
                    || !boundTo(1, 2) || !boundTo(2, -2)
                    || !isItem(slot(3), GUIDE) || !isItem(slot(4), PAD)
                    || !isItem(mc.player.getItemBySlot(EquipmentSlot.CHEST), JETPACK))
                throw new IllegalStateException("Expected two bound storage markers and the C06 hotbar");
            initialEngine = engine();
        });

        // Facing south: the +X chest is on the left of the frame.
        frame("empty", 0, false, 0);
        press("ALT", 550);
        frame("empty-held", 0, true, 0);
        release();
        frame("empty-released", 0, false, 0);
        select(1);
        frame("A-visible", 1, false, -1);
        after("wall", 850, () -> server(player -> {
            ServerLevel level = player.serverLevel();
            for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-4, 0, 2), origin.offset(4, 4, 2)))
                level.setBlockAndUpdate(pos, Blocks.WHITE_CONCRETE.defaultBlockState());
        }));
        after("wall synced", 100, () -> {
            for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-4, 0, 2), origin.offset(4, 4, 2)))
                if (!mc.level.getBlockState(pos).is(Blocks.WHITE_CONCRETE))
                    throw new IllegalStateException("Wall is missing at " + pos);
        });
        frame("A-hidden", 1, false, 0);
        press("ALT", 550);
        frame("A-held", 1, true, -1);
        release();
        frame("A-released", 1, false, 0);
        press("ALT", 550);
        select(2);
        frame("B-held", 2, true, 1);
        select(0);
        frame("tool-away", 0, true, 0);
        release();
        frame("tool-away-released", 0, false, 0);

        select(1);
        press("ALT+G", 200);
        release();
        after("curios", 200, () -> {
            check(recordEngine("alt-g", "CuriosScreenV2") == initialEngine, "Alt+G toggled the jetpack");
            try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                image.writeToFile(output.resolve("alt-g.png"));
            }
        });
        after("close curios", 500, () -> {
            if (mc.screen != null) mc.screen.onClose();
        });
        frame("after-combo", 1, false, 0);
        press("G", 160);
        release();
        after("G toggled", 100, () -> check(recordEngine("G-once", "hud") != initialEngine, "G did not toggle the jetpack"));
        press("G", 160);
        release();
        after("G restored", 100, () -> check(recordEngine("G-twice", "hud") == initialEngine, "second G did not restore the jetpack"));

        wheel("plain-empty", 0, false, 1);
        wheel("alt-empty", 0, true, 1);
        wheel("alt-storage", 1, true, 2);
        wheel("alt-guide", 3, true, 3);
        wheel("alt-pad", 4, true, 4);
        wheel("guide-after-release", 3, false, 4);
        select(0);
        frame("end", 0, false, 0);
        after("bindings retained", 0, () -> check(boundTo(1, 2) && boundTo(2, -2), "storage bindings changed"));
    }

    private void server(java.util.function.Consumer<ServerPlayer> action) {
        UUID id = mc.player.getUUID();
        var server = mc.getSingleplayerServer();
        String ownWorld = server.getWorldData().getLevelName();
        job = CompletableFuture.runAsync(() -> {
            ServerPlayer player = server.getPlayerList().getPlayer(id);
            if (server.isPublished() || player == null || !ownWorld.startsWith("niijima-test-")
                    || !server.getWorldData().getLevelName().equals(ownWorld) || player.serverLevel() != server.overworld())
                throw new IllegalStateException("C06 requires the private test overworld");
            action.accept(player);
        }, server);
    }

    private static void build(ServerPlayer player, BlockPos origin) {
        ServerLevel level = player.serverLevel();
        for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-6, -1, -2), origin.offset(6, 4, 6))) {
            boolean solid = pos.getY() < origin.getY() || pos.getZ() == origin.getZ() + 6;
            level.setBlockAndUpdate(pos, (solid ? Blocks.WHITE_CONCRETE : Blocks.AIR).defaultBlockState());
        }
        player.teleportTo(level, origin.getX() + .5, origin.getY(), origin.getZ() + .5, 0f, 0f);
        var inventory = player.getInventory();
        inventory.selected = 0;
        inventory.setItem(0, ItemStack.EMPTY);
        inventory.setItem(1, bind(player, origin.offset(2, 1, 4)));
        inventory.setItem(2, bind(player, origin.offset(-2, 1, 4)));
        inventory.setItem(3, item(GUIDE));
        inventory.setItem(4, item(PAD));
        player.setItemSlot(EquipmentSlot.CHEST, item(JETPACK));
        player.inventoryMenu.broadcastChanges();
    }

    private static ItemStack bind(ServerPlayer player, BlockPos pos) {
        player.serverLevel().setBlockAndUpdate(pos, Blocks.CHEST.defaultBlockState());
        ItemStack tool = item(STORAGE);
        boolean shift = player.isShiftKeyDown();
        ItemStack previous = player.getMainHandItem();
        try {
            player.setItemInHand(InteractionHand.MAIN_HAND, tool);
            player.setShiftKeyDown(true);
            BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(pos), Direction.NORTH, pos, false);
            // Exercise the mod's own target validation and tag writer, not a synthetic "storages" tag.
            tool.getItem().useOn(new UseOnContext(player, InteractionHand.MAIN_HAND, hit));
            return tool;
        } finally {
            player.setShiftKeyDown(shift);
            player.setItemInHand(InteractionHand.MAIN_HAND, previous);
        }
    }

    private static ItemStack item(String name) {
        return new ItemStack(BuiltInRegistries.ITEM.getOptional(new ResourceLocation(name)).orElseThrow());
    }

    private static boolean isItem(ItemStack stack, String name) {
        return BuiltInRegistries.ITEM.getKey(stack.getItem()).toString().equals(name);
    }

    private ItemStack slot(int index) {
        return mc.player.getInventory().getItem(index);
    }

    private boolean boundTo(int index, int dx) {
        ItemStack stack = slot(index);
        if (!isItem(stack, STORAGE) || !stack.hasTag()) return false;
        var bindings = stack.getTag().getList("storages", Tag.TAG_COMPOUND);
        return bindings.size() == 1 && bindings.getCompound(0).getLong("pos") == origin.offset(dx, 1, 4).asLong();
    }

    private boolean engine() throws ReflectiveOperationException {
        Class<?> keys = Class.forName("com.possible_triangle.flightlib.api.FlightKey");
        return (boolean) keys.getMethod("isPressed", LivingEntity.class)
                .invoke(keys.getField("TOGGLE_ACTIVE").get(null), mc.player);
    }

    private boolean seeThrough() throws ReflectiveOperationException {
        return Class.forName("studio.fantasyit.maid_storage_manager.util.BoxRenderUtil")
                .getField("useSeeThroughBox").getBoolean(null);
    }

    private boolean recordEngine(String name, String expectedScreen) throws ReflectiveOperationException {
        boolean active = engine();
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("engine", active);
        row.addProperty("screen", mc.screen == null ? "hud" : mc.screen.getClass().getSimpleName());
        check(row.get("screen").getAsString().equals(expectedScreen), name + ": expected " + expectedScreen);
        observations.add(row);
        return active;
    }

    private JsonObject sample(String name, int expectedSlot, boolean alt) throws ReflectiveOperationException {
        JsonObject row = new JsonObject();
        observations.add(row);
        row.addProperty("name", name);
        row.addProperty("slot", mc.player.getInventory().selected);
        row.addProperty("screen", mc.screen == null ? "hud" : mc.screen.getClass().getSimpleName());
        row.addProperty("through", seeThrough());
        row.addProperty("engine", engine());
        check(row.get("slot").getAsInt() == expectedSlot, name + ": expected slot " + expectedSlot);
        check(row.get("through").getAsBoolean() == alt, name + ": unexpected see-through flag");
        check(row.get("engine").getAsBoolean() == initialEngine, name + ": unexpected jetpack toggle");
        check(mc.screen == null && mc.getOverlay() == null, name + ": unexpected screen or overlay");
        return row;
    }

    private void frame(String name, int index, boolean alt, int side) {
        after(name, 80, () -> {
            JsonObject row = sample(name, index, alt);
            try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                image.writeToFile(output.resolve(name + ".png"));
                int w = image.getWidth(), h = image.getHeight();
                int left = 0, right = 0;
                // APPEND outlines use RGB (0.40, 0.73, 0.42). Exclude HUD, hand and crosshair.
                for (int y = h * 37 / 100; y < h * 63 / 100; y++) {
                    for (int x = w / 8; x < w * 7 / 8; x++) {
                        if (Math.abs(x - w / 2) < w / 48) continue;
                        int pixel = image.getPixelRGBA(x, y);
                        int red = pixel & 255, green = pixel >> 8 & 255, blue = pixel >> 16 & 255;
                        if (green > Math.max(red, blue) + 32 && Math.abs(red - blue) < 26) {
                            if (x < w / 2) left++;
                            else right++;
                        }
                    }
                }
                int minimum = Math.max(24, h / 20);
                row.addProperty("leftGreen", left);
                row.addProperty("rightGreen", right);
                row.addProperty("minimum", minimum);
                check((left >= minimum) == (side < 0) && (right >= minimum) == (side > 0),
                        name + ": wrong outline, left=" + left + ", right=" + right);
            }
        });
    }

    private void wheel(String name, int from, boolean alt, int to) {
        select(from);
        if (alt) press("ALT", 200);
        after(name + " scroll", 600, () -> {
            sample(name + "-before", from, alt);
            Method callback;
            try {
                callback = MouseHandler.class.getDeclaredMethod("onScroll", long.class, double.class, double.class);
            } catch (NoSuchMethodException production) {
                callback = MouseHandler.class.getDeclaredMethod("m_91526_", long.class, double.class, double.class);
            }
            callback.setAccessible(true);
            callback.invoke(mc.mouseHandler, mc.getWindow().getWindow(), 0.0, -1.0);
        });
        after(name + " verify", 80, () -> {
            JsonObject row = sample(name + "-after", to, alt);
            var tag = slot(from).getTag();
            if (alt && from == 3) {
                int special = tag == null ? 0 : tag.getInt("special");
                row.addProperty("special", special);
                check(special != 0, "guide did not change special mode");
            } else if (alt && from == 4) {
                String selecting = tag == null ? "" : tag.getString("selecting");
                row.addProperty("selecting", selecting);
                check(!selecting.isEmpty() && !"Viewing".equals(selecting), "pad did not change selection");
            }
        });
        if (alt) release();
    }
}
