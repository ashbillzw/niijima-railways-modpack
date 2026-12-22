package com.ashbill.niijima.clienttest;

import com.google.gson.JsonObject;
import com.mojang.serialization.JsonOps;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

/** Fixtures and one-notch scroll expectations for Maid Storage Manager 1.15.6. */
final class C06Items {
    private static final String MOD = "maid_storage_manager:";
    private static final String STORAGE = MOD + "storage_define_bauble";
    private static final String LOGISTICS = MOD + "logistics_guide";
    private static final String GUIDE = MOD + "craft_guide";
    private static final String PAD = MOD + "progress_pad";
    private static final Map<String, List<String>> CYCLES = Map.of(
            "mode", List.of("APPEND", "REMOVE", "REPLACE", "REPLACE_SPEC"),
            "selecting", List.of("Viewing", "Style", "Merge"),
            "viewing", List.of("WORKING", "DONE", "WAITING"),
            "style", List.of("NORMAL", "SMALL"),
            "merge", List.of("NONE", "OVERFLOW_ONLY", "ALWAYS"));

    private C06Items() {}

    static ItemStack guide() {
        ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.getOptional(new ResourceLocation(GUIDE)).orElseThrow());
        String base = "studio.fantasyit.maid_storage_manager.";
        try {
            // The mod creates both insert and extract steps. Scrolling never uses the target block.
            Class<?> factory = Class.forName(base + "integration.kubejs.helper.CraftGuideOperator");
            Object data = factory.getMethod("simpleCommonItemHandlerIO", BlockPos.class, ItemStack[].class, ItemStack[].class)
                    .invoke(factory.getField("INSTANCE").get(null), BlockPos.ZERO,
                            new ItemStack[]{new ItemStack(Items.COBBLESTONE)}, new ItemStack[]{new ItemStack(Items.STONE)});
            Class<?> type = data.getClass();
            type.getMethod("saveToItemStack", ItemStack.class).invoke(data, stack);
            Object saved = type.getMethod("fromItemStack", ItemStack.class).invoke(null, stack);
            if (!(boolean) type.getMethod("available").invoke(saved)
                    || ((List<?>) type.getMethod("getSteps").invoke(saved)).size() < 2)
                throw new IllegalStateException("C06 requires a usable multi-step craft guide");
            Class.forName(base + "craft.data.CraftGuideRenderData")
                    .getMethod("recalculateItemStack", ItemStack.class).invoke(null, stack);
            return stack;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("C06 could not prepare the craft guide", e);
        }
    }

    static ItemStack logistics() {
        ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.getOptional(new ResourceLocation(LOGISTICS)).orElseThrow());
        stack.getOrCreateTag().putInt("selecting", 0);
        return stack;
    }

    static JsonObject state(ItemStack stack) {
        String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        JsonObject result = new JsonObject();
        result.addProperty("id", id);
        CompoundTag tag = stack.getTag();
        if (tag == null) tag = new CompoundTag();
        // Some mod getters write defaults to the live stack. Resolve them only in the snapshot.
        switch (id) {
            case STORAGE -> {
                result.addProperty("mode", tag.contains("mode") ? tag.getString("mode") : "APPEND");
                copyTags(result, tag, "storages");
            }
            case LOGISTICS -> {
                result.addProperty("selecting", tag.getInt("selecting"));
                result.addProperty("single_mode", tag.getBoolean("single_mode"));
                copyTags(result, tag, "input", "output", "item");
            }
            case GUIDE -> {
                result.addProperty("selecting", tag.getInt("selecting"));
                result.addProperty("special", tag.getInt("special"));
                // renderData is rebuilt when scrolling. Compare the source recipe and its bindings.
                copyTags(result, tag, "steps", "type", "mergeable", "no_occupy");
            }
            case PAD -> {
                result.addProperty("selecting", tag.contains("selecting") ? tag.getString("selecting") : "Viewing");
                result.addProperty("viewing", tag.contains("viewing") ? tag.getString("viewing") : "WORKING");
                result.addProperty("style", tag.contains("style") ? tag.getString("style") : "NORMAL");
                result.addProperty("merge", tag.contains("merge") ? tag.getString("merge") : "OVERFLOW_ONLY");
                copyTags(result, tag, "binding_uuid");
            }
        }
        return result;
    }

    private static void copyTags(JsonObject result, CompoundTag tag, String... names) {
        for (String name : names) {
            Tag value = tag.get(name);
            if (value != null) result.add(name, NbtOps.INSTANCE.convertTo(JsonOps.INSTANCE, value));
        }
    }

    /** Both snapshots must refer to the slot held before the wheel event, even on a hotbar change. */
    static String mismatch(JsonObject before, JsonObject after, boolean sneak, boolean alt) {
        String id = before.get("id").getAsString();
        String field = switch (id) {
            case STORAGE -> sneak ? "mode" : null;
            case LOGISTICS -> sneak ? "selecting" : null;
            case GUIDE -> sneak ? "selecting" : alt ? "special" : null;
            case PAD -> sneak ? before.get("selecting").getAsString().toLowerCase(Locale.ROOT) : alt ? "selecting" : null;
            default -> null;
        };
        JsonObject expected = before.deepCopy();
        if (field != null) {
            if (id.equals(GUIDE) || id.equals(LOGISTICS)) {
                int steps = before.has("steps") ? before.getAsJsonArray("steps").size() : 0;
                if (id.equals(GUIDE) && steps < 2) return id + " needs at least two steps";
                // The guide also has an append position after its last step and three special modes.
                int count = id.equals(LOGISTICS) ? 2 : sneak ? steps + 1 : 3;
                int current = before.get(field).getAsInt();
                if (current < 0 || current >= count) return id + " invalid " + field + "=" + current;
                expected.addProperty(field, (current + 1) % count);
            } else {
                List<String> values = CYCLES.get(field);
                if (values == null) return id + " unknown setting " + field;
                int index = values.indexOf(before.get(field).getAsString());
                if (index < 0) return id + " invalid " + field + "=" + before.get(field);
                expected.addProperty(field, values.get((index + 1) % values.size()));
            }
        }
        var keys = new LinkedHashSet<>(expected.keySet());
        keys.addAll(after.keySet());
        for (String key : keys) {
            if (!Objects.equals(expected.get(key), after.get(key)))
                return id + " expected " + key + "=" + expected.get(key) + ", got " + after.get(key);
        }
        return null;
    }
}
