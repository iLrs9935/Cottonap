"""Run an isolated Java heap with a sample Iris event. No Minecraft client or saved worlds."""

import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cottonap import runtime, shader_memory
from cottonap.service import Service

SOURCE = """
public final class ShaderHeap {
    static volatile byte[][] blocks;
    public static void main(String[] args) throws Exception {
        blocks = new byte[480][];
        for(int i=0;i<blocks.length;i++) blocks[i]=new byte[256*1024];
        blocks=null;
        java.nio.file.Files.createFile(java.nio.file.Path.of("ready"));
        for (int i=0; i<900 && !java.nio.file.Files.exists(java.nio.file.Path.of("stop")); i++)
            Thread.sleep(100L);
    }
}
"""


def run():
    base = Path(__file__).resolve().parents[1]
    java = next(
        p
        for p, n in runtime.java_paths(base / ".test-local").items()
        if n >= 21 and shader_memory.tool(p).is_file()
    )
    event = b"[16:00:00] [Render thread/INFO] [Iris/]: Using shaderpack: probe.zip"
    with TemporaryDirectory(dir=base, prefix="test-heap-") as tmp:
        svc = Service(Path(tmp) / "data", Path(tmp) / "versions")
        svc.dispatch("create", {"name": "Probe", "mc": "1.21.1", "loader": "neoforge"})
        inst = next(iter(svc.lib.instances.values()))
        inst.version = "probe"
        svc.lib.config.update(java=java, ramAuto=False, ram=1024)
        game = inst.game
        (game / "config").mkdir()
        (game / "config/iris.properties").write_text("enableShaders=false\nshaderPack=probe.zip\n")
        (game / "logs").mkdir()
        (game / "ShaderHeap.java").write_text(SOURCE)
        subprocess.run(
            ["javac", "--release", "17", "ShaderHeap.java"],
            cwd=game,
            timeout=35,
            check=True,
            creationflags=runtime.NO_WINDOW,
        )

        def start(vid, root, opts):
            return [java, *opts["jvmArguments"], "-Xlog:gc", "ShaderHeap"]

        with patch.object(runtime.mc.command, "get_minecraft_command", side_effect=start):
            svc.dispatch("launch", {"key": inst.key})
            job = svc.jobs[0]
            deadline = time.monotonic() + 63
            posted = False
            last = None
            try:
                while time.monotonic() < deadline:
                    status = job.view.get("shaderMemory", {})
                    if status != last:
                        print(status, flush=True)
                        last = status
                    assert job.view["status"] != "error", job.view
                    if (game / "ready").exists() and not posted:
                        (game / "logs/latest.log").write_bytes(event + b"\n")
                        posted = True
                        print("Replayed", event[:160], flush=True)
                    if status.get("count"):
                        assert status["count"] == 1 and status["heap"][0] > status["heap"][1]
                        break
                    assert not status.get("error")
                    time.sleep(0.4)
                else:
                    raise AssertionError(job.view)
            finally:
                (game / "stop").touch()
                for proc in list(svc.procs.values()):
                    proc.wait(timeout=12)
                time.sleep(0.3)
            log = (svc.lib.data / "logs" / (inst.key + ".log")).read_bytes()
            assert b"Diagnostic Command" in log and b"Concurrent Mark Cycle" in log, log[-300:]
            assert inst.key not in svc.procs
            print("PASS Cottonap child only, live G1 collection, stopped on exit.", flush=True)


if __name__ == "__main__":
    run()
