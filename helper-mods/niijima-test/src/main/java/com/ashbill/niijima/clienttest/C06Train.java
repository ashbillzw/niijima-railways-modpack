package com.ashbill.niijima.clienttest;

import com.mojang.logging.LogUtils;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.lwjgl.glfw.GLFW;

import java.lang.ref.Reference;
import java.lang.reflect.Field;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** C06 only. A stationary Create 0.5.1.j train and a fixed platform within reach of its controls. */
final class C06Train {
    private static final String CREATE = "com.simibubi.create.content.";
    private static final double INITIAL = 14f / 18;
    private static final int SPACING = 8;

    // TrainHUD uses editedThrottle until the server echoes the new Train.throttle.
    record State(boolean driving, double throttle, Double editedThrottle) {
        double target() {
            return editedThrottle == null ? throttle : editedThrottle;
        }
    }

    private record Cab(int entityId, UUID entityUuid, UUID trainId, BlockPos controls, Vec3 feet, Vec3 target) {
        Entity find(Level level) {
            Entity entity = level.getEntity(entityId);
            if (entity == null || entity.isRemoved()) return null;
            check(entityUuid.equals(entity.getUUID()), "carriage ID was reused");
            return entity;
        }
    }

    private MinecraftServer server;
    private UUID owner;
    private Cab cab;
    private CompletableFuture<Cab> building;
    private CompletableFuture<Boolean> confirmation;
    private long deadline;
    private boolean clicked;
    private boolean leaving;
    private boolean shiftHeld;
    private boolean shiftReleased;
    private double exitThrottle;

    // Only the integrated server thread advances assembly. No train or entity crosses threads.
    private enum Phase { RAILS, STATION, BUILD, ASSEMBLE, CARRIAGE }
    private volatile Phase phase = Phase.RAILS;
    private BlockPos rail;
    private BlockPos station;
    private long nextTick;
    private Object carriage;

    boolean enter(Minecraft mc) {
        if (server == null) {
            server = mc.getSingleplayerServer();
            owner = mc.player.getUUID();
            deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(16);
        }
        requireClient(mc);
        check(System.nanoTime() < deadline, "timeout entering at " + (clicked ? "control confirmation" : phase));
        if (cab == null) {
            if (building != null) {
                if (!building.isDone()) return false;
                cab = building.join();
                building = null;
            }
            if (cab == null) {
                building = server.submit(() -> {
                    try {
                        return assemble(requirePlayer());
                    } catch (ReflectiveOperationException e) {
                        throw new IllegalStateException("C06 train assembly at " + phase, e);
                    }
                });
                return false;
            }
        }
        if (!clicked) {
            Entity entity = cab.find(mc.level);
            if (entity == null || !mc.player.onGround() || mc.player.position().distanceTo(cab.feet()) > .1
                    || !mc.level.getBlockState(BlockPos.containing(cab.feet()).below()).is(Blocks.WHITE_CONCRETE)
                    || mc.player.getLookAngle().dot(cab.target().subtract(mc.player.getEyePosition()).normalize()) < .999)
                return false;
            try {
                if (call(entity, "getCarriage") == null || call(entity, "getContraption") == null
                        || center(entity, cab.controls()).distanceTo(cab.target()) > .1) return false;
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("C06 cannot locate client controls", e);
            }
            check(mc.player.getMainHandItem().isEmpty() && !mc.player.isShiftKeyDown(), "expected empty hand and no Shift");
            check(!clientState(mc).driving(), "already driving before use");
            // The usual right-click path does Create's raycast, local interaction and server packet.
            KeyMapping.click(mc.options.keyUse.getKey());
            clicked = true;
            return false;
        }
        State state = clientState(mc);
        return state.driving() && state.editedThrottle() == null && close(state.throttle(), INITIAL)
                && confirmed(true, INITIAL);
    }

    boolean leave(Minecraft mc) {
        try {
            requireClient(mc);
            if (!leaving) {
                leaving = true;
                deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(5);
            }
            State state = clientState(mc);
            check(System.nanoTime() < deadline, "timeout waiting for HUD acknowledgement or Shift exit: " + state);
            if (!shiftHeld && !shiftReleased) {
                check(state.driving(), "lost control before Shift");
                // After leaving, Create no longer sends this player periodic HUD updates.
                if (state.editedThrottle() != null || !confirmed(true, state.throttle())) return false;
                exitThrottle = state.throttle();
                TestKeys.setModifier(mc, GLFW.GLFW_KEY_LEFT_SHIFT, true);
                shiftHeld = true;
                return false;
            }
            if (state.driving()) return false;
            if (shiftHeld) {
                TestKeys.setModifier(mc, GLFW.GLFW_KEY_LEFT_SHIFT, false);
                shiftHeld = false;
                shiftReleased = true;
                return false;
            }
            check(state.editedThrottle() == null && close(state.throttle(), exitThrottle), "HUD changed on exit");
            return !mc.player.isShiftKeyDown() && !mc.player.isCrouching() && mc.player.onGround()
                    && confirmed(false, exitThrottle);
        } catch (RuntimeException e) {
            if (shiftHeld) TestKeys.release(mc);
            throw e;
        }
    }

    State clientState(Minecraft mc) {
        requireClient(mc);
        try {
            Entity entity = cab.find(mc.level);
            check(entity != null, "client lost the carriage");
            Class<?> controls = Class.forName(CREATE + "contraptions.actors.trainControls.ControlsHandler");
            Object active = controls.getMethod("getContraption").invoke(null);
            check(active == null || active == entity && cab.controls().equals(controls.getMethod("getControlsPos").invoke(null)),
                    "unexpected client controls");
            Field edit = Class.forName(CREATE + "trains.TrainHUD").getDeclaredField("editedThrottle");
            edit.setAccessible(true);
            return new State(active != null, throttle(entity), (Double) edit.get(null));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("C06 cannot read TrainHUD", e);
        }
    }

    State serverState(ServerPlayer player) {
        check(requirePlayer() == player, "unexpected server player");
        try {
            Entity entity = cab.find(player.serverLevel());
            check(entity != null, "server lost the carriage");
            Optional<?> driver = (Optional<?>) call(entity, "getControllingPlayer");
            check(driver.isEmpty() || owner.equals(driver.get()), "unexpected server driver");
            return new State(driver.isPresent(), throttle(entity), null);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("C06 cannot read server train", e);
        }
    }

    private double throttle(Entity entity) throws ReflectiveOperationException {
        Object train = field(call(entity, "getCarriage"), "train");
        check(cab.trainId().equals(field(train, "id")) && !(boolean) field(train, "derailed"), "invalid train");
        return (double) field(train, "throttle");
    }

    private boolean confirmed(boolean driving, double expected) {
        if (confirmation != null) {
            if (!confirmation.isDone()) return false;
            boolean ok = confirmation.join();
            confirmation = null;
            if (ok) return true;
        }
        confirmation = server.submit(() -> {
            ServerPlayer player = requirePlayer();
            State state = serverState(player);
            return state.driving() == driving && close(state.throttle(), expected) && !player.isShiftKeyDown();
        });
        return false;
    }

    private void requireClient(Minecraft mc) {
        check(server != null && mc.getSingleplayerServer() == server && mc.level != null
                && mc.level.dimension() == Level.OVERWORLD && mc.player != null && owner.equals(mc.player.getUUID())
                && !mc.player.isSpectator() && mc.screen == null && mc.getOverlay() == null, "expected private overworld HUD");
    }

    private ServerPlayer requirePlayer() {
        check(server.isSameThread(), "expected server thread");
        ServerPlayer player = server.getPlayerList().getPlayer(owner);
        check(!server.isPublished() && server.getPlayerCount() == 1 && player != null && !player.isSpectator()
                && player.serverLevel() == server.overworld() && server.getWorldData().getLevelName().startsWith("niijima-test-"),
                "expected only the test player in a private overworld");
        return player;
    }

    private Cab assemble(ServerPlayer player) throws ReflectiveOperationException {
        ServerLevel level = player.serverLevel();
        long time = level.getGameTime();
        if (time < nextTick) return null;
        nextTick = time + 1;
        switch (phase) {
            case RAILS -> {
                rail = new BlockPos(player.getBlockX(), 304, player.getBlockZ() - 16);
                station = rail.south(5);
                for (BlockPos pos : BlockPos.betweenClosed(rail.offset(-12, 0, -1), rail.offset(20, 5, 5)))
                    check(level.isEmptyBlock(pos), "fixture area occupied at " + pos);
                BlockState track = with(block("track"), "shape", "xo");
                for (int dx = -12; dx <= 20; dx++) place(level, rail.east(dx), track);
                phase = Phase.STATION;
                nextTick = time + 20;
            }
            case STATION -> {
                place(level, station, block("track_station"));
                Object target = field(level.getBlockEntity(station), "edgePoint");
                CompoundTag tag = new CompoundTag();
                tag.put("TargetTrack", NbtUtils.writeBlockPos(rail.subtract(station)));
                tag.putBoolean("TargetDirection", true);
                tag.putBoolean("Ortho", true);
                target.getClass().getMethod("read", CompoundTag.class, boolean.class).invoke(target, tag, false);
                phase = Phase.BUILD;
                nextTick = time + 12;
            }
            case BUILD -> {
                Object be = level.getBlockEntity(station);
                if (call(be, "getStation") == null) return null;
                check(call(be, "getAssemblyDirection") == Direction.EAST, "unexpected assembly direction");
                check((boolean) be.getClass().getMethod("enterAssemblyMode", ServerPlayer.class).invoke(be, player),
                        "station rejected assembly mode");
                BlockPos first = rail.east().above();
                BlockState bogey = with(block("small_bogey"), "axis", "x");
                place(level, first, bogey);
                place(level, first.east(SPACING), bogey);
                for (BlockPos pos : BlockPos.betweenClosed(first.offset(0, 1, -1), first.offset(SPACING, 1, 1)))
                    place(level, pos, Blocks.OAK_PLANKS.defaultBlockState());
                place(level, first.above(2), with(block("controls"), "facing", "east"));
                Class<?> glue = Class.forName(CREATE + "contraptions.glue.SuperGlueEntity");
                AABB box = (AABB) glue.getMethod("span", BlockPos.class, BlockPos.class)
                        .invoke(null, first.north(), first.offset(SPACING, 2, 1));
                check(level.addFreshEntity((Entity) glue.getConstructor(Level.class, AABB.class).newInstance(level, box)),
                        "cannot place glue");
                phase = Phase.ASSEMBLE;
                nextTick = time + 10;
            }
            case ASSEMBLE -> {
                Object be = level.getBlockEntity(station);
                be.getClass().getMethod("assemble", UUID.class).invoke(be, owner);
                Object train = call(call(be, "getStation"), "getPresentTrain");
                check(train != null, "station assembly failed");
                List<?> cars = (List<?>) field(train, "carriages");
                check(cars.size() == 1, "expected a single carriage");
                carriage = cars.get(0);
                check((int) field(carriage, "bogeySpacing") == SPACING, "missing rear bogey");
                // Set the starting notch once on the server. All further changes must come from the wheel.
                train.getClass().getField("throttle").setDouble(train, INITIAL);
                call(be, "exitAssemblyMode");
                phase = Phase.CARRIAGE;
                nextTick = time + 16;
            }
            case CARRIAGE -> {
                Object side = carriage.getClass().getMethod("getDimensionalIfPresent", ResourceKey.class)
                        .invoke(carriage, Level.OVERWORLD);
                if (side == null) return null;
                Reference<?> ref = (Reference<?>) field(side, "entity");
                Entity entity = ref == null ? null : (Entity) ref.get();
                if (entity == null || entity.isRemoved()) return null;
                check(entity.level() == level && call(entity, "getCarriage") == carriage, "unexpected carriage");
                BlockPos controls = findControls(entity);
                Vec3 target = center(entity, controls);
                BlockPos floor = rail.east().south(3).above(2);
                for (BlockPos pos : BlockPos.betweenClosed(floor.offset(-1, 0, -1), floor.offset(1, 0, 1)))
                    place(level, pos, Blocks.WHITE_CONCRETE.defaultBlockState());
                Vec3 feet = Vec3.atBottomCenterOf(floor.above());
                Vec3 aim = target.subtract(feet.add(0, player.getEyeHeight(), 0));
                check(aim.length() < 4.25, "controls out of reach");
                float yaw = (float) Math.toDegrees(Math.atan2(-aim.x, aim.z));
                float pitch = (float) -Math.toDegrees(Math.atan2(aim.y, aim.horizontalDistance()));
                player.connection.teleport(feet.x, feet.y, feet.z, yaw, pitch);
                UUID id = (UUID) field(field(carriage, "train"), "id");
                LogUtils.getLogger().info("[C06] train={} rail={} controls={} platform={}", id, rail, controls, floor);
                return new Cab(entity.getId(), entity.getUUID(), id, controls, feet, target);
            }
        }
        return null;
    }

    @SuppressWarnings("unchecked")
    private static BlockPos findControls(Entity entity) throws ReflectiveOperationException {
        Map<BlockPos, StructureBlockInfo> blocks =
                (Map<BlockPos, StructureBlockInfo>) call(call(entity, "getContraption"), "getBlocks");
        Block controls = block("controls").getBlock();
        return blocks.entrySet().stream().filter(e -> e.getValue().state().is(controls)).map(Map.Entry::getKey)
                .findFirst().orElseThrow(() -> new IllegalStateException("C06 missing controls"));
    }

    private static Vec3 center(Entity entity, BlockPos pos) throws ReflectiveOperationException {
        return (Vec3) entity.getClass().getMethod("toGlobalVector", Vec3.class, float.class)
                .invoke(entity, Vec3.atCenterOf(pos), 1f);
    }

    private static void place(ServerLevel level, BlockPos pos, BlockState state) {
        level.setBlock(pos, state, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    private static BlockState block(String name) {
        return BuiltInRegistries.BLOCK.getOptional(new ResourceLocation("create", name)).orElseThrow().defaultBlockState();
    }

    private static BlockState with(BlockState state, String key, String value) {
        return set(state, state.getBlock().getStateDefinition().getProperty(key), value);
    }

    private static <T extends Comparable<T>> BlockState set(BlockState state, Property<T> key, String value) {
        return state.setValue(key, key.getValue(value).orElseThrow());
    }

    private static Object field(Object object, String name) throws ReflectiveOperationException {
        return object.getClass().getField(name).get(object);
    }

    private static Object call(Object object, String name) throws ReflectiveOperationException {
        return object.getClass().getMethod(name).invoke(object);
    }

    private static boolean close(double a, double b) {
        return Math.abs(a - b) < 1e-5;
    }

    private static void check(boolean ok, String message) {
        if (!ok) throw new IllegalStateException("C06 train: " + message);
    }
}
