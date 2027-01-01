import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from cottonap import market, optimize, vram
from cottonap import shader_memory as sm
from cottonap.service import Job, Service


def jar(path, key, provided=()):
    with ZipFile(path, "w") as z:
        z.writestr(
            "fabric.mod.json", json.dumps({"id": key, "version": "1.0", "name": key, "provides": provided})
        )


@pytest.fixture
def state(tmp_path):
    s = Service(tmp_path / "data", tmp_path / "empty")
    s.dispatch("create", {"name": "Opt", "loader": "fabric", "mc": "1.21.1"})
    inst = s.lib.instances[s.lib.config["active"]]
    return s, inst


def test_renamed_nested_disabled_and_alternatives(state):
    s, i = state
    jar(i.mods / "renamed.jar", "embeddium", ["rubidium"])
    jar(i.mods / "mine.jar.disabled", "lithium")
    jar(i.mods / "[核心] utility.jar", "base", ["ferritecore"])
    (i.mods / "sodium-extra.jar").write_bytes(b"invalid")
    snap = s.dispatch("optimization", {"key": i.key})
    rows = {row["id"]: row for row in snap["installed"]}
    assert set(rows) == {"embeddium", "ferritecore", "lithium"}
    assert rows["embeddium"]["enabled"] and not rows["lithium"]["enabled"]
    assert not set(optimize.candidates(s.lib.mods(i))[0]) & {"sodium", "embeddium", "lithium", "ferritecore"}


def test_disabled_fallback_and_conflicts(state):
    s, i = state
    (i.mods / "OptiFine_1.21.1_HD_U.jar.ban").write_bytes(b"x")
    jar(i.mods / "canary.jar", "canary")
    possible = optimize.candidates(s.lib.mods(i))[0]
    assert not set(possible) & {"lithium", "immediatelyfast", "sodium", "embeddium"}
    i.loader = "vanilla"
    assert not optimize.recommendations(s.lib.mods(i))["options"]


def fixture_versions():
    def ver(mid, pid):
        return {
            "id": mid,
            "project_id": pid,
            "version_type": "release",
            "name": mid,
            "version_number": "1",
            "game_versions": ["1.21.1"],
            "loaders": ["fabric"],
            "files": [{"primary": True, "filename": mid + ".jar", "size": 101, "hashes": {"sha1": "00"}}],
            "dependencies": []
            if mid == "shared"
            else [{"dependency_type": "required", "project_id": "p", "version_id": "shared"}],
        }

    return {k: ver(k, v) for k, v in [("lithium", "gvQqBUqZ"), ("ferritecore", "uXXizFIs"), ("shared", "p")]}


def setup(state, monkeypatch, change=None):
    s, i = state
    versions = fixture_versions()
    monkeypatch.setattr(
        market, "versions", lambda p, *args: [v for v in versions.values() if v["project_id"] == p]
    )
    monkeypatch.setattr(market, "api", lambda path: versions[path.split("/")[-1]])

    def fake(items, *args):
        for file, path in items:
            jar(path, Path(file["filename"]).stem)
        if change:
            change()

    monkeypatch.setattr(market, "pool", fake)
    mods = s.lib.mods(i)
    options = optimize.recommendations(mods)["options"]
    chosen = {o["id"]: o["release"] for o in options}
    assert set(chosen) == {"ferritecore", "lithium"}
    return chosen, optimize.fingerprint(mods), versions


def test_selected_new_install_dedup_and_preset(state, monkeypatch):
    s, i = state
    s.lib.mods(i).edit("copy", "性能")
    selected, stamp, _ = setup(state, monkeypatch)
    optimize.install(s.lib, i, selected, stamp, Job("optimized"), s.writable)
    m = s.lib.mods(i)
    assert m.enabled == {"lithium.jar", "shared.jar", "ferritecore.jar"}
    assert m.entries["lithium.jar"]["category"] == "性能优化"
    assert m.entries["shared.jar"]["category"] == "前置库"
    m.edit("switch", "默认预设")
    assert not s.lib.mods(i).enabled
    assert optimize.recommendations(s.lib.mods(i))["options"] == []


@pytest.mark.parametrize(
    "action",
    ["change", "running", "disabled_dependency", "different_project", "stale", "conflict", "wrong_version"],
)
def test_add_only_guards(state, monkeypatch, action):
    s, i = state
    if action == "disabled_dependency":
        jar(i.mods / "other.jar.ban", "shared")
    selected, stamp, versions = setup(
        state, monkeypatch, (lambda: jar(i.mods / "other.jar", "user")) if action == "change" else None
    )
    if action == "running":
        s.procs[i.key] = object()
    if action == "different_project":
        selected["lithium"] = "shared"
    if action == "stale":
        s.lib.mods(i).edit("rename", "改名")
    if action == "conflict":
        versions["lithium"]["dependencies"].append(
            {"dependency_type": "incompatible", "project_id": "uXXizFIs"}
        )
    if action == "wrong_version":
        versions["lithium"]["game_versions"] = ["1.20.1"]
    with pytest.raises(ValueError):
        optimize.install(s.lib, i, selected, stamp, Job("test"), s.writable)
    assert not (i.mods / "lithium.jar").exists()
    assert not (i.mods / "shared.jar").exists()
    if action == "disabled_dependency":
        assert (i.mods / "other.jar.ban").is_file()


def test_counter_age_and_jdk_fallback():
    sample = b"sun.os.hrt.frequency=1000\r\nsun.gc.collector.1.lastExitTime=1000\r\nsun.gc.collector.0.lastExitTime=9960\r\n"
    assert sm.gc_age(sample + b"sun.os.hrt.ticks=10000\r\n", 55) == pytest.approx(0.04)
    assert sm.gc_age(sample, 10) == pytest.approx(0.04)
    assert sm.gc_age(b"", 12) is None


@pytest.mark.parametrize("optimized,skip", [(True, True), (False, False)])
def test_requests_skip_recent_gc(monkeypatch, optimized, skip):
    job = Job("probe")
    if optimized:
        job.view["optimizers"] = [{"name": "FerriteCore", "area": "内存"}]
    events = SimpleNamespace(poll=lambda: ["on"])

    class Trigger:
        def __init__(self, *args):
            self.due = None
            self.active = True

        def tick(self, *args):
            return "光影加载"

    monkeypatch.setattr(sm, "Schedule", Trigger)
    monkeypatch.setattr(sm, "eligible", lambda *a: True)
    # Exit on the next poll after the diagnostic counter read.
    calls = []

    def wait(timeout):
        if not calls:
            raise subprocess.TimeoutExpired("game", 2)
        return 0

    proc = SimpleNamespace(args=["java.exe", sm.CONCURRENT], pid=98, poll=lambda: None, wait=wait)

    def run(args, **kwargs):
        calls.append(args[-1])
        return SimpleNamespace(
            returncode=0,
            stdout=b"sun.os.hrt.frequency=1000\nsun.gc.collector.0.lastExitTime=2000\nsun.os.hrt.ticks=10000\nCommand executed successfully\n",
        )

    monkeypatch.setattr(sm.subprocess, "run", run)
    sm.watch(proc, events, {"shaderCleanup": True}, job, SimpleNamespace(game=None))
    assert bool(job.view["shaderMemory"]["skipped"]) == skip
    assert any("GC.run" in cmd for cmd in calls) != skip


def test_vram_late_ready_empty_and_pressure(state, tmp_path, monkeypatch):
    _, i = state
    job = Job("test")
    job.view["optimizers"] = [{"area": "显存"}]
    monkeypatch.setattr(vram, "integrate", lambda *a: "")
    session = vram.Session([], i, tmp_path, {}, job)
    t = session.started
    session.tick(t + 1, ["on"], None)
    session.tick(t + 41, [], None)
    assert not session.request.exists()
    session.response.write_text("ready\n")
    session.tick(t + 45, [], None)
    assert session.request.read_text() == "1"
    session.response.write_text("1 0 0\n")
    session.tick(t + 47, [], None)
    session.tick(t + 110, ["on"], None)
    session.tick(t + 121, [], None)
    assert not session.request.exists()
    assert "跳过" in job.view["vram"]["skipNote"]
    stats = {"game": 3500, "total": 8192, "used": 7900}
    session.tick(t + 235, [], stats)
    session.tick(t + 256, [], stats)
    assert session.request.read_text() == "2"
