package org.grovelauncher.vram;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.io.IOException;

/** One private pair of files per launch. Only a monotonically increasing request number is accepted. */
final class Bridge {
    private final Path request;
    private final Path response;
    private Pool pool;
    private long next;
    private long previous;
    private boolean stopped;

    Bridge() {
        String base = System.getProperty("grove.vram");
        stopped = base == null;
        request = Path.of(base + ".request");
        response = Path.of(base + ".response");
    }

    private void report(String text) throws IOException {
        Files.writeString(response, text + "\n", StandardCharsets.US_ASCII,
                StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING, LinkOption.NOFOLLOW_LINKS);
    }

    void disable() {
        stopped = true;
        try { report("unsupported"); } catch (Exception ignored) {}
    }

    void frame() {
        long now = System.nanoTime();
        if (stopped || (next != 0 && now < next)) return;
        next = now + 1_000_000_000L;
        try {
            if (pool == null) {
                pool = new Pool();
                report("ready");
            }
            if (!Files.isRegularFile(request, LinkOption.NOFOLLOW_LINKS) || Files.size(request) > 20) return;
            String value = Files.readString(request, StandardCharsets.US_ASCII).trim();
            if (!value.matches("[1-9][0-9]{0,8}")) return;
            long seq = Long.parseLong(value);
            if (seq <= previous) return;
            previous = seq;
            long[] result = pool.trim();
            report(seq + " " + result[0] + " " + result[1]);
            next = now + 30_000_000_000L;
        } catch (ReflectiveOperationException | LinkageError | RuntimeException | IOException e) {
            disable();
        }
    }
}
