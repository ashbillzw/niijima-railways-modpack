package com.ashbill.niijima.clienttest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.lang.reflect.Method;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/** Diagnostic snapshots only. C24 still decides pass/fail by walking through the actual door. */
final class C24Shapes {
    private C24Shapes() {}

    static JsonObject inspect(Level level, Object carriage, BlockPos door) {
        JsonObject out = new JsonObject();
        try {
            Class<?> type = carriage.getClass();
            Map<?, ?> blocks = (Map<?, ?>) type.getMethod("getBlocks").invoke(carriage);
            BlockGetter world = (BlockGetter) type.getMethod("getContraptionWorld").invoke(carriage);
            Method hidden = type.getMethod("isHiddenInPortal", BlockPos.class);
            Optional<?> simplified = (Optional<?>) type.getMethod("getSimplifiedEntityColliders").invoke(carriage);
            out.addProperty("simplifiedAvailable", simplified.isPresent());
            out.addProperty("side", level.isClientSide ? "client" : "server");
            out.add("lower", half(level, world, blocks, hidden, carriage, door));
            out.add("upper", half(level, world, blocks, hidden, carriage, door.above()));

            // Probe the actual fallback (including portal filtering and any applied mixins).
            // These shapes are already in carriage coordinates, unlike a BlockState's local boxes.
            if (simplified.isEmpty()) {
                String pkg = "com.simibubi.create.content.contraptions.";
                Method query = Class.forName(pkg + "ContraptionCollider").getDeclaredMethod(
                        "getPotentiallyCollidedShapes", Level.class, Class.forName(pkg + "Contraption"), AABB.class);
                query.setAccessible(true);
                List<?> nearby = (List<?>) query.invoke(null, level, carriage, new AABB(door).expandTowards(0, 1, 0));
                for (BlockPos pos : List.of(door, door.above())) {
                    BlockState state = ((StructureBlockInfo) blocks.get(pos)).state();
                    AABB path = path(state).move(pos);
                    boolean hit = nearby.stream().map(VoxelShape.class::cast)
                            .flatMap(shape -> shape.toAabbs().stream()).anyMatch(path::intersects);
                    out.getAsJsonObject(pos.equals(door) ? "lower" : "upper").addProperty("queryBlocksPath", hit);
                }
            }
        } catch (ReflectiveOperationException | RuntimeException | LinkageError failure) {
            out.addProperty("diagnosticError", failure.toString());
        }
        return out;
    }

    private static JsonObject half(Level level, BlockGetter world, Map<?, ?> blocks, Method hidden,
                                   Object carriage, BlockPos pos) throws ReflectiveOperationException {
        StructureBlockInfo info = (StructureBlockInfo) blocks.get(pos);
        BlockState state = info.state();
        JsonObject row = new JsonObject();
        row.addProperty("local", pos.toShortString());
        row.addProperty("stored", info.pos().toShortString());
        row.addProperty("clipped", (boolean) hidden.invoke(carriage, pos));
        row.addProperty("open", state.getValue(DoorBlock.OPEN));
        if (state.getBlock().getStateDefinition().getProperty("visible") instanceof BooleanProperty visible)
            row.addProperty("visible", state.getValue(visible));
        AABB path = path(state);
        row.add("level", describe(state.getCollisionShape(level, pos), path));
        row.add("contraptionWorldTwoArgs", describe(state.getCollisionShape(world, pos), path));
        // Match TrainResync's whole-car rebuild, including the explicit collision context.
        row.add("contraptionWorld", describe(state.getCollisionShape(world, pos, CollisionContext.empty()), path));
        return row;
    }

    // Sweep a 0.6-block player through the whole depth. A closed door sits at the edge of the cell.
    private static AABB path(BlockState state) {
        return state.getValue(DoorBlock.FACING).getAxis() == Direction.Axis.Z
                ? new AABB(.2, .05, 0, .8, .75, 1)
                : new AABB(0, .05, .2, 1, .75, .8);
    }

    private static JsonObject describe(VoxelShape shape, AABB path) {
        JsonObject result = new JsonObject();
        JsonArray boxes = new JsonArray();
        boolean hit = false;
        for (AABB box : shape.toAabbs()) {
            JsonArray bounds = new JsonArray();
            for (double v : new double[]{box.minX, box.minY, box.minZ, box.maxX, box.maxY, box.maxZ}) bounds.add(v);
            boxes.add(bounds);
            hit |= box.intersects(path);
        }
        result.addProperty("blocksPath", hit);
        result.add("boxes", boxes);
        return result;
    }
}
