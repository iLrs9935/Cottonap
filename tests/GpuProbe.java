package org.grovelauncher.vram;

import java.nio.file.Files;
import java.nio.file.Path;
import java.lang.reflect.Method;
import net.caffeinemc.mods.sodium.client.gl.arena.GlBufferArena;
import net.caffeinemc.mods.sodium.client.gl.buffer.GlMutableBuffer;
import net.caffeinemc.mods.sodium.client.gl.buffer.GlBufferUsage;
import net.caffeinemc.mods.sodium.client.gl.device.CommandList;
import net.caffeinemc.mods.sodium.client.gl.device.RenderDevice;
import static org.lwjgl.glfw.GLFW.*;
import org.lwjgl.opengl.GL;
import static org.lwjgl.opengl.GL15C.*;

public final class GpuProbe {
    public static void main(String[] args) throws Exception {
        if (!glfwInit()) throw new IllegalStateException("GLFW");
        glfwWindowHint(GLFW_VISIBLE,GLFW_FALSE);
        long window=glfwCreateWindow(64,64,"Cottonap isolated GPU probe",0,0);
        if(window==0) throw new IllegalStateException("No GL context");
        glfwMakeContextCurrent(window);
        GL.createCapabilities();
        try {
            Method recycle=GlBufferArena.class.getDeclaredMethod("releaseBufferForReuse",CommandList.class,GlMutableBuffer.class);
            recycle.setAccessible(true);
            GlMutableBuffer live;
            int[] ids=new int[3];
            RenderDevice.enterManagedCode();
            try(CommandList cmd=RenderDevice.INSTANCE.createCommandList()) {
                live=cmd.createMutableBuffer();
                cmd.allocateStorage(live,4194304L,GlBufferUsage.STATIC_DRAW);
                for(int i=0;i<3;i++){
                    GlMutableBuffer b=cmd.createMutableBuffer();
                    cmd.allocateStorage(b, (i+1)*8388608L,GlBufferUsage.STATIC_DRAW);
                    ids[i]=b.handle();
                    glBindBuffer(GL_ARRAY_BUFFER,ids[i]);
                    java.nio.ByteBuffer payload=java.nio.ByteBuffer.allocateDirect(8*1024*1024);
                    for (int k=0; k<payload.capacity();k+=4096) payload.putInt(k,k+1);
                    for (int part=0; part<=i; part++) glBufferSubData(GL_ARRAY_BUFFER,(long)part*payload.capacity(),payload);
                    glBindBuffer(GL_ARRAY_BUFFER,0);
                    glFinish();
                    recycle.invoke(null,cmd,b);
                }
            } finally {RenderDevice.exitManagedCode();}
            for(int id:ids) if(!glIsBuffer(id)) throw new AssertionError("missing test buffer");
            Bridge bridge=new Bridge();
            bridge.frame();
            Path base=Path.of(System.getProperty("grove.vram"));
            System.out.println("ready "+Files.readString(Path.of(base+".response")).trim());
            System.out.flush();
            for(int n=0;n<160;n++) {
                Thread.sleep(100);
                bridge.frame();
                if(!glIsBuffer(ids[0])) break;
            }
            for(int id:ids) if(glIsBuffer(id)) throw new AssertionError("stale GL buffer");
            if(!glIsBuffer(live.handle())) throw new AssertionError("live buffer lost");
            if(new Pool().trim()[0]!=0) throw new AssertionError("nonempty free list");
            glFinish();
            Thread.sleep(1200);
            System.out.println("verified "+Files.readString(Path.of(base+".response")).trim());
            Thread.sleep(2000);
            RenderDevice.enterManagedCode();
            try(CommandList cmd=RenderDevice.INSTANCE.createCommandList()){cmd.deleteBuffer(live);}
            finally{RenderDevice.exitManagedCode();}
        }finally{
            glfwDestroyWindow(window);
            glfwTerminate();
        }
    }
}
