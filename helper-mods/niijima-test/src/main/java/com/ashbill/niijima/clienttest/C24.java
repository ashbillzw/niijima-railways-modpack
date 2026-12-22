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
import net.minecraft.resources.ResourceKey;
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
    private static final BlockPos NETHER_PARK = NETHER_GATE.west(2).south(8).above(2);
    private static final int SPACING = 12;
    // Passes 0–1 stationary, 2–3 rolling, 4–6 split in the overworld, 7–9 split in the Nether.
    private static final int FIRST_SPLIT = 4;
    private static final int FIRST_NETHER = 7;
    private static final int WALK_COUNT = 10;

    private enum Phase { FRAME, RAILS, LINK, STATION, BUILD, ASSEMBLE, LEAVE, APPROACH,
        DOOR, POSITION, ALIGN, WALK, SETTLE, TRANSFER, EXIT, RETURN }
    private enum Action { WAIT, PRESS, FINISHED }

    // Only the render thread touches ClientDoor. The server receives values, never a client entity or world.
    private record ClientDoor(Object body, Vec3 center) {}
    private record ClientView(ResourceKey<Level> dimension, Vec3 feet, boolean ready, Vec3 doorCenter,
                              JsonObject startShapes, JsonObject clippedStartShapes) {
        boolean aligned(ServerPlayer player, double tolerance) {
            return ready && dimension.equals(player.level().dimension()) && feet.distanceTo(player.position()) <= tolerance;
        }
    }

    private static C24 active;
    private final Path run;
    private final UUID owner;
    private CompletableFuture<Action> pending;
    private boolean walking;
    private boolean released;
    private long lastClientTick = -1;
    private JsonObject clientStartShapes;
    private JsonObject clientClippedStartShapes;

    // The integrated server thread owns the fixture and all samples below.
    private final JsonObject report = new JsonObject();
    private final JsonArray passes = new JsonArray();
    private Phase phase = Phase.FRAME;
    private long entered = -1;
    private long lastTick = -1;
    private long renewTicketsAt;
    private Object train;
    private Object carriage;
    private int trackedId;
    private UUID trackedUuid;
    private BlockPos door;
    private BlockPos other;
    private BlockPos exit;
    private int pass;
    private Vec3 start;
    private Vec3 startDoor;
    private Vec3 normal;
    private double maxOffset;
    private double maxClientOffset;
    private double maxAdvance;
    private double maxClientAdvance;
    private boolean overworldLeak;
    private boolean netherLeak;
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
                ClientDoor observed = clientDoor(mc);
                check(observed != null, "lost the selected client door before pressing W");
                clientStartShapes = C24Shapes.inspect(mc.level, observed.body(), selectedDoor());
                clientClippedStartShapes = split() ? C24Shapes.inspect(mc.level, observed.body(), oppositeDoor()) : null;
                String image = "C24-" + pass + (split() ? "-split" : "-whole") + (netherWalk() ? "-nether" : "")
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
        ClientView client = clientView(mc);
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

    // The previous server task has joined before this reads the selected entity and pass.
    private ClientView clientView(Minecraft mc) {
        boolean ready = mc.screen == null && mc.getOverlay() == null && mc.player.level() == mc.level
                && owner.equals(mc.player.getUUID());
        boolean tracking = phase == Phase.POSITION || phase == Phase.ALIGN || phase == Phase.WALK || phase == Phase.SETTLE;
        ClientDoor observed = ready && tracking ? clientDoor(mc) : null;
        return new ClientView(mc.level.dimension(), mc.player.position(), ready,
                observed == null ? null : observed.center(), clientStartShapes, clientClippedStartShapes);
    }

    private ClientDoor clientDoor(Minecraft mc) {
        Entity entity = mc.level.getEntity(trackedId);
        if (entity == null || entity.isRemoved() || !trackedUuid.equals(entity.getUUID())) return null;
        try {
            Object body = call(entity, "getContraption");
            if (body == null || !visiblePair(body, selectedDoor(), oppositeDoor())) return null;
            // Door halves can arrive in separate packets. Wait for both before moving onto the deck.
            if (!Boolean.valueOf(expectedOpen()).equals(doorState(body))) return null;
            return new ClientDoor(body, center(entity, selectedDoor()));
        } catch (ReflectiveOperationException error) {
            throw new IllegalStateException("C24 cannot read client carriage", error);
        }
    }

    private Action sample(MinecraftServer server, ClientView client, boolean finishedWalk) throws Exception {
        ServerLevel level = server.overworld();
        ServerLevel nether = server.getLevel(Level.NETHER);
        ServerPlayer player = server.getPlayerList().getPlayer(owner);
        check(!server.isPublished() && server.getPlayerCount() == 1 && player != null
                && !player.isSpectator() && server.getWorldData().getLevelName().startsWith("niijima-test-"),
                "expected only the test player in a private world");
        check(nether != null, "missing Nether");
        ServerLevel side = netherWalk() ? nether : level;
        check(player.level() == side, "unexpected server dimension");
        check(phase == Phase.TRANSFER || client.dimension().equals(side.dimension()), "unexpected client dimension");
        long time = level.getGameTime();
        if (lastTick == time) return Action.WAIT;
        lastTick = time;
        if (entered < 0) entered = time;
        long age = time - entered;
        if (age > 520) throw new IllegalStateException("C24 stalled on pass " + pass
                + " for 520 ticks, server=" + side.dimension().location() + ", client=" + client.dimension().location()
                + ", ready=" + client.ready() + ", client door=" + client.doorCenter());
        if (time >= renewTicketsAt) {
            // Keep both halves ticking while the only player changes dimensions. No forced chunks persist.
            level.getChunkSource().addRegionTicket(TicketType.PORTAL, new ChunkPos(GATE), 3, GATE);
            nether.getChunkSource().addRegionTicket(TicketType.PORTAL, new ChunkPos(NETHER_GATE), 3, NETHER_GATE);
            renewTicketsAt = time + 40;
        }
        switch (phase) {
            case FRAME -> {
                check(!Files.exists(run.resolve("C24.json")), "fresh case required");
                platform(level, PARK);
                platform(nether, NETHER_PARK);
                park(player, level);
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
                Entity entity = car(side.dimension());
                Object body = visibleBody(entity);
                trackedId = entity.getId();
                trackedUuid = entity.getUUID();
                if (open(body) != expectedOpen()) {
                    boolean handled = (boolean) entity.getClass().getMethod("handlePlayerInteraction",
                            Player.class, BlockPos.class, Direction.class, InteractionHand.class)
                            .invoke(entity, player, selectedDoor(), Direction.NORTH, InteractionHand.MAIN_HAND);
                    check(handled, "Create rejected door interaction");
                }
                next(Phase.POSITION);
            }
            case POSITION -> {
                if (age < 16) break;
                Entity entity = car(side.dimension());
                check(open(visibleBody(entity)) == expectedOpen(), "door state did not settle");
                Vec3 local = Vec3.atBottomCenterOf(selectedDoor());
                startDoor = center(entity, selectedDoor());
                // Do not place the player on a deck that the new client level hasn't received yet.
                if (client.doorCenter() == null || client.doorCenter().distanceTo(startDoor) > .15) break;
                normal = global(entity, local.add(0, 0, 1)).subtract(startDoor).normalize();
                check(Math.abs(normal.z) > .999, "expected straight side door");
                start = startDoor.subtract(normal.scale(1.5));
                player.connection.teleport(start.x, start.y + .08, start.z, normal.z > 0 ? 0 : 180, 0);
                maxOffset = maxClientOffset = maxAdvance = maxClientAdvance = 0;
                next(Phase.ALIGN);
            }
            case ALIGN -> {
                if (age < 10 || !client.aligned(player, .12) || client.doorCenter() == null
                        || client.doorCenter().distanceTo(startDoor) > .15) break;
                check(player.position().distanceTo(start) < .18, "unstable initial player position");
                if (moving()) drive(.003);
                next(Phase.WALK);
                return Action.PRESS;
            }
            case WALK, SETTLE -> {
                Entity entity = car(side.dimension());
                Object body = visibleBody(entity);
                boolean isOpen = open(body);
                check(isOpen == expectedOpen(), "door changed during walk");
                Vec3 now = center(entity, selectedDoor());
                check(client.doorCenter() != null && client.doorCenter().distanceTo(now) <= .15,
                        "client and server disagree about the visible door");
                Vec3 relative = player.position().subtract(now);
                Vec3 clientRelative = client.feet().subtract(client.doorCenter());
                maxOffset = Math.max(maxOffset, Math.abs(relative.x));
                maxClientOffset = Math.max(maxClientOffset, Math.abs(clientRelative.x));
                maxAdvance = Math.max(maxAdvance, relative.dot(normal) + 1.5);
                maxClientAdvance = Math.max(maxClientAdvance, clientRelative.dot(normal) + 1.5);
                check(Math.abs(relative.y) < .35 && Math.abs(clientRelative.y) < .35, "player left the test deck");
                if (phase == Phase.WALK) {
                    if (finishedWalk) {
                        drive(0);
                        next(Phase.SETTLE);
                    } else if (moving()) drive(.003);
                    break;
                }
                if (age < 8 || !client.aligned(player, .15)) break;
                recordWalk(side, player, body, now, isOpen, client);
                pass++;
                ServerLevel target = netherWalk() ? nether : level;
                park(player, target);
                if (target != side) next(Phase.TRANSFER);
                else next(pass == FIRST_SPLIT ? Phase.APPROACH : Phase.DOOR);
            }
            case TRANSFER -> {
                // Keep the train straddling the portal until both ends acknowledge the player's new level.
                drive(0);
                BlockPos platform = netherWalk() ? NETHER_PARK : PARK;
                if (age < 10 || !client.aligned(player, .12)) break;
                check(player.position().distanceTo(Vec3.atBottomCenterOf(platform.above())) < .18,
                        "player missed the transfer platform");
                visibleBody(car(side.dimension()));
                report.addProperty(netherWalk() ? "playerEnteredNether" : "playerReturned", true);
                save();
                next(netherWalk() ? Phase.DOOR : Phase.EXIT);
            }
            case EXIT -> {
                if (car(Level.OVERWORLD) != null || !wholeAt(Level.NETHER)) {
                    drive(.14);
                    break;
                }
                drive(0);
                report.addProperty("crossed", true);
                next(Phase.RETURN);
            }
            case RETURN -> {
                if (age < 12) break;
                if (car(Level.NETHER) != null || !wholeAt(Level.OVERWORLD)) {
                    drive(-.14);
                    break;
                }
                drive(0);
                report.addProperty("returned", true);
                save();
                check(!wholeLeak, "player crossed a visible closed door with the whole train in the overworld");
                check(!overworldLeak && !netherLeak, "player crossed a visible closed door while the train straddled the portal");
                return Action.FINISHED;
            }
        }
        return Action.WAIT;
    }

    private void recordWalk(ServerLevel side, ServerPlayer player, Object body, Vec3 now, boolean isOpen, ClientView client) {
        double movement = Math.abs(now.x - startDoor.x);
        double advance = player.position().subtract(now).dot(normal) + 1.5;
        double clientAdvance = client.feet().subtract(client.doorCenter()).dot(normal) + 1.5;
        JsonObject sample = new JsonObject();
        sample.addProperty("pass", pass);
        sample.addProperty("dimension", side.dimension().location().toString());
        sample.addProperty("clientDimension", client.dimension().location().toString());
        sample.addProperty("selectedDoor", selectedDoor().toShortString());
        if (split()) sample.addProperty("clippedDoor", oppositeDoor().toShortString());
        sample.addProperty("split", split());
        sample.addProperty("moving", moving());
        sample.addProperty("open", isOpen);
        sample.addProperty("overworldVisible", door.toShortString());
        if (split()) sample.addProperty("netherVisible", other.toShortString());
        sample.addProperty("playerWidth", player.getBbWidth());
        sample.addProperty("doorX", now.x);
        sample.addProperty("travelX", movement);
        sample.addProperty("maxOffsetX", maxOffset);
        sample.addProperty("maxClientOffsetX", maxClientOffset);
        sample.addProperty("playerSyncError", client.feet().distanceTo(player.position()));
        sample.addProperty("doorSyncError", client.doorCenter().distanceTo(now));
        sample.addProperty("maxAdvance", maxAdvance);
        sample.addProperty("maxClientAdvance", maxClientAdvance);
        sample.addProperty("serverAdvance", advance);
        sample.addProperty("clientAdvance", clientAdvance);
        sample.add("clientDoorShapesAtStart", client.startShapes());
        sample.add("doorShapes", C24Shapes.inspect(side, body, selectedDoor()));
        if (split()) {
            sample.add("clientClippedDoorShapesAtStart", client.clippedStartShapes());
            sample.add("clippedDoorShapes", C24Shapes.inspect(side, body, oppositeDoor()));
        }
        passes.add(sample);
        LogUtils.getLogger().info("[C24] walk {}", sample);

        boolean passedThrough = advance >= 2;
        check(maxOffset <= .19 && maxClientOffset <= .19, "off-centre walk");
        check((clientAdvance >= 2) == passedThrough, "client and server disagree about passage");
        check(moving() ? movement > .005 : movement <= .005, "unexpected train movement");
        if (isOpen) check(passedThrough, "open-door control blocked");
        else if (passedThrough) {
            if (!split()) wholeLeak = true;
            else if (netherWalk()) netherLeak = true;
            else overworldLeak = true;
        } else {
            check(advance >= .15 && clientAdvance >= .15 && maxAdvance <= 1.25 && maxClientAdvance <= 1.25,
                    "closed-door control inconclusive");
        }
        // Do not publish a negative result for a side until all of its controls have completed.
        if (pass + 1 == FIRST_SPLIT) report.addProperty("wholeClosedLeak", wholeLeak);
        if (pass + 1 == FIRST_NETHER) report.addProperty("overworldSplitClosedLeak", overworldLeak);
        if (pass + 1 == WALK_COUNT) {
            report.addProperty("netherSplitClosedLeak", netherLeak);
            report.addProperty("splitClosedLeak", overworldLeak || netherLeak);
        }
        save();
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
        return pass >= FIRST_SPLIT;
    }

    private boolean moving() {
        return pass >= 2;
    }

    private boolean netherWalk() {
        return pass >= FIRST_NETHER && pass < WALK_COUNT;
    }

    private BlockPos selectedDoor() {
        return netherWalk() ? other : door;
    }

    private BlockPos oppositeDoor() {
        return netherWalk() ? door : other;
    }

    private boolean expectedOpen() {
        return pass == 1 || pass == 3 || pass == FIRST_SPLIT + 1 || pass == FIRST_NETHER + 1;
    }

    private static void platform(ServerLevel level, BlockPos floor) {
        for (BlockPos p : BlockPos.betweenClosed(floor.offset(-1, 0, -1), floor.offset(1, 3, 1)))
            place(level, p, (p.getY() == floor.getY() ? Blocks.STONE : Blocks.AIR).defaultBlockState());
    }

    private static void park(ServerPlayer player, ServerLevel level) {
        BlockPos floor = level.dimension().equals(Level.NETHER) ? NETHER_PARK : PARK;
        Vec3 feet = Vec3.atBottomCenterOf(floor.above());
        player.getAbilities().flying = false;
        player.onUpdateAbilities();
        if (player.level() == level) player.connection.teleport(feet.x, feet.y, feet.z, 180, 0);
        else player.teleportTo(level, feet.x, feet.y, feet.z, 180, 0);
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

    private Entity car(ResourceKey<Level> dimension) throws ReflectiveOperationException {
        // getDimensional() would create a missing record and invalidate this cross-dimension check.
        Object side = carriage.getClass().getMethod("getDimensionalIfPresent", ResourceKey.class)
                .invoke(carriage, dimension);
        if (side == null) return null;
        Reference<?> ref = (Reference<?>) field(side, "entity");
        Entity entity = ref == null ? null : (Entity) ref.get();
        if (entity == null || entity.isRemoved()) return null;
        check(entity.level().dimension().equals(dimension), "unexpected carriage dimension");
        return entity;
    }

    private static boolean hidden(Object body, BlockPos pos) throws ReflectiveOperationException {
        return (boolean) body.getClass().getMethod("isHiddenInPortal", BlockPos.class).invoke(body, pos);
    }

    private boolean wholeAt(ResourceKey<Level> dimension) throws ReflectiveOperationException {
        Entity entity = car(dimension);
        return entity != null && (boolean) call(call(entity, "getContraption"), "notInPortal");
    }

    private boolean visiblePair(Object body, BlockPos visible, BlockPos opposite) throws ReflectiveOperationException {
        return (boolean) call(body, "notInPortal") != split()
                && !hidden(body, visible) && !hidden(body, visible.above())
                && hidden(body, opposite) == split() && hidden(body, opposite.above()) == split();
    }

    private Object visibleBody(Entity entity) throws ReflectiveOperationException {
        check(entity != null, "missing carriage on the player's side");
        Object body = call(entity, "getContraption");
        check(visiblePair(body, selectedDoor(), oppositeDoor()), "unexpected door visibility on player's side");
        if (split()) {
            Entity opposite = car(netherWalk() ? Level.OVERWORLD : Level.NETHER);
            check(opposite != null, "missing carriage in the opposite dimension");
            Object far = call(opposite, "getContraption");
            check(visiblePair(far, oppositeDoor(), selectedDoor()), "expected complementary portal cutoffs");
        }
        return body;
    }

    private Boolean doorState(Object body) throws ReflectiveOperationException {
        Map<BlockPos, StructureBlockInfo> blocks = blocks(body);
        BlockPos target = selectedDoor();
        StructureBlockInfo lower = blocks.get(target);
        StructureBlockInfo upper = blocks.get(target.above());
        if (lower == null || upper == null) return null;
        boolean open = lower.state().getValue(DoorBlock.OPEN);
        return open == upper.state().getValue(DoorBlock.OPEN) ? open : null;
    }

    private boolean open(Object body) throws ReflectiveOperationException {
        Boolean state = doorState(body);
        check(state != null, "door halves missing or disagree");
        return state;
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
