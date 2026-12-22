package com.ashbill.trainresync.disc;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.ProxySelector;
import java.net.ServerSocket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

import static java.nio.charset.StandardCharsets.UTF_8;

/** Uses the installed TrainResync classes and an ephemeral, loopback-only TTS test double. */
public final class VoiceServiceTest {
    private static final String TEXT = "Niijima C13";
    private static final List<String> EXPECTED = List.of("test0-ja", "test0-zh", "test1-zh", "shizuka");
    private static final Gson JSON = new Gson();
    private static final UUID OWNER = new UUID(0, 13);
    private static final String HOST = "127.0.0.1";
    private final List<String> requests = new CopyOnWriteArrayList<>();
    private final AtomicInteger catalogs = new AtomicInteger();

    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    private static String response() {
        List<Map<String, String>> voices = new ArrayList<>();
        for (int i = 0; i < 8; i++) {
            for (String lang : List.of("ja", "zh", "en")) {
                String group = "test" + i;
                voices.add(Map.of("id", group + "-" + lang, "name", "Test " + (i + 1), "group", group, "language", lang));
            }
        }
        voices.add(Map.of("id", "shizuka", "language", "ja"));
        return JSON.toJson(Map.of("voices", voices));
    }

    private static byte[] silent(int part) {
        // Vary the duration, not the text. No media player or audio output is involved.
        int size = (part + 1) * 8000;
        return ByteBuffer.allocate(44 + size).order(ByteOrder.LITTLE_ENDIAN)
                .put("RIFF".getBytes(UTF_8)).putInt(36 + size).put("WAVEfmt ".getBytes(UTF_8))
                .putInt(16).putShort((short) 1).putShort((short) 1).putInt(8000).putInt(16000)
                .putShort((short) 2).putShort((short) 16).put("data".getBytes(UTF_8)).putInt(size).array();
    }

    private void answer(HttpExchange exchange) throws IOException {
        try (exchange) {
            byte[] data;
            if (!"Bearer local-c13-only".equals(exchange.getRequestHeaders().getFirst("Authorization"))) {
                exchange.sendResponseHeaders(401, -1);
                return;
            }
            String target = exchange.getRequestMethod() + " " + exchange.getRequestURI();
            if ("GET /v1/voices".equals(target)) {
                catalogs.incrementAndGet();
                data = response().getBytes(UTF_8);
                exchange.getResponseHeaders().set("Content-Type", "application/json");
            } else if ("POST /v1/audio/speech".equals(target)) {
                var body = JsonParser.parseString(new String(exchange.getRequestBody().readAllBytes(), UTF_8)).getAsJsonObject();
                String voice = body.get("voice").getAsString();
                if (!EXPECTED.contains(voice) || !TEXT.equals(body.get("input").getAsString())
                        || !"wav".equals(body.get("response_format").getAsString())
                        || !"tts-1".equals(body.get("model").getAsString())) {
                    exchange.sendResponseHeaders(400, -1);
                    return;
                }
                requests.add(voice);
                data = silent(EXPECTED.indexOf(voice));
                exchange.getResponseHeaders().set("Content-Type", "audio/wav");
            } else {
                exchange.sendResponseHeaders(404, -1);
                return;
            }
            exchange.sendResponseHeaders(200, data.length);
            exchange.getResponseBody().write(data);
        }
    }

    private static int port() throws IOException {
        try (ServerSocket reservation = new ServerSocket()) {
            reservation.bind(new InetSocketAddress(HOST, 0));
            return reservation.getLocalPort();
        }
    }

    private static List<String> selections(VoiceCatalog catalog, Path file) throws Exception {
        check(catalog.voices().size() == 25, "expected 25 variants");
        check(catalog.voices().stream().map(VoiceCatalog.Voice::group).distinct().count() == 9, "expected 9 groups");
        var type = Class.forName("com.ashbill.trainresync.disc.client.VoiceSelection");
        var create = type.getDeclaredConstructor(VoiceCatalog.class, Path.class);
        var choose = type.getDeclaredMethod("choose", int.class, int.class);
        var selected = type.getDeclaredMethod("id");
        create.setAccessible(true);
        choose.setAccessible(true);
        selected.setAccessible(true);
        var model = create.newInstance(catalog, file);
        List<String> result = new ArrayList<>();
        result.add((String) selected.invoke(model));
        choose.invoke(model, 0, 1);
        result.add((String) selected.invoke(model));
        choose.invoke(model, 1, 1);
        check(result.get(1).equals(selected.invoke(model)), "changing another group's language changed selection");
        choose.invoke(model, 1, -1);
        result.add((String) selected.invoke(create.newInstance(catalog, file)));
        choose.invoke(model, 8, -1);
        choose.invoke(model, 8, 0);
        result.add((String) selected.invoke(model));
        check(result.equals(EXPECTED), "selection IDs differ: " + result);
        var legacy = VoiceCatalog.parse("{\"voices\":[{\"id\":\"shizuka\",\"language\":\"ja\"}]}");
        var old = create.newInstance(legacy, file);
        choose.invoke(old, 0, 0);
        check("shizuka".equals(selected.invoke(old)) && !legacy.contains("shizuka-zh"), "legacy single-language fallback");
        check(!VoiceCatalog.parse("{\"voices\":[]}").contains("shizuka"), "empty catalog");
        return result;
    }

    private static DiscLibrary.Track burn(DiscLibrary library, String voice) throws Exception {
        return library.synthesize(OWNER, voice, TEXT).get(15, TimeUnit.SECONDS);
    }

    private static void upload(DiscLibrary library, int port) throws Exception {
        var ticket = library.upload(OWNER);
        URI url = URI.create("http://" + HOST + ":" + port + ticket.path());
        var upload = HttpRequest.newBuilder(url).timeout(Duration.ofSeconds(5))
                .header("Authorization", "Bearer " + ticket.token())
                .PUT(HttpRequest.BodyPublishers.ofByteArray(silent(4))).build();
        var client = HttpClient.newBuilder().proxy(ProxySelector.of(null)).build();
        check(client.send(upload, HttpResponse.BodyHandlers.discarding()).statusCode() == 202, "file rejected");
        check(ticket.result().get(15, TimeUnit.SECONDS).seconds() > 0, "invalid file track");
    }

    private void run(Path root, String ffmpeg) throws Exception {
        HttpServer service = HttpServer.create(new InetSocketAddress(HOST, 0), 4);
        service.createContext("/", this::answer);
        service.start();
        try {
            int port = port(), tts = service.getAddress().getPort();
            Path key = root.resolve("fixture.key"), config = root.resolve("disc-burner.json");
            Files.writeString(key, "local-c13-only");
            String base = "http://" + HOST + ":" + port + "/discs/";
            Files.writeString(config, JSON.toJson(Map.of("serverId", "create-cn", "directory", "library",
                    "playbackBaseUrl", base, "ttsPort", tts, "port", port, "ttsKeyFile", key.getFileName().toString(),
                    "ffmpeg", ffmpeg == null ? "not-used" : ffmpeg)));
            List<DiscLibrary.Track> products = new ArrayList<>();
            try (var library = DiscLibrary.open(config)) {
                var list = library.voices();
                check(list == library.voices(), "catalog query not shared");
                var ids = selections(list.get(10, TimeUnit.SECONDS), root.resolve("preferences.properties"));
                check(catalogs.get() == 1, "duplicate GET /v1/voices");
                if (ffmpeg == null) {
                    DiscMedia media = new DiscMedia("not-used", tts, key);
                    for (String id : ids) {
                        Path wave = root.resolve(id + ".wav");
                        media.synthesize(id, TEXT, wave);
                        check(Arrays.equals(silent(EXPECTED.indexOf(id)), Files.readAllBytes(wave)), "wrong response for " + id);
                    }
                } else {
                    for (String id : ids) {
                        var product = burn(library, id);
                        check(product.url().startsWith(base + "create-cn/") && product.seconds() > 0, "invalid product");
                        check(burn(library, id).equals(product), "repeat missed cache");
                        products.add(product);
                    }
                    check(products.stream().distinct().count() == ids.size(), "different voice variants shared one product");
                    upload(library, port);
                }
            }
            if (ffmpeg != null) {
                try (var library = DiscLibrary.open(config)) {
                    check(burn(library, "").equals(products.get(3)), "legacy default missed persistent cache");
                }
            }
            check(requests.equals(EXPECTED), "unexpected TTS requests " + requests);
            JsonObject result = new JsonObject();
            result.addProperty("groups", 9);
            result.addProperty("variants", 25);
            result.addProperty("catalogRequests", catalogs.get());
            result.add("sameTextRequests", JSON.toJsonTree(requests));
            result.addProperty("legacySingleLanguage", true);
            result.addProperty("mp3CacheAndUpload", ffmpeg == null ? "not run" : "passed");
            result.addProperty("service", "loopback mock with silent WAV");
            Files.writeString(root.resolve("result.json"), result.toString());
            System.out.println(result);
        } finally {
            service.stop(0);
        }
    }

    public static void main(String[] args) throws Exception {
        Path root = Files.createDirectory(Path.of(args[0]).resolve("fixture"));
        new VoiceServiceTest().run(root, args.length == 2 ? args[1] : null);
    }
}
