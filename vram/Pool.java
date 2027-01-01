package org.grovelauncher.vram;

import java.lang.reflect.*;
import java.util.IdentityHashMap;

/** Only buffers in Sodium's free list may be reclaimed. Never touch live region storage. */
final class Pool {
    private static final String PREFIX = "net.caffeinemc.mods.sodium.client.gl.";
    private final Field slots, count;
    private final Method enter, exit, commands, size, acquire, delete, close;
    private final Object device;

    Pool() throws ReflectiveOperationException {
        Class<?> arena = Class.forName(PREFIX + "arena.GlBufferArena");
        Class<?> mutable = Class.forName(PREFIX + "buffer.GlMutableBuffer");
        Class<?> buffer = Class.forName(PREFIX + "buffer.GlBuffer");
        Class<?> list = Class.forName(PREFIX + "device.CommandList");
        Class<?> render = Class.forName(PREFIX + "device.RenderDevice");
        slots = arena.getDeclaredField("freeBuffers");
        count = arena.getDeclaredField("freeBufferCount");
        acquire = arena.getDeclaredMethod("getBufferOfSizeAtLeast", list, long.class);
        if (!Modifier.isStatic(slots.getModifiers()) || !Modifier.isStatic(count.getModifiers())
                || !Modifier.isStatic(acquire.getModifiers()) || slots.getType().getComponentType() != mutable
                || count.getType() != int.class || acquire.getReturnType() != mutable
                || !slots.trySetAccessible() || !count.trySetAccessible() || !acquire.trySetAccessible()) {
            throw new IllegalAccessException("Unsupported Sodium free list");
        }
        size = mutable.getMethod("getSize");
        enter = render.getMethod("enterManagedCode");
        exit = render.getMethod("exitManagedCode");
        commands = render.getMethod("createCommandList");
        delete = list.getMethod("deleteBuffer", buffer);
        close = list.getMethod("close");
        device = render.getField("INSTANCE").get(null);
    }

    long[] trim() throws ReflectiveOperationException {
        // Called from the client render thread with an active GL context, between frames.
        Class.forName("org.lwjgl.opengl.GL").getMethod("getCapabilities").invoke(null);
        Object[] buffers = (Object[])slots.get(null);
        IdentityHashMap<Object,Long> free = new IdentityHashMap<>();
        if (buffers.length > 256) throw new IllegalStateException();
        for (Object b : buffers) {
            if (b == null) continue;
            long bytes = (Long)size.invoke(b);
            if (bytes <= 0 || free.put(b, bytes) != null) throw new IllegalStateException();
        }
        if (free.size() != count.getInt(null)) throw new IllegalStateException();
        if (free.isEmpty()) return new long[]{0,0};
        int removed = 0;
        long released = 0;
        enter.invoke(null);
        try {
            Object cmd = commands.invoke(device);
            try {
                while (!free.isEmpty()) {
                    // Ask the allocator itself for an exact fit. It owns bookkeeping for holes and counts.
                    long largest = java.util.Collections.max(free.values());
                    Object reclaimed = acquire.invoke(null, cmd, largest);
                    Long bytes = free.remove(reclaimed);
                    if (bytes == null || bytes != largest || count.getInt(null) != free.size())
                        throw new IllegalStateException();
                    for (Object entry : buffers) if (entry == reclaimed) throw new IllegalStateException();
                    delete.invoke(cmd, reclaimed);
                    released += bytes;
                    removed++;
                }
            } finally {
                close.invoke(cmd);
            }
        } finally {
            exit.invoke(null);
        }
        return new long[]{removed, released};
    }
}
