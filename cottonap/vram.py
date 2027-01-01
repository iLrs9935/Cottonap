"""Optional, per-launch client trim. Only ask compatible allocators for already free GL objects."""

import io
import itertools
import os
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from . import gpu
from .library import limited
from .shader_memory import Schedule, Signals

ROOT = (
    Path(sys._MEIPASS) / "gpu"
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1] / "build/cottonap-gpu"
)
MODULE = "org.cottonap:cottonapvram:1.0.0"
ARTIFACT = "org/cottonap/cottonapvram/1.0.0/cottonapvram-1.0.0.jar"
ARENA = "net/caffeinemc/mods/sodium/client/gl/arena/GlBufferArena.class"
REQUIRED = (b"freeBuffers", b"freeBufferCount", b"getBufferOfSizeAtLeast", b"releaseBufferForReuse")


def has_pool(z):
    if ARENA not in z.namelist():
        return False
    content = limited(z, ARENA, 512 * 1024)
    return all(name in content for name in REQUIRED)


def supported(jar):
    try:
        with ZipFile(jar) as z:
            if has_pool(z):
                return True
            for name in z.namelist():
                if name.startswith("META-INF/") and "sodium" in name.lower() and name.endswith(".jar"):
                    with ZipFile(io.BytesIO(limited(z, name, 24 * gpu.MIB))) as child:
                        if has_pool(child):
                            return True
    except (BadZipFile, OSError, RuntimeError, ValueError, KeyError):
        return False
    return False


def integrate(args, inst, base):
    if inst.java < 21 or inst.loader not in ("neoforge", "fabric"):
        return "此加载器或 Java 版本仅支持监测"
    jars = [p for p in inst.files() if p.suffix.lower() == ".jar"]
    if any("cottonapvram" in p.name.lower() for p in jars) or any(s.startswith("-Dcottonap.vram=") for s in args):
        return "已存在显存组件，跳过重复加载"
    primary = [p for p in jars if "sodium" in p.name.lower()]
    if not any(supported(p) for p in primary or jars):
        return "未发现兼容的 Sodium 空闲缓冲池，仅监测"
    root = ROOT / inst.loader
    jar = root / ARTIFACT
    if not jar.is_file():
        return "未构建显存组件，仅监测"
    if inst.loader == "neoforge":
        fml = next((b for a, b in itertools.pairwise(args) if a == "--fml.fmlVersion"), "")
        if (
            not fml.startswith("4.")
            or "," in str(root)
            or any(x in args for x in ("--fml.mods", "--fml.mavenRoots"))
        ):
            return "当前 NeoForge 环境仅支持监测"
        args.extend(["--fml.mavenRoots", str(root), "--fml.mods", MODULE])
    else:
        if not any(
            "fabric-api" in p.name.lower() or "fabric-lifecycle-events" in p.name.lower() for p in jars
        ):
            return "未检测到 Fabric 生命周期事件，仅监测"
        if os.pathsep in str(jar) or any(x.startswith("-Dfabric.addMods=") for x in args):
            return "已自定义 Fabric 附加目录，仅监测"
        args.insert(1, "-Dfabric.addMods=" + str(jar))
    args.insert(1, "-Dcottonap.vram=" + str(base))
    return ""


class Session:
    def __init__(self, args, inst, logs, config, job):
        self.view = job.view
        self.config = config
        self.signals = Signals(inst.game)
        base = logs.resolve() / ("vram-" + secrets.token_hex(12))
        self.request = base.with_suffix(".request")
        self.response = base.with_suffix(".response")
        self.notice = integrate(args, inst, base)
        self.pending = None
        self.seq = 0
        self.ready = False
        self.result = {}
        self.idle_until = 0
        self.empty_delay = 300 if any(o["area"] == "显存" for o in self.view.get("optimizers", [])) else 180
        self.skip_note = ""
        self.schedule = Schedule(time.monotonic())
        self.started = time.monotonic()
        self.state = ""

    def receive(self, now):
        if self.notice:
            return
        if self.pending is not None and now - self.pending > 50:
            self.request.unlink(missing_ok=True)
            self.notice = "渲染线程未响应，已暂停清理"
            return
        if self.ready and self.pending is None:
            return
        try:
            with self.response.open("rb") as f:
                data = f.read(128)
        except (OSError, ValueError):
            return
        if not data.endswith(b"\n"):
            return
        fields = data.strip().split()
        if fields == [b"ready"]:
            self.ready = True
        elif fields == [b"unsupported"]:
            self.notice = "渲染器接口不兼容，已安全跳过"
        elif len(fields) == 3 and all(v.isdigit() for v in fields):
            seq, count, size = map(int, fields)
            if self.pending is not None and seq == self.seq and count <= 256 and size <= 1 << 40:
                self.pending = None
                self.request.unlink(missing_ok=True)
                self.idle_until = now + self.empty_delay if count == 0 else 0
                self.skip_note = ""
                self.result = {
                    "count": count,
                    "bytes": size,
                    "time": time.strftime("%H:%M:%S"),
                    "reason": self.reason,
                }

    def tick(self, now, events, stats):
        self.receive(now)
        # A missing counter or a small shared/UMA aperture is not evidence of VRAM exhaustion.
        pressure = bool(
            stats
            and stats["total"] >= 1024
            and "used" in stats
            and stats["used"] >= stats["total"] * 0.9
            and stats.get("game", 0) > 0
        )
        if not self.ready:
            # Keep collecting events until the rendering thread is live.
            self.schedule.warmup = max(self.schedule.warmup, now + 2)
        recovered = bool(stats and stats.get("used", stats["total"]) < stats["total"] * 0.8)
        previous = self.schedule.last
        reason = self.schedule.advance(now, events, pressure, recovered)
        if self.notice:
            self.state = self.notice
        elif not self.schedule.active:
            if self.pending is not None:
                self.request.unlink(missing_ok=True)
                self.pending = None
            self.state = (
                "等待开启光影"
                if self.ready
                else ("组件尚未就绪，仅监测" if now - self.started > 150 else "正在检测渲染器")
            )
        elif not self.ready:
            self.state = "组件尚未就绪，仅监测" if now - self.started > 150 else "正在检测渲染器"
        elif self.pending is not None:
            self.state = "等待渲染线程确认"
        elif reason and now < self.idle_until and not pressure:
            self.schedule.last = previous
            self.skip_note = time.strftime("%H:%M:%S") + " · 上次没有空闲缓冲，跳过重复检查"
            self.state = "光影已开启"
        elif reason:
            self.seq += 1
            self.reason = "专用显存紧张" if reason == "可用内存偏低" else reason
            self.pending = now
            with self.request.open("xb") as stream:
                stream.write(str(self.seq).encode("ascii"))
            self.state = "正在清理空闲显存"
        elif self.schedule.due is not None:
            self.state = "等待光影加载稳定"
        else:
            self.state = "光影已开启"
        self.view["vram"] = {"state": self.state, "stats": stats, "skipNote": self.skip_note, **self.result}

    def start(self, proc):
        threading.Thread(target=self.watch, args=(proc,), daemon=True).start()

    def watch(self, proc):
        monitor = None
        try:
            monitor = gpu.Monitor(proc.pid)
            while proc.poll() is None and self.config["vramCleanup"]:
                self.tick(time.monotonic(), self.signals.poll(), monitor.read())
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    pass
            self.view["vram"] = {
                "state": "游戏已退出" if proc.poll() is not None else "已关闭",
                **self.result,
            }
        except Exception:  # noqa: BLE001 - diagnostics cannot stop the game.
            self.view["vram"] = {"state": "显存监测暂不可用", **self.result}
        finally:
            if monitor is not None:
                monitor.close()
            for p in (self.request, self.response):
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
