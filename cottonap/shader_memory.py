"""Shader events and JVM-only memory collection for the current Cottonap child process."""

import os
import re
import subprocess
import time
from pathlib import Path

from .tuning import physical

CONCURRENT = "-XX:+ExplicitGCInvokesConcurrent"
CONFIGS = ("config/iris.properties", "config/oculus.properties", "optionsshaders.txt")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# Match messages at the start of the renderer's log payload. Chat and dimension changes are not toggles.
MESSAGE = re.compile(
    rb"^\[[^]]+\] \[Render thread/(?:INFO|WARN|ERROR)\](?: \[(?:Iris|Oculus|OptiFine)(?:/[^]]*)?\])?:\s*(.*)$",
    re.IGNORECASE,
)
HEAP = re.compile(rb"garbage-first heap\s+total\s+\d+K,\s+used\s+(\d+)K", re.IGNORECASE)


def tool(java):
    return Path(java).resolve().with_name("jcmd.exe")


def eligible(inst, java, args, directory):
    if inst.java < 17 or not tool(java).is_file():
        return False
    # Never override a chosen collector or a request to disable explicit GC or diagnostics.
    flags = list(args)
    for name in ("_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS"):
        flags.extend(os.getenv(name, "").split())
    if any(
        flag in ("-XX:+DisableExplicitGC", "-XX:+DisableAttachMechanism", "-XX:-ExplicitGCInvokesConcurrent")
        or (re.fullmatch(r"-XX:\+Use\w+GC", flag) and flag != "-XX:+UseG1GC")
        for flag in flags
    ):
        return False
    return (
        "optifine" in inst.version.lower()
        or any((Path(directory) / p).is_file() for p in CONFIGS)
        or any(re.search(r"(?:iris|oculus|optifine).*\.jar$", f.name, re.IGNORECASE) for f in inst.files())
    )


def config_state(path):
    """A partial write should never count as an enable or switch."""
    try:
        with path.open("rb") as stream:
            content = stream.read(65536)
    except OSError:
        return None
    props = {}
    for line in content.splitlines():
        key, _, value = line.strip().partition(b"=")
        props[key.strip().lower()] = value.strip()
    pack = props.get(b"shaderpack")
    if path.name == "optionsshaders.txt":
        if pack is None:
            return None
        return pack if pack.lower() not in (b"", b"off", b"(off)") else b""
    enabled = props.get(b"enableshaders", b"").lower()
    if enabled == b"false":
        return b""
    return pack if enabled == b"true" and pack else None


def log_events(data):
    for line in data.splitlines():
        match = MESSAGE.match(line)
        if not match:
            continue
        text = match[1].strip().lower()
        if text.startswith(
            (
                b"shaders are disabled",
                b"no shaderpack",
                b"failed to load shaderpack",
                b"failed to load shader pack",
                b"disabling shaders",
                b"[shaders] no shaderpack",
            )
        ):
            yield "off"
        elif text.startswith(
            (b"using shaderpack: ", b"using shader pack: ", b"[shaders] loaded shaderpack: ")
        ):
            yield "on" if text.split(b":", 1)[1].strip() not in (b"off", b"(off)", b"none") else "off"
        elif text.startswith(b"creating pipeline for dimension "):
            yield "pipeline"


class Signals:
    def __init__(self, game):
        self.log = game / "logs/latest.log"
        self.files = {game / name: config_state(game / name) for name in CONFIGS}
        self.identity = None
        self.offset = 0
        self.partial = b""
        self.prefix = b""
        self.read_log(initial=True)

    def read_log(self, initial=False):
        try:
            with self.log.open("rb") as stream:
                stat = os.fstat(stream.fileno())
                prefix = stream.read(96)
                if (
                    self.identity != stat.st_ino
                    or stat.st_size < self.offset
                    or not prefix.startswith(self.prefix)
                ):
                    self.offset = 0
                    self.partial = b""
                self.prefix = prefix
                self.identity = stat.st_ino
                if initial:
                    self.offset = stat.st_size
                    return b""
                if stat.st_size == self.offset:
                    return b""
                if stat.st_size - self.offset > 2 * 1024 * 1024:
                    self.offset = stat.st_size - 2 * 1024 * 1024
                    self.partial = b""
                stream.seek(self.offset)
                buf = self.partial + stream.read(2 * 1024 * 1024)
                self.offset = stream.tell()
        except OSError:
            return b""
        lines, _, rest = buf.rpartition(b"\n")
        self.partial = rest[-4096:]
        return lines

    def poll(self):
        for path, previous in self.files.items():
            current = config_state(path)
            if current is not None and current != previous:
                self.files[path] = current
                yield "on" if current else "off"
        yield from log_events(self.read_log())


class Schedule:
    """Combine reload bursts, cancel on disable and handle sustained system pressure once per episode."""

    def __init__(self, now):
        self.warmup = now + 35
        self.last = float("-inf")
        self.active = False
        self.due = None
        self.low_since = None
        self.handled = False

    def tick(self, now, events, memory):
        total, available = memory
        threshold = min(2048, total // 10)
        return self.advance(now, events, available < threshold, available > threshold + 512)

    def advance(self, now, events, pressure, recovered):
        for event in events:
            if event == "off":
                self.active = False
                self.due = self.low_since = None
                self.handled = False
            elif event == "on" or (event == "pipeline" and self.due is not None):
                self.active = True
                self.due = max(self.warmup, now + 10, self.last + 60)
        if not self.active:
            return None
        if pressure:
            if self.low_since is None:
                self.low_since = now
        else:
            self.low_since = None
            if recovered:
                self.handled = False
        if self.due is not None:
            if now < max(self.due, self.warmup):
                return None
            self.due = None
            reason = "光影加载"
        elif (
            self.low_since is not None
            and not self.handled
            and now - self.low_since >= 20
            and now - self.last >= 180
            and now >= self.warmup
        ):
            reason = "可用内存偏低"
        else:
            return None
        self.last = now
        if self.low_since is not None:
            self.handled = True
        return reason


def gc_age(output, uptime):
    """Use only numeric HotSpot timing counters. Newer JDKs can omit hrt.ticks."""
    counters = {
        key: int(v)
        for key, v in re.findall(
            rb"(?m)^(sun\.(?:os\.hrt\.(?:frequency|ticks)|gc\.collector\.\d+\.lastExitTime))=(\d+)\r?$",
            output,
        )
    }
    hz = counters.get(b"sun.os.hrt.frequency", 0)
    exits = [v for key, v in counters.items() if key.endswith(b".lastExitTime")]
    if not hz or not exits:
        return None
    latest = max(exits)
    if not latest:
        return float("inf")
    # Elapsed time in the watcher is a conservative lower bound when JVM ticks are missing.
    return max(0, (counters.get(b"sun.os.hrt.ticks", uptime * hz) - latest) / hz)


def recent_gc(proc, uptime, seconds):
    if proc.poll() is not None or proc.pid <= 0:
        return False
    command = tool(proc.args[0])
    try:
        result = subprocess.run(
            [str(command), "-J-Xms8m", "-J-Xmx48m", "-J-XX:+UseSerialGC", str(proc.pid), "PerfCounter.print"],
            cwd=command.parent,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
            timeout=5,
            check=False,
        )
        age = gc_age(result.stdout, uptime) if not result.returncode else None
        return age is not None and age <= seconds
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return False


def collect(proc):
    """Diagnostic commands are fixed. Neither the PID nor the executable comes from the WebView."""
    if proc.poll() is not None or proc.pid <= 0:
        return None
    command = tool(proc.args[0])
    result = subprocess.run(
        [
            str(command),
            "-J-Xms8m",
            "-J-Xmx64m",
            "-J-XX:+UseSerialGC",
            str(proc.pid),
            "GC.heap_info\nGC.run\nGC.heap_info",
        ],
        cwd=command.parent,
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=25,
        creationflags=NO_WINDOW,
        check=False,
    )
    if result.returncode or b"Command executed successfully" not in result.stdout:
        raise RuntimeError("GC command failed")
    values = HEAP.findall(result.stdout)
    if len(values) == 2:
        return [int(value) // 1024 for value in values]
    return []


def watch(proc, signals, config, job, inst):
    if CONCURRENT not in proc.args or not eligible(inst, proc.args[0], proc.args, inst.game):
        job.view["shaderMemory"] = {"state": "未启用，需兼容的光影模组及带 jcmd 的 Java 17+（G1）"}
        return
    started = time.monotonic()
    schedule = Schedule(started)
    report = {"count": 0, "skipped": 0}
    memory_mods = [row["name"] for row in job.view.get("optimizers", []) if row["area"] == "内存"]
    quiet = 10 if memory_mods else 5
    errors = 0

    def publish(state):
        job.view["shaderMemory"] = dict(report, state=state)

    publish("等待开启光影")
    while proc.poll() is None:
        try:
            proc.wait(timeout=2)
            break
        except subprocess.TimeoutExpired:
            pass
        if not config["shaderCleanup"]:
            publish("已关闭")
            return
        reason = schedule.tick(time.monotonic(), signals.poll(), physical())
        if reason:
            publish("正在核对 JVM 回收记录")
            if recent_gc(proc, time.monotonic() - started, quiet):
                report.update(
                    skipped=report["skipped"] + 1,
                    skipTime=time.strftime("%H:%M:%S"),
                    skipNote=f"JVM 在最近 {quiet} 秒内已回收，跳过重复清理",
                )
                publish("光影已开启")
                continue
            if not config["shaderCleanup"]:
                publish("已关闭")
                return
            publish("正在回收 Java 堆内存")
            try:
                heap = collect(proc)
                if heap is None:
                    break
                errors = 0
                report.update(
                    count=report["count"] + 1, reason=reason, heap=heap, time=time.strftime("%H:%M:%S")
                )
                report.pop("error", None)
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                errors += 1
                report["error"] = "回收请求失败，请检查 Java 诊断工具"
                if errors >= 2:
                    publish("本次游戏已暂停自动清理")
                    return
        publish(
            "等待光影加载稳定"
            if schedule.due is not None
            else "光影已开启"
            if schedule.active
            else "等待开启光影"
        )
    publish("游戏已退出")
