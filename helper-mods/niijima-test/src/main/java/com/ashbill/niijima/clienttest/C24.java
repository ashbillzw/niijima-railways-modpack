package com.ashbill.niijima.clienttest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.NetherPortalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.io.IOException;
import java.lang.ref.Reference;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

/** Real station assembly and client walking in an isolated Create 0.5.1.j test world. */
final class C24 {
    private static final BlockPos GATE = new BlockPos(32, 205, 32);
    private static final BlockPos NETHER_GATE = new BlockPos(4, 103, 4);
    private static final BlockPos RAIL = GATE.east(22);
    private static final BlockPos STATION = RAIL.south(5);
    private static final BlockPos PARK = RAIL.south(8).above(2);
    private static final int SPACING = 12;

    private enum Phase { FRAME, RAILS, LINK, STATION, BUILD, ASSEMBLE, LEAVE, APPROACH,
        DOOR, POSITION, ALIGN, WALK, SETTLE, EXIT, RETURN }
    private enum Action { WAIT, PRESS, FINISHED }

    private static C24 active;
    private final Path run;
    private final UUID owner;
    private CompletableFuture<Action> pending;
    private boolean walking;
    private boolean released;
    private long lastClientTick = -1;

    // The integrated server thread owns the fixture and all samples below.
    private final JsonObject report = new JsonObject();
    private final JsonArray passes = new JsonArray();
    private Phase phase = Phase.FRAME;
    private long entered = -1;
    private long lastTick = -1;
    private Object train;
    private Object carriage;
    private BlockPos door;
    private BlockPos other;
    private BlockPos exit;
    private int pass;
    private Vec3 start;
    private Vec3 startDoor;
    private Vec3 normal;
    private double maxOffset;
    private double maxAdvance;
    private boolean leak;
    private boolean wholeLeak;

    private C24(Path run, UUID owner) {
        this.run = run;
        this.owner = owner;
        report.add("walks", passes);
    }

    static boolean tick(Minecraft mc, Path run) {
        if (active == null || !active.run.equals(run)) active = new C24(run, mc.player.getUUID());
        try {
            if (!active.advance(mc)) return false;
            active = null;
            return true;
        } catch (RuntimeException error) {
            active = null;
            throw error;
        }
    }

    private boolean advance(Minecraft mc) {
        if (walking && TestKeys.step(mc, "W", 820)) {
            walking = false;
            released = true;
        }
        if (pending != null) {
            if (!pending.isDone()) return false;
            Action action = pending.join();
            pending = null;
            if (action == Action.FINISHED) return true;
            if (action == Action.PRESS) {
                check(mc.screen == null && mc.getOverlay() == null, "HUD required for W");
                String image = "C24-" + pass + (split() ? "-split" : "-whole")
                        + (expectedOpen() ? "-open" : "-closed") + ".png";
                Screenshot.grab(run.toFile(), image, mc.getMainRenderTarget(),
                        message -> LogUtils.getLogger().info("[C24] {} {}", image, message.getString()));
                released = false;
                walking = true;
                TestKeys.step(mc, "W", 820);
            }
        }
        if (mc.level.getGameTime() == lastClientTick) return false;
        lastClientTick = mc.level.getGameTime();
        MinecraftServer server = mc.getSingleplayerServer();
        boolean finishedWalk = released;
        Vec3 client = mc.player.position();
        pending = server.submit(() -> {
            try {
                return sample(server, client, finishedWalk);
            } catch (Exception error) {
                report.addProperty("error", phase + ": " + error);
                save();
                LogUtils.getLogger().error("[C24] Error during {}", phase, error);
                throw new IllegalStateException("C24 " + phase + ": " + error, error);
            }
        });
        return false;
    }

    private Action sample(MinecraftServer server, Vec3 client, boolean finishedWalk) throws Exception {
        ServerLevel level = server.overworld();
        ServerLevel nether = server.getLevel(Level.NETHER);
        ServerPlayer player = server.getPlayerList().getPlayer(owner);
        check(!server.isPublished() && server.getPlayerCount() == 1 && player != null && player.level() == level
                && !player.isSpectator() && server.getWorldData().getLevelName().startsWith("niijima-test-"),
                "expected only the test player in a private overworld");
        check(nether != null, "missing Nether");
        long time = level.getGameTime();
        if (lastTick == time) return Action.WAIT;
        lastTick = time;
        if (entered < 0) entered = time;
        long age = time - entered;
        check(age <= 520, "fixture did not advance for 520 ticks");
        if (phase == Phase.FRAME || time % 40 == 0) {
            // Vanilla portal tickets expire automatically, including on timeout.
            nether.getChunkSource().addRegionTicket(TicketType.PORTAL, new ChunkPos(NETHER_GATE), 3, NETHER_GATE);
        }
        switch (phase) {
            case FRAME -> {
                check(!Files.exists(run.resolve("C24.json")), "fresh case required");
                for (BlockPos p : BlockPos.betweenClosed(PARK.offset(-1, 0, -1), PARK.offset(1, 0, 1)))
                    place(level, p, Blocks.STONE.defaultBlockState());
                park(player);
                frame(level, GATE);
                frame(nether, NETHER_GATE);
                for (BlockPos p : BlockPos.betweenClosed(NETHER_GATE.offset(-20, 0, -3), NETHER_GATE.offset(-1, 6, 3)))
                    place(nether, p, Blocks.AIR.defaultBlockState());
                next(Phase.RAILS);
            }
            case RAILS -> {
                if (age < 20) break;
                for (int i = 1; i <= 52; ++i) place(level, GATE.east(i), track());
                next(Phase.LINK);
            }
            case LINK -> {
                if (age < 10) break;
                Object portal = level.getBlockEntity(GATE.east());
                check(portal != null, "no Create portal track on overworld side");
                Object link = field(portal, "boundLocation");
                check(link != null && Level.NETHER.equals(call(link, "getFirst")), "Nether link missing");
                exit = (BlockPos) call(link, "getSecond");
                check(exit.getX() == NETHER_GATE.getX() - 1 && nether.getBlockEntity(exit) != null,
                        "unexpected portal exit " + exit);
                report.addProperty("netherTrack", exit.toShortString());
                for (int i = 1; i <= 18; ++i) place(nether, exit.west(i), track());
                next(Phase.STATION);
            }
            case STATION -> {
                if (age < 20) break;
                place(level, STATION, block("create:track_station"));
                Object target = field(level.getBlockEntity(STATION), "edgePoint");
                CompoundTag tag = new CompoundTag();
                tag.put("TargetTrack", NbtUtils.writeBlockPos(RAIL.subtract(STATION)));
                tag.putBoolean("TargetDirection", true);
                tag.putBoolean("Ortho", true);
                target.getClass().getMethod("read", CompoundTag.class, boolean.class).invoke(target, tag, false);
                next(Phase.BUILD);
            }
            case BUILD -> {
                Object station = level.getBlockEntity(STATION);
                if (age < 12 || call(station, "getStation") == null) break;
                check(call(station, "getAssemblyDirection") == Direction.EAST, "unexpected assembly direction");
                check((boolean) station.getClass().getMethod("enterAssemblyMode", ServerPlayer.class)
                        .invoke(station, player), "station rejected assembly mode");
                buildCar(level);
                next(Phase.ASSEMBLE);
            }
            case ASSEMBLE -> {
                if (age < 8) break;
                Object station = level.getBlockEntity(STATION);
                station.getClass().getMethod("assemble", UUID.class).invoke(station, owner);
                train = call(call(station, "getStation"), "getPresentTrain");
                check(train != null, "station failed to assemble a train");
                List<?> cars = (List<?>) field(train, "carriages");
                check(cars.size() == 1, "expected a single carriage");
                carriage = cars.get(0);
                check((int) field(carriage, "bogeySpacing") == SPACING, "missing rear bogey");
                report.addProperty("train", field(train, "id").toString());
                call(station, "exitAssemblyMode");
                next(Phase.LEAVE);
            }
            case LEAVE -> {
                if (age < 16) break;
                Entity entity = car(Level.OVERWORLD);
                if (entity == null) break;
                Object body = call(entity, "getContraption");
                Map<BlockPos, StructureBlockInfo> blocks = blocks(body);
                List<BlockPos> doors = blocks.entrySet().stream()
                        .filter(e -> e.getValue().state().is(block("create:train_door").getBlock())
                                && e.getValue().state().getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER)
                        .map(Map.Entry::getKey).toList();
                check(doors.size() == 2, "expected two lower door halves");
                check(contains(blocks, "ctl:htlb_block") && contains(blocks, "ctl:ilb_block"), "missing CTL lights");
                door = doors.get(0);
                other = doors.get(1);
                if (center(entity, door).x < center(entity, other).x) {
                    door = doors.get(1);
                    other = doors.get(0);
                }
                report.addProperty("door", door.toShortString());
                report.addProperty("other", other.toShortString());
                report.addProperty("blocks", blocks.size());
                call(train, "leaveStation");
                next(Phase.APPROACH);
            }
            case APPROACH -> {
                Entity entity = car(Level.OVERWORLD);
                check(entity != null, "lost overworld carriage");
                double x = center(entity, door).x;
                if (x > (split() ? GATE.getX() + 5.5 : RAIL.getX() + 6.5)) {
                    drive(0.15);
                    break;
                }
                drive(0);
                if (split() && car(Level.NETHER) == null) break;
                next(Phase.DOOR);
            }
            case DOOR -> {
                if (age < 14) break;
                Entity entity = car(Level.OVERWORLD);
                Object body = visibleBody(entity);
                if (open(body) != expectedOpen()) {
                    boolean handled = (boolean) entity.getClass().getMethod("handlePlayerInteraction",
                            Player.class, BlockPos.class, Direction.class, InteractionHand.class)
                            .invoke(entity, player, door, Direction.NORTH, InteractionHand.MAIN_HAND);
                    check(handled, "Create rejected door interaction");
                }
                next(Phase.POSITION);
            }
            case POSITION -> {
                if (age < 16) break;
                Entity entity = car(Level.OVERWORLD);
                check(open(visibleBody(entity)) == expectedOpen(), "door state did not settle");
                Vec3 local = Vec3.atBottomCenterOf(door);
                startDoor = center(entity, door);
                normal = global(entity, local.add(0, 0, 1)).subtract(startDoor).normalize();
                check(Math.abs(normal.z) > .999, "expected straight side door");
                start = startDoor.subtract(normal.scale(1.5));
                player.connection.teleport(start.x, start.y + .08, start.z, normal.z > 0 ? 0 : 180, 0);
                maxOffset = maxAdvance = 0;
                next(Phase.ALIGN);
            }
            case ALIGN -> {
                if (age < 10 || client.distanceTo(player.position()) > .12) break;
                check(player.position().distanceTo(start) < .18, "unstable initial player position");
                if (moving()) drive(.003);
                next(Phase.WALK);
                return Action.PRESS;
            }
            case WALK, SETTLE -> {
                Entity entity = car(Level.OVERWORLD);
                check(open(visibleBody(entity)) == expectedOpen(), "door changed during walk");
                Vec3 now = center(entity, door);
                Vec3 relative = player.position().subtract(now);
                maxOffset = Math.max(maxOffset, Math.abs(relative.x));
                maxAdvance = Math.max(maxAdvance, relative.dot(normal) + 1.5);
                check(Math.abs(relative.y) < .35, "player left the test deck");
                if (phase == Phase.WALK) {
                    if (finishedWalk) {
                        drive(0);
                        next(Phase.SETTLE);
                    } else if (moving()) drive(.003);
                    break;
                }
                if (age < 8 || client.distanceTo(player.position()) > .15) break;
                double movement = Math.abs(now.x - startDoor.x);
                double advance = relative.dot(normal) + 1.5;
                boolean passedThrough = advance >= 2;
                JsonObject sample = new JsonObject();
                sample.addProperty("split", split());
                sample.addProperty("moving", moving());
                sample.addProperty("open", expectedOpen());
                sample.addProperty("overworldVisible", door.toShortString());
                if (split()) sample.addProperty("netherVisible", other.toShortString());
                sample.addProperty("playerWidth", player.getBbWidth());
                sample.addProperty("doorX", now.x);
                sample.addProperty("travelX", movement);
                sample.addProperty("maxOffsetX", maxOffset);
                sample.addProperty("maxAdvance", maxAdvance);
                sample.addProperty("serverAdvance", advance);
                sample.addProperty("clientAdvance", client.subtract(now).dot(normal) + 1.5);
                passes.add(sample);
                save();
                LogUtils.getLogger().info("[C24] walk {}", sample);
                check(maxOffset <= .19, "off-centre walk");
                check(moving() ? movement > .005 : movement <= .005, "unexpected train movement");
                if (expectedOpen()) check(passedThrough, "open-door control blocked");
                else if (passedThrough && split()) leak = true;
                else if (passedThrough) wholeLeak = true;
                else check(advance >= .15 && maxAdvance <= 1.25, "closed-door control inconclusive");
                park(player);
                pass++;
                next(pass == 4 ? Phase.APPROACH : pass == 7 ? Phase.EXIT : Phase.DOOR);
            }
            case EXIT -> {
                if (car(Level.OVERWORLD) != null || car(Level.NETHER) == null) {
                    drive(.14);
                    break;
                }
                drive(0);
                report.addProperty("crossed", true);
                next(Phase.RETURN);
            }
            case RETURN -> {
                if (age < 12) break;
                if (car(Level.NETHER) != null || car(Level.OVERWORLD) == null) {
                    drive(-.14);
                    break;
                }
                drive(0);
                report.addProperty("returned", true);
                report.addProperty("splitClosedLeak", leak);
                report.addProperty("wholeClosedLeak", wholeLeak);
                save();
                check(!wholeLeak, "player crossed a visible closed door with the whole train in the overworld");
                check(!leak, "player crossed a visible closed door while the train straddled the portal");
                return Action.FINISHED;
            }
        }
        return Action.WAIT;
    }

    private void next(Phase value) {
        phase = value;
        entered = lastTick;
        LogUtils.getLogger().info("[C24] tick={} phase={} pass={}", lastTick, phase, pass);
    }

    private void save() {
        report.addProperty("phase", phase.name());
        try {
            Files.writeString(run.resolve("C24.json"), report.toString());
        } catch (IOException exception) {
            throw new IllegalStateException("Cannot save C24 samples", exception);
        }
    }

    private boolean split() {
        return pass >= 4;
    }

    private boolean moving() {
        return pass >= 2;
    }

    private boolean expectedOpen() {
        return pass == 1 || pass == 3 || pass == 5;
    }

    private static void park(ServerPlayer player) {
        player.getAbilities().flying = false;
        player.onUpdateAbilities();
        player.connection.teleport(PARK.getX() + .5, PARK.getY() + 1, PARK.getZ() + .5, 180, 0);
    }

    private static void frame(ServerLevel level, BlockPos base) {
        BlockState portal = Blocks.NETHER_PORTAL.defaultBlockState().setValue(NetherPortalBlock.AXIS, Direction.Axis.Z);
        for (int dz = -3; dz <= 3; dz++) {
            for (int dy = -1; dy <= 6; dy++) {
                boolean border = Math.abs(dz) == 3 || dy == -1 || dy == 6;
                place(level, base.offset(0, dy, dz), border ? Blocks.OBSIDIAN.defaultBlockState() : portal);
            }
        }
    }

    private static void buildCar(ServerLevel level) throws ReflectiveOperationException {
        BlockPos first = RAIL.east().above();
        BlockState bogey = with(block("create:small_bogey"), "axis", "x");
        place(level, first, bogey);
        place(level, first.east(SPACING), bogey);
        for (BlockPos p : BlockPos.betweenClosed(first.offset(0, 1, -3), first.offset(SPACING, 1, 3)))
            place(level, p, Blocks.OAK_PLANKS.defaultBlockState());
        place(level, first.above(2), with(block("create:controls"), "facing", "east"));
        place(level, first.east(SPACING).above(2), with(block("create:controls"), "facing", "west"));
        place(level, first.above(3), block("ctl:htlb_block"));
        place(level, first.east(SPACING).above(3), block("ctl:ilb_block"));
        BlockState lower = with(with(with(block("create:train_door"), "facing", "south"),
                "visible", "true"), "half", "lower").setValue(DoorBlock.OPEN, false);
        for (int dx : new int[]{2, SPACING - 2}) {
            BlockPos pos = first.offset(dx, 2, 0);
            place(level, pos, lower);
            place(level, pos.above(), lower.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER));
        }
        // Let Create's station assemble the blocks and initialize its own mounted storage.
        Class<?> type = Class.forName("com.simibubi.create.content.contraptions.glue.SuperGlueEntity");
        AABB box = (AABB) type.getMethod("span", BlockPos.class, BlockPos.class)
                .invoke(null, first.north(3), first.offset(SPACING, 3, 3));
        Entity glue = (Entity) type.getConstructor(Level.class, AABB.class).newInstance(level, box);
        check(level.addFreshEntity(glue), "failed to place glue");
    }

    private static void place(ServerLevel level, BlockPos pos, BlockState state) {
        level.setBlock(pos, state, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    private static BlockState track() {
        return with(block("create:track"), "shape", "xo");
    }

    private static BlockState block(String name) {
        return BuiltInRegistries.BLOCK.getOptional(new ResourceLocation(name)).orElseThrow(
                () -> new IllegalStateException("C24 missing " + name)).defaultBlockState();
    }

    private static <T extends Comparable<T>> BlockState set(BlockState state, Property<T> property, String value) {
        return state.setValue(property, property.getValue(value).orElseThrow());
    }

    private static BlockState with(BlockState state, String key, String value) {
        return set(state, state.getBlock().getStateDefinition().getProperty(key), value);
    }

    private static boolean contains(Map<BlockPos, StructureBlockInfo> blocks, String name) {
        Block type = block(name).getBlock();
        return blocks.values().stream().anyMatch(info -> info.state().is(type));
    }

    // Reflect only unremapped Create API names. ForgeGradle remaps the Minecraft calls.
    private static Object field(Object object, String name) throws ReflectiveOperationException {
        return object.getClass().getField(name).get(object);
    }

    private static Object call(Object object, String name) throws ReflectiveOperationException {
        return object.getClass().getMethod(name).invoke(object);
    }

    @SuppressWarnings("unchecked")
    private static Map<BlockPos, StructureBlockInfo> blocks(Object body) throws ReflectiveOperationException {
        return (Map<BlockPos, StructureBlockInfo>) call(body, "getBlocks");
    }

    private static Vec3 global(Entity entity, Vec3 local) throws ReflectiveOperationException {
        return (Vec3) entity.getClass().getMethod("toGlobalVector", Vec3.class, float.class).invoke(entity, local, 1f);
    }

    private static Vec3 center(Entity entity, BlockPos pos) throws ReflectiveOperationException {
        return global(entity, Vec3.atBottomCenterOf(pos));
    }

    private Entity car(net.minecraft.resources.ResourceKey<Level> dimension) throws ReflectiveOperationException {
        // getDimensional() would create a missing record and invalidate this cross-dimension check.
        Object side = carriage.getClass().getMethod("getDimensionalIfPresent", net.minecraft.resources.ResourceKey.class)
                .invoke(carriage, dimension);
        if (side == null) return null;
        Reference<?> ref = (Reference<?>) field(side, "entity");
        Entity entity = ref == null ? null : (Entity) ref.get();
        return entity == null || entity.isRemoved() ? null : entity;
    }

    private static boolean hidden(Object body, BlockPos pos) throws ReflectiveOperationException {
        return (boolean) body.getClass().getMethod("isHiddenInPortal", BlockPos.class).invoke(body, pos);
    }

    private Object visibleBody(Entity entity) throws ReflectiveOperationException {
        check(entity != null, "missing overworld entity");
        Object body = call(entity, "getContraption");
        check((boolean) call(body, "notInPortal") != split() && !hidden(body, door), "door not on visible side");
        if (split()) {
            Entity opposite = car(Level.NETHER);
            check(opposite != null, "missing Nether half");
            Object far = call(opposite, "getContraption");
            check(!(boolean) call(far, "notInPortal") && hidden(body, other) && !hidden(far, other) && hidden(far, door),
                    "expected one visible door on each side of the portal");
        }
        return body;
    }

    private boolean open(Object body) throws ReflectiveOperationException {
        Map<BlockPos, StructureBlockInfo> blocks = blocks(body);
        boolean open = blocks.get(door).state().getValue(DoorBlock.OPEN);
        check(open == blocks.get(door.above()).state().getValue(DoorBlock.OPEN), "door halves disagree");
        return open;
    }

    private void drive(double speed) throws ReflectiveOperationException {
        check(!(boolean) field(train, "derailed"), "train derailed");
        train.getClass().getField("manualTick").setBoolean(train, true);
        train.getClass().getField("speed").setDouble(train, speed);
    }

    private static void check(boolean ok, String message) {
        if (!ok) throw new IllegalStateException("C24 " + message);
    }
}
