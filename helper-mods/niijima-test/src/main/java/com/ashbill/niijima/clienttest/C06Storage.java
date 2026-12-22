package com.ashbill.niijima.clienttest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.Minecraft;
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

    interface Action { void execute() throws IOException, ReflectiveOperationException; }
    interface Poll { boolean tick() throws IOException, ReflectiveOperationException; }
    private record Stage(String name, int delayMs, Poll action) {}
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
            try {
                job.join();
            } catch (RuntimeException e) {
                failures.add("C06 server: " + e);
                save("server error");
                throw e;
            }
            job = null;
            ready = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(syncDelay);
        }
        if (System.nanoTime() < ready) return false;
        if (stages.isEmpty()) {
            if (failures.size() != 0) throw new IllegalStateException("C06: " + failures);
            return true;
        }

        Stage stage = stages.element();
        try {
            if (!stage.action().tick()) return false;
        } catch (ReflectiveOperationException | RuntimeException e) {
            failures.add(stage.name() + ": " + e);
            save(stage.name());
            throw new IllegalStateException("C06 " + stage.name(), e);
        }
        stages.remove();
        save(stage.name());
        if (job != null) syncDelay = stage.delayMs();
        else ready = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(stage.delayMs());
        return false;
    }

    private void save(String stage) throws IOException {
        JsonObject progress = new JsonObject();
        progress.addProperty("suite", "c06-scroll-v2");
        progress.addProperty("stage", stage);
        if (!stages.isEmpty()) progress.addProperty("next", stages.element().name());
        progress.addProperty("platform", origin.toShortString());
        progress.add("observations", observations);
        progress.add("failures", failures);
        Files.writeString(output.resolve("checks.json"), progress.toString());
    }

    void after(String name, int delay, Action action) {
        stages.add(new Stage(name, delay, () -> {
            action.execute();
            return true;
        }));
    }

    void until(String name, Poll action) {
        stages.add(new Stage(name, 0, action));
    }

    void check(boolean ok, String condition) {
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
                    || !isItem(slot(5), "minecraft:stone") || !isItem(slot(6), "maid_storage_manager:logistics_guide")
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

        C06Scroll scroll = new C06Scroll(mc, this);
        scroll.walking();
        select(0);
        frame("end", 0, false, 0);
        scroll.driving();
        select(0);
        after("bindings retained", 0, () -> check(boundTo(1, 2) && boundTo(2, -2), "storage bindings changed"));
    }

    void server(java.util.function.Consumer<ServerPlayer> action) {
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
        inventory.setItem(3, C06Items.guide());
        inventory.setItem(4, item(PAD));
        inventory.setItem(5, item("minecraft:stone"));
        inventory.setItem(6, C06Items.logistics());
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

    JsonObject sample(String name, int expectedSlot, boolean alt) throws ReflectiveOperationException {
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

}
