import io
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from cottonap import gpu, vram
from cottonap.service import Job, Service


def test_adapter_selection_uses_pid_and_luid_not_brand_or_global_load():
    cards = {42: {"name": "Integrated", "total": 512}, 71: {"name": "Discrete", "total": 8192}}
    first = "luid_0x00000000_0x0000002A_phys_0"
    second = "luid_0x00000000_0x00000047_phys_0"
    other = ("pid_120_" + first, 300 * gpu.MIB)
    row = gpu.stats(
        cards,
        12,
        [other, ("pid_12_" + second, 1700 * gpu.MIB)],
        [("pid_12_" + first, 40 * gpu.MIB)],
        [(first, 450 * gpu.MIB), (second, 2400 * gpu.MIB)],
    )
    assert row == {"name": "Discrete", "total": 8192, "game": 1700, "used": 2400}
    assert gpu.stats(cards, 12, [other], [], []) is None
    integrated = gpu.stats(cards, 12, [], [("pid_12_" + first, 1500 * gpu.MIB)], [])
    assert integrated == {"name": "Integrated", "total": 512, "shared": 1500}


def sample(tmp_path, loader="neoforge", nested=False):
    def make_pool(path):
        with ZipFile(path, "w") as f:
            f.writestr(vram.ARENA, b" ".join(vram.REQUIRED))

    jar = tmp_path / "Sodium.jar"
    if nested:
        data = io.BytesIO()
        make_pool(data)
        with ZipFile(jar, "w") as f:
            f.writestr("META-INF/jarjar/sodium-mod.jar", data.getvalue())
    else:
        make_pool(jar)
    if loader == "fabric":
        (tmp_path / "fabric-api.jar").touch()
    return SimpleNamespace(loader=loader, java=21, game=tmp_path, files=lambda: list(tmp_path.glob("*.jar")))


@pytest.fixture
def component(tmp_path, monkeypatch):
    monkeypatch.setattr(vram, "ROOT", tmp_path / "build")
    for kind in ("neoforge", "fabric"):
        target = vram.ROOT / kind / vram.ARTIFACT
        target.parent.mkdir(parents=True)
        target.touch()


@pytest.mark.parametrize("kind", ["neoforge", "fabric"])
def test_launch_components_are_external_and_optional(tmp_path, component, kind):
    inst = sample(tmp_path, kind, nested=True)
    before = inst.files()
    args = ["java", "Main", "--fml.fmlVersion", "4.0.37"]
    assert not vram.integrate(args, inst, tmp_path / "session")
    assert args[1].startswith("-Dcottonap.vram=")
    if kind == "fabric":
        assert args[2].startswith("-Dfabric.addMods=")
    else:
        assert args[-2:] == ["--fml.mods", vram.MODULE]
    assert inst.files() == before
    assert vram.integrate(args, inst, tmp_path / "duplicate")
    inst.java = 17
    assert "监测" in vram.integrate([], inst, tmp_path / "old")


def test_unknown_renderer_or_loader_skipped(tmp_path, component):
    inst = sample(tmp_path)
    args = ["java", "Main", "--fml.fmlVersion", "9.0"]
    orig = args.copy()
    assert vram.integrate(args, inst, tmp_path / "status")
    (tmp_path / "Sodium.jar").write_bytes(b"bad")
    assert "Sodium" in vram.integrate(args, inst, tmp_path / "status")
    assert args == orig


def test_cleanup_reports_only_acknowledged_buffers(tmp_path, component):
    job = Job("smoke")
    session = vram.Session(["java", "Main", "--fml.fmlVersion", "4.0"], sample(tmp_path), tmp_path, {}, job)
    t = session.started
    session.response.write_text("ready\n")
    session.tick(t + 1, ["on"], None)
    assert not session.request.exists()
    session.tick(t + 40, [], None)
    assert session.request.read_text() == "1"
    session.response.write_text("99 3 420\n")
    session.tick(t + 41, [], None)
    assert not session.result and session.pending
    session.response.write_text("1 3 50331648\n")
    session.tick(t + 42, [], None)
    assert not session.request.exists() and job.view["vram"]["bytes"] == 50331648
    busy = {"game": 5096, "used": 7900, "total": 8192}
    session.tick(t + 230, [], busy)
    session.tick(t + 251, [], busy)
    assert session.request.read_text() == "2" and session.reason == "专用显存紧张"
    session.tick(t + 252, ["off"], busy)
    assert not session.request.exists()
    session.tick(t + 600, [], busy)
    assert not session.request.exists()


def test_unknown_or_uma_stats_do_not_trigger_pressure(tmp_path, component):
    session = vram.Session(
        ["java", "Main", "--fml.fmlVersion", "4.0"], sample(tmp_path), tmp_path, {}, Job("sample")
    )
    session.ready = True
    session.schedule.active = True
    for n in range(100):
        session.tick(session.started + 1000 + 30 * n, [], {"total": 256, "game": 220, "used": 243})
    assert not session.request.exists()


def test_gpu_toggle_independent_persistence(tmp_path):
    svc = Service(tmp_path / "data", tmp_path / "empty")
    cfg = svc.lib.config.copy()
    assert cfg["vramCleanup"]
    svc.dispatch("settings", dict(cfg, vramCleanup=False))
    restored = Service(svc.lib.data, tmp_path / "empty")
    assert not restored.lib.config["vramCleanup"] and restored.lib.config["shaderCleanup"]
    with pytest.raises(ValueError):
        svc.dispatch("settings", dict(cfg, vramCleanup="true"))
