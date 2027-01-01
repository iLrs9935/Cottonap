"""Opt-in smoke. Run only disposable game directories, then stop our own JVM."""

import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from cottonap import market, runtime
from cottonap.library import Library
from cottonap.service import Job

base = Path(__file__).resolve().parents[1]
lib = Library(base / ".test-local", base.parent / ".minecraft")
if "--neo" in sys.argv:
    neo = next(i for i in lib.instances.values() if not i.local and i.name == "NeoTest")
    plan = market.plan(lib.mods(neo), "KduFYu4t")
    print(market.apply_plan(lib, neo, plan, Job("NeoForge test")), flush=True)
    targets = [neo]
else:
    targets = [
        next(i for i in lib.instances.values() if not i.local and i.loader == "fabric"),
        next(i for i in lib.instances.values() if i.local),
    ]
for src in targets:
    with TemporaryDirectory(dir=lib.data) as tmp:
        inst = replace(src, game=Path(tmp)) if src.local else src
        assert inst.game.is_relative_to(lib.data)
        (inst.game / "options.txt").write_text(
            "soundCategory_master:0.0\nonboardAccessibility:false\nskipMultiplayerWarning:true\noverrideWidth:854\noverrideHeight:480\n",
            "utf-8",
        )
        cmd = runtime.command(lib, inst, runtime.find_java(lib, inst))
        print("Starting", inst.name, flush=True)
        log = lib.data / (inst.key + ".log")
        with log.open("wb") as out:
            proc = subprocess.Popen(
                cmd, cwd=inst.game, stdout=out, stderr=subprocess.STDOUT, creationflags=runtime.NO_WINDOW
            )
        try:
            start = time.monotonic()
            while proc.poll() is None and time.monotonic() - start < 120:
                data = log.read_text(errors="ignore")
                if "textures/atlas/gui.png" in data:
                    time.sleep(7)
                    break
                time.sleep(1)
            print("Exit", proc.poll(), "elapsed", time.monotonic() - start, flush=True)
            print(log.read_text(encoding="utf-8", errors="replace")[-700:], flush=True)
            assert proc.poll() is None and "textures/atlas/gui.png" in log.read_text(errors="ignore")
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=15)
