package org.grovelauncher.vram;

import java.lang.reflect.Proxy;
import net.fabricmc.api.ClientModInitializer;

public final class FabricClient implements ClientModInitializer {
    @Override public void onInitializeClient() {
        Bridge bridge = new Bridge();
        try {
            Class<?> ticks = Class.forName("net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents");
            Class<?> event = Class.forName("net.fabricmc.fabric.api.event.Event");
            Class<?> listener = Class.forName(ticks.getName() + "$EndTick");
            Object handler = Proxy.newProxyInstance(listener.getClassLoader(), new Class<?>[]{listener},
                (self, method, args) -> switch(method.getName()) {
                    case "hashCode" -> System.identityHashCode(self);
                    case "equals" -> self == args[0];
                    case "toString" -> "Cottonap VRAM";
                    default -> { bridge.frame(); yield null; }
                });
            event.getMethod("register", Object.class).invoke(ticks.getField("END_CLIENT_TICK").get(null), handler);
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            bridge.disable();
        }
    }
}
