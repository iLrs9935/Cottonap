package org.grovelauncher.vram;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.common.NeoForge;

@Mod(value="grovevram", dist=Dist.CLIENT)
public final class NeoClient {
    public NeoClient() {
        Bridge bridge = new Bridge();
        try {
            NeoForge.EVENT_BUS.addListener(RenderFrameEvent.Post.class, event -> bridge.frame());
        } catch (RuntimeException | LinkageError e) {
            bridge.disable();
        }
    }
}
