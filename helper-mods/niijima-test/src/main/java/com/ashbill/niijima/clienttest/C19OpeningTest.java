package com.ashbill.niijima.clienttest;

import com.google.gson.JsonObject;
import net.minecraft.client.Minecraft;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;

/** Read-only observation. A missing marker must not block independent world tests. */
final class C19OpeningTest {
    private C19OpeningTest() {}

    static boolean step(Minecraft mc, Path run) throws IOException {
        Path marker = mc.gameDirectory.toPath().resolve(".niijima-opening-1.6");
        boolean present = Files.isRegularFile(marker, LinkOption.NOFOLLOW_LINKS);
        JsonObject record = new JsonObject();
        record.addProperty("present", present);
        record.addProperty("observedMs", System.currentTimeMillis());
        record.addProperty("browserMuteRequested", ClientTest.muteBrowser);
        if (present) {
            long written = Files.getLastModifiedTime(marker).toMillis();
            record.addProperty("modifiedMs", written);
            record.addProperty("bytes", Files.size(marker));
            record.addProperty("sinceRequest", written >= Files.getLastModifiedTime(run.resolve("plan.json")).toMillis());
        }
        Files.writeString(run.resolve("C19-opening.json"), record.toString());
        return present && record.get("sinceRequest").getAsBoolean() && record.get("bytes").getAsLong() == 0;
    }
}
