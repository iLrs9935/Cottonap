import subprocess
from types import SimpleNamespace

import pytest

from cottonap import runtime
from cottonap import shader_memory as sm
from cottonap.service import Job, Service

ON = b"[011\xe6\x9c\x882027 18:46:45.247] [Render thread/INFO] [Iris/]: Using shaderpack: photon_v1.4.zip\n"
OFF = b"[21:01:01] [Render thread/INFO] [Iris/]: Shaders are disabled because enableShaders is set to false\n"
PIPELINE = b"[21:01:01] [Render thread/INFO] [Iris/]: Creating pipeline for dimension minecraft:overworld\n"
NORMAL = (32768, 14000)
LOW = (32768, 1800)


def test_tail_ignores_stale_chat_partial_and_recovers_rotation(tmp_path):
    log = tmp_path / "logs/latest.log"
    log.parent.mkdir()
    log.write_bytes(ON)
    events = sm.Signals(tmp_path)
    assert list(events.poll()) == []
    with log.open("ab") as f:
        f.write(b"[21:01:01] [Render thread/INFO]: [CHAT] Using shaderpack: fake.zip\n" + ON[:40])
    assert list(events.poll()) == []
    with log.open("ab") as f:
        f.write(ON[40:] + PIPELINE)
    assert list(events.poll()) == ["on", "pipeline"]
    assert list(events.poll()) == []
    log.write_bytes(OFF)
    assert list(events.poll()) == ["off"]
    log.rename(log.with_suffix(".old"))
    log.write_bytes(b"[21:01:01] [Render thread/INFO]: Using shaderpack: pack.zip\n")
    assert list(events.poll()) == ["on"]


@pytest.mark.parametrize("name", ["config/iris.properties", "config/oculus.properties", "optionsshaders.txt"])
def test_pack_change_enabling_disabling_and_unrelated_settings(tmp_path, name):
    path = tmp_path / name
    path.parent.mkdir(exist_ok=True)
    opt = name == "optionsshaders.txt"
    disabled = "shaderPack=OFF\n" if opt else "enableShaders=false\nshaderPack=a.zip\n"
    path.write_text(disabled)
    events = sm.Signals(tmp_path)
    assert list(events.poll()) == []
    path.write_text("")
    assert list(events.poll()) == []
    path.write_text("enableShaders=true\nshaderPack=a.zip\n")
    assert list(events.poll()) == ["on"]
    path.write_text("enableShaders=true\nshaderPack=a.zip\nother=true")
    assert list(events.poll()) == []
    path.write_text("enableShaders=true\nshaderPack=b.zip\n")
    assert list(events.poll()) == ["on"]
    path.write_text(disabled)
    assert list(events.poll()) == ["off"]


def test_schedule_burst_cooldown_off_and_dimension():
    schedule = sm.Schedule(0)
    assert not schedule.tick(1, ["on", "on"], NORMAL)
    assert not schedule.tick(30, ["pipeline"], NORMAL)
    assert not schedule.tick(35, [], NORMAL)
    assert schedule.tick(40, [], NORMAL) == "光影加载"
    assert not schedule.tick(41, ["pipeline"], NORMAL)
    assert schedule.due is None
    assert not schedule.tick(50, ["on", "on"], NORMAL)
    assert not schedule.tick(99, [], NORMAL)
    assert schedule.tick(100, [], NORMAL) == "光影加载"
    assert not schedule.tick(180, ["on"], NORMAL)
    assert not schedule.tick(186, ["off", "pipeline"], LOW)
    assert not schedule.tick(500, [], LOW)
    assert not schedule.active


def test_pressure_only_while_on_with_hysteresis():
    schedule = sm.Schedule(0)
    assert not schedule.tick(0, [], LOW)
    assert not schedule.tick(40, ["on"], NORMAL)
    assert schedule.tick(50, [], NORMAL) == "光影加载"
    assert not schedule.tick(55, [], LOW)
    assert not schedule.tick(80, [], LOW)
    assert not schedule.tick(220, [], NORMAL)
    assert not schedule.tick(250, [], LOW)
    assert not schedule.tick(269, [], LOW)
    assert schedule.tick(270, [], LOW) == "可用内存偏低"
    assert not schedule.tick(900, [], LOW)
    assert not schedule.tick(1000, [], NORMAL)
    assert not schedule.tick(1002, [], LOW)
    assert schedule.tick(1023, [], LOW) == "可用内存偏低"


def test_defaults_persistence_and_flags(tmp_path, monkeypatch):
    s = Service(tmp_path / "data", tmp_path / "empty")
    monkeypatch.setattr(runtime, "java_paths", lambda data: {})
    s.dispatch("create", {"name": "Probe", "mc": "1.21.1", "loader": "neoforge"})
    inst = next(iter(s.lib.instances.values()))
    java = tmp_path / "java.exe"
    java.touch()
    (tmp_path / "jcmd.exe").touch()
    monkeypatch.setattr(
        runtime.mc.command,
        "get_minecraft_command",
        lambda v, r, opts: [str(java), *opts["jvmArguments"], "Main"],
    )
    assert s.lib.config["shaderCleanup"]
    assert sm.CONCURRENT not in runtime.command(s.lib, inst, str(java))
    (inst.mods / "iris.jar").touch()
    assert sm.CONCURRENT in runtime.command(s.lib, inst, str(java))
    for flag in (
        "-XX:+UseZGC",
        "-XX:+DisableAttachMechanism",
        "-XX:+DisableExplicitGC",
        "-XX:-ExplicitGCInvokesConcurrent",
    ):
        assert not sm.eligible(inst, str(java), [flag], inst.game)
    cfg = s.lib.config.copy()
    with pytest.raises(ValueError):
        s.dispatch("settings", dict(cfg, shaderCleanup="false"))
    s.dispatch("settings", dict(cfg, shaderCleanup=False))
    assert sm.CONCURRENT not in runtime.command(s.lib, inst, str(java))
    restored = Service(s.lib.data, inst.root)
    assert not restored.lib.config["shaderCleanup"]
    (tmp_path / "jcmd.exe").unlink()
    assert not sm.eligible(inst, str(java), [], inst.game)


def test_collection_only_for_live_child(tmp_path, monkeypatch):
    calls = []
    proc = SimpleNamespace(
        args=[str(tmp_path / "java.exe"), "secret game arguments"], pid=1234, poll=lambda: None
    )

    def run(args, **kwargs):
        calls.append(args)
        assert args[0] == str(tmp_path / "jcmd.exe") and args[-2] == "1234"
        assert args[-1] == "GC.heap_info\nGC.run\nGC.heap_info" and "secret game arguments" not in args
        return SimpleNamespace(
            returncode=0,
            stdout=b" garbage-first heap   total 20480K, used 16384K\nCommand executed successfully\r\n garbage-first heap   total 20480K, used 8192K",
        )

    monkeypatch.setattr(subprocess, "run", run)
    assert sm.collect(proc) == [16, 8]
    proc.poll = lambda: 0
    assert sm.collect(proc) is None
    assert len(calls) == 1


def test_watcher_disabled_and_exit(monkeypatch):
    inst = SimpleNamespace(game=None)
    monkeypatch.setattr(sm, "eligible", lambda *a: True)
    job = Job("test")
    proc = SimpleNamespace(args=["java.exe", sm.CONCURRENT], poll=lambda: 0)
    sm.watch(proc, None, {"shaderCleanup": True}, job, inst)
    assert job.view["shaderMemory"]["state"] == "游戏已退出"
    proc.args = ["java.exe"]
    sm.watch(proc, None, {"shaderCleanup": True}, job, inst)
    assert "未启用" in job.view["shaderMemory"]["state"]
