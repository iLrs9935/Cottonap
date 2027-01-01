import hashlib
import json
from zipfile import ZipFile

import pytest

from cottonap import market
from cottonap.library import Library, folder
from cottonap.service import Job, Service


def jar(file, mod_id, version="1", deps=None):
    with ZipFile(file, "w") as z:
        z.writestr(
            "fabric.mod.json",
            json.dumps({"id": mod_id, "name": mod_id, "version": version, "depends": deps or {}}),
        )
    return file


@pytest.fixture()
def context(tmp_path):
    lib = Library(tmp_path / "state", tmp_path / "external")
    stage = tmp_path / "stage"
    (stage / "game/mods").mkdir(parents=True)
    key = lib.publish(stage, "测试", "1.21.1", "fabric")
    inst = lib.instances[key]
    jar(inst.mods / "foo.jar", "foo", deps={"bar": "*", "minecraft": "1.21.1"})
    jar(inst.mods / "bar.jar.disabled", "bar")
    return lib, inst


def test_preset_switch_and_persistence(context):
    lib, inst = context
    m = lambda: lib.mods(inst)
    assert m().entries["foo.jar"]["missing"] == ["bar"]
    m().edit("copy", "第二套")
    m().edit("toggle", files=["bar.jar"], enabled=True)
    m().edit("category", "常用", ["foo.jar"])
    assert m().entries["foo.jar"]["missing"] == []
    m().edit("switch", "默认预设")
    assert m().enabled == {"foo.jar"}
    assert (inst.mods / "bar.jar.disabled").is_file()
    assert m().entries["foo.jar"]["category"] == "常用"
    m().edit("switch", "第二套")
    assert Library(lib.data, inst.root).mods(inst).enabled == {"foo.jar", "bar.jar"}
    m().edit("empty", "空")
    assert not m().enabled
    m().edit("switch", "默认预设")
    m().edit("remove", files=["foo.jar"])
    assert len(list((inst.game / "Cottonap-Removed").rglob("foo.jar"))) == 1
    m().edit("switch", "第二套")
    assert m().enabled == {"bar.jar"}


def test_pcl_ban(context):
    lib, inst = context
    inst.local = True
    lib.mods(inst).edit("toggle", files=["foo.jar"])
    assert (inst.mods / "foo.jar.ban").is_file()
    lib.mods(inst).edit("toggle", files=["foo.jar"], enabled=True)
    assert (inst.mods / "foo.jar").is_file()


def test_installed_replacement_and_rollback(context, tmp_path):
    lib, inst = context
    lib.mods(inst).edit("copy", "新")
    newer = jar(tmp_path / "foo2.jar", "foo", "2")
    lib.mods(inst).install([(newer, {})])
    assert lib.mods(inst).enabled == {"foo2.jar"}
    with pytest.raises(ValueError):
        lib.mods(inst).edit("toggle", files=["foo.jar"], enabled=True)
    lib.mods(inst).edit("switch", "默认预设")
    assert lib.mods(inst).enabled == {"foo.jar"}
    other = jar(tmp_path / "other.jar", "other")
    bad = tmp_path / "bad.jar"
    bad.write_bytes(b"invalid")
    with pytest.raises(ValueError):
        lib.mods(inst).install([(other, {}), (bad, {})])
    assert not (inst.mods / "other.jar").exists()
    assert lib.mods(inst).enabled == {"foo.jar"}


def test_toggle_rollback(context, monkeypatch):
    lib, inst = context

    def broken(*args):
        raise PermissionError()

    monkeypatch.setattr("cottonap.library.save", broken)
    with pytest.raises(PermissionError):
        lib.mods(inst).edit("empty", "其他")
    assert (inst.mods / "foo.jar").is_file()


@pytest.mark.parametrize(
    "name",
    [
        "../config",
        "/absolute",
        "C:/data",
        "../outside.jar",
        "program.exe:stream",
        "NUL.txt",
        "a\\b",
        "a/./b",
        "a//b",
        "a /abc",
    ],
)
def test_safe_path(tmp_path, name):
    with pytest.raises(ValueError):
        folder(tmp_path, name)


def pack(path, overrides, files=None):
    with ZipFile(path, "w") as z:
        z.writestr(
            "modrinth.index.json",
            json.dumps(
                {
                    "game": "minecraft",
                    "name": "独立包",
                    "formatVersion": 1,
                    "dependencies": {"minecraft": "1.21.1", "fabric-loader": "0.16.5"},
                    "files": files or [],
                }
            ),
        )
        for key, val in overrides.items():
            z.writestr(key, val)
    return path


def test_pack_separation(context, tmp_path):
    lib, original = context
    f = pack(
        tmp_path / "test.mrpack",
        {
            "overrides/config/test.txt": "a",
            "client-overrides/config/test.txt": "b",
            "server-overrides/log.txt": "wrong",
        },
        [{"env": {"client": "unsupported"}}],
    )
    market.import_pack(lib, f, Job("test"))
    inst = lib.instances[lib.config["active"]]
    assert (inst.game / "config/test.txt").read_text() == "b"
    assert inst.build == "0.16.5" and inst.game != original.game
    assert not (original.game / "config/test.txt").exists()
    assert not (inst.game / "log.txt").exists()


def test_pack_escape(context, tmp_path):
    lib, inst = context
    f = pack(tmp_path / "bad.mrpack", {"overrides/../../escape.txt": "a"})
    with pytest.raises(ValueError):
        market.import_pack(lib, f, Job("test"))
    assert list(lib.instances) == [inst.key]
    assert not list(tmp_path.rglob("escape.txt"))


def test_hash_and_cancellation(tmp_path, monkeypatch):
    class Fake:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def iter_content(self, chunk):
            yield b"foo"

    monkeypatch.setattr(market, "response", lambda u: Fake())
    path = tmp_path / "dl"
    data = {"url": "https://cdn.modrinth.com/x", "size": 3, "hashes": {"sha1": "bad"}}
    with pytest.raises(ValueError):
        market.download(data, path)
    assert not path.exists()
    data["hashes"]["sha1"] = hashlib.sha1(b"foo").hexdigest()
    market.download(data, path)
    assert path.read_bytes() == b"foo"
    job = Job("test")
    job.cancel.set()
    with pytest.raises(Exception, match="Cancelled|^$"):
        market.download(data, tmp_path / "other", job.check)
    assert not (tmp_path / "other").exists()


def test_recursive_plan_cycles_and_exact_pins(context, monkeypatch):
    lib, inst = context

    def version(key, deps, loader="fabric"):
        return {
            "name": key,
            "project_id": key[0],
            "id": key,
            "version_number": "1",
            "loaders": [loader],
            "game_versions": ["1.21.1"],
            "dependencies": [
                {"project_id": p[0], "version_id": p, "dependency_type": "required"} for p in deps
            ],
            "files": [{"primary": True, "size": 5, "filename": key + ".jar", "hashes": {"sha1": "123"}}],
        }

    items = {"a1": version("a1", ["b1"]), "b1": version("b1", ["c1", "a1"]), "c1": version("c1", [])}
    items["a1"]["dependencies"].append({"dependency_type": "optional", "project_id": "opt"})
    monkeypatch.setattr(market, "api", lambda path, **kw: items[path.split("/")[-1]])
    monkeypatch.setattr(market, "versions", lambda *a: [])
    assert [i["id"] for i in market.plan(lib.mods(inst), "a1")] == ["a1", "b1", "c1"]
    items["c1"] = version("c1", [], "forge")
    with pytest.raises(ValueError, match="不兼容"):
        market.plan(lib.mods(inst), "a1")


def test_api_rejects_unknown_and_arbitrary_import(tmp_path):
    service = Service(tmp_path / "data", tmp_path / "external")
    assert not service.call("import_jars", {"files": ["foo"]})["ok"]
    assert not service.call("unsafe", {})["ok"]
    assert service.call("state", {})["ok"]
