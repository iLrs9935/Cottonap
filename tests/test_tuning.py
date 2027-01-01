import pytest

from cottonap import runtime, tuning
from cottonap.library import save
from cottonap.service import Service


@pytest.fixture
def launcher(tmp_path, monkeypatch):
    data = tmp_path / "data"
    root = tmp_path / "game"
    save(data / "settings.json", {"ram": 10240})
    s = Service(data, root)
    monkeypatch.setattr(tuning, "physical", lambda: (32768, 20000))
    monkeypatch.setattr(runtime, "java_paths", lambda data: {})
    s.dispatch("create", {"name": "Test", "mc": "1.21.1", "loader": "neoforge"})
    return s, next(iter(s.lib.instances.values()))


def test_upgrade_and_persistence(launcher):
    s, i = launcher
    cfg = s.lib.config
    assert cfg["ramAuto"] and cfg["ram"] == 10240
    assert s.state()["instances"][0]["heap"]["maximum"] == 4096
    s.dispatch("settings", dict(cfg, ramAuto=False))
    restored = Service(s.lib.data, i.root)
    assert restored.dispatch("heap", {"key": i.key})["maximum"] == 10240
    restored.dispatch("settings", dict(cfg, ramAuto=True))
    assert restored.lib.config["ram"] == 10240
    assert restored.dispatch("heap", {"key": i.key})["maximum"] == 4096
    for patch in ({"ramAuto": "yes"}, {"ramAuto": False, "ram": 90000}):
        with pytest.raises(ValueError):
            restored.dispatch("settings", dict(cfg, **patch))


def test_estimate():
    def large(free):
        return tuning.estimate(21, "neoforge", 444, 32768, free)

    assert large(18000)["maximum"] == 11776
    assert large(7200)["maximum"] == 4096
    assert large(7200)["limited"]
    assert large(300)["warning"] and large(300)["maximum"] == 1024
    assert tuning.estimate(8, "vanilla", 0, 8192, 6000)["maximum"] == 2048
    assert tuning.estimate(21, "fabric", 100, 32768, 24000, pack=8192)["maximum"] == 8192
    assert tuning.estimate(21, "fabric", 10000, 131072, 90000)["maximum"] == 16384


def test_command_rechecks_free_memory_and_enabled_mods(launcher, monkeypatch):
    s, i = launcher

    def args(vid, root, opts):
        return ["java"] + opts["jvmArguments"] + ["-Xmx42G", "-Xms1024m", "example.Main"]

    monkeypatch.setattr(runtime.mc.command, "get_minecraft_command", args)

    def jvm():
        cmd = runtime.command(s.lib, i, "java")
        assert len([arg for arg in cmd if arg.startswith(("-Xms", "-Xmx"))]) == 2
        return cmd[1:3]

    assert jvm() == ["-Xms1024M", "-Xmx4096M"]
    (i.mods / "one.jar.disabled").touch()
    assert jvm() == ["-Xms1024M", "-Xmx4096M"]
    (i.mods / "two.jar").touch()
    assert jvm() == ["-Xms1024M", "-Xmx4608M"]
    save(i.game.parent / "recommended-memory.json", 8192)
    assert jvm() == ["-Xms2048M", "-Xmx8192M"]
    monkeypatch.setattr(tuning, "physical", lambda: (16384, 4864))
    assert jvm() == ["-Xms512M", "-Xmx2816M"]
    s.lib.config.update(ramAuto=False, ram=6144)
    assert jvm() == ["-Xms1024M", "-Xmx6144M"]
