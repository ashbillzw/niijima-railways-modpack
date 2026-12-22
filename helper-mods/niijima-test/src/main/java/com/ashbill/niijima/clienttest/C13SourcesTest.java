package com.ashbill.niijima.clienttest;

import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.components.Checkbox;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.RegistryObject;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Path;
import java.util.List;

/**
 * Source selection in TrainResync 1.6.0.eg + Net Music 1.5.2, isolated fixed single-player test only.
 * The screen must stay detached. No real player inventory, file dialog, URL validation or burn.
 * DiscClient.cancel() clears idle client state and increments the request counter.
 */
final class C13SourcesTest {
    private static final String NET = "com.github.tartaricacid.netmusic.";

    static void check(Minecraft mc, AbstractContainerScreen<?> screen) throws ReflectiveOperationException {
        Class<?> client = Class.forName("com.ashbill.trainresync.disc.client.DiscClient");
        Class<?> type = Class.forName(NET + "client.gui.ComputerMenuScreen");
        Class<?> cd = Class.forName(NET + "item.ItemMusicCD");
        Class<?> song = Class.forName(cd.getName() + "$SongInfo");
        require(type.isInstance(screen) && mc.screen != screen && mc.isSameThread()
                && mc.getSingleplayerServer() != null && !mc.getSingleplayerServer().isPublished()
                && mc.player != null && mc.player.containerMenu == mc.player.inventoryMenu
                && mc.player.containerMenu != screen.getMenu() && screen.getMenu().getCarried().isEmpty(),
                "requires a detached screen and a local player with only their inventory open");
        idle(client);

        var url = (EditBox) field(type, "urlTextField").get(screen);
        var title = (EditBox) field(type, "nameTextField").get(screen);
        var time = (EditBox) field(type, "timeTextField").get(screen);
        var lock = (Checkbox) field(type, "readOnlyButton").get(screen);
        var draft = field(type, "trainresync$draft");
        var file = field(type, "trainresync$file");
        var source = field(type, "trainresync$source");
        var speech = method(type, "trainresync$speech");
        var select = method(type, "trainresync$select", Path.class, song);
        var carried = method(type, "trainresync$carried");
        var cancel = method(type, "trainresync$cancel");
        require(draft.get(screen) == null && file.get(screen) == null
                && ((ItemStack) source.get(screen)).isEmpty(), "screen already has a selection");
        boolean originalLock = lock.selected();
        String before = "http://127.0.0.1/c13/" + "a".repeat(410) + ".mp3";
        url.setValue(before);
        title.setValue("URL");
        time.setValue("31");
        Runnable restored = () -> require(before.equals(url.getValue()) && "URL".equals(title.getValue())
                && "31".equals(time.getValue()) && lock.selected() == originalLock, "lost URL draft");
        restored.run();

        // Switch to speech, verify the 400-character limit, cancel and recover the long URL.
        select.invoke(screen, null, null);
        require((boolean) speech.invoke(screen) && screen.getFocused() == url
                && url.getValue().isEmpty() && title.getValue().isEmpty() && time.getValue().isEmpty(),
                "speech mode did not clear and focus the input");
        url.setValue("x".repeat(401));
        require(url.getValue().length() == 400, "speech limit");
        cancel.invoke(screen);
        restored.run();

        // In eg the drop handler only records a path. It never opens, reads or uploads a file.
        boolean ready = (boolean) client.getMethod("available").invoke(null);
        Path sample = Path.of("C13.local.wav");
        if (ready) screen.onFilesDrop(List.of(sample));
        else select.invoke(screen, sample, null);
        require(sample.equals(file.get(screen)) && !(boolean) speech.invoke(screen)
                && "C13.local".equals(title.getValue()) && url.getValue().isEmpty()
                && time.getValue().isEmpty() && ((ItemStack) source.get(screen)).isEmpty(), "file selection");
        cancel.invoke(screen);
        restored.run();

        // The copied CD exists only on the detached menu's cursor, never in the player's inventory.
        var entry = (RegistryObject<?>) Class.forName(NET + "init.InitItems").getField("MUSIC_CD").get(null);
        var info = song.getConstructor(String.class, String.class, int.class, boolean.class)
                .newInstance("http://127.0.0.1/c13/copy.mp3", "Copy", 17, !originalLock);
        var stack = (ItemStack) cd.getMethod("setSongInfo", song, ItemStack.class)
                .invoke(null, info, new ItemStack((Item) entry.get()));
        idle(client);
        require(mc.player.containerMenu == mc.player.inventoryMenu, "real container changed");
        screen.getMenu().setCarried(stack);
        try {
            Object copy = carried.invoke(screen);
            require(copy != null, "CD was not recognized");
            // DiscClient.copy() returns before sending when the real player has no ComputerMenu.
            int sequence = field(client, "sequence").getInt(null);
            select.invoke(screen, null, copy);
            require(sequence == field(client, "sequence").getInt(null), "unexpected copy request");
            idle(client);
            var stored = (ItemStack) source.get(screen);
            require(stored != stack && ItemStack.isSameItemSameTags(stored, stack)
                    && carried.invoke(screen) == null && file.get(screen) == null
                    && !(boolean) speech.invoke(screen) && url.getValue().isEmpty()
                    && "Copy".equals(title.getValue()) && "17".equals(time.getValue())
                    && lock.selected() != originalLock, "copy metadata or repeat selection");
        } finally {
            screen.getMenu().setCarried(ItemStack.EMPTY);
        }
        cancel.invoke(screen);
        restored.run();
        require(draft.get(screen) == null && file.get(screen) == null
                && ((ItemStack) source.get(screen)).isEmpty() && !(boolean) speech.invoke(screen),
                "did not return to URL mode");
        LogUtils.getLogger().info("C13 source state: passed (speech, {}, copy, restored URL draft)",
                ready ? "file drop" : "file selection only");
    }

    private static void idle(Class<?> client) throws ReflectiveOperationException {
        for (String name : List.of("owner", "transfer", "file", "selected", "previous"))
            require(field(client, name).get(null) == null, "DiscClient already in use");
        require("".equals(client.getMethod("status").invoke(null)), "DiscClient status not idle");
    }

    private static Field field(Class<?> type, String name) throws ReflectiveOperationException {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static Method method(Class<?> type, String name, Class<?>... args) throws ReflectiveOperationException {
        Method method = type.getDeclaredMethod(name, args);
        method.setAccessible(true);
        return method;
    }

    private static void require(boolean ok, String reason) {
        if (!ok) throw new IllegalStateException("C13 source state: " + reason);
    }
}
