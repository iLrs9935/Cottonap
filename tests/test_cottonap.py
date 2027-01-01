"""Regression coverage for Cottonap's instance boundaries, skins and public updater."""

import hashlib
import json
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
from PIL import Image

from cottonap import appearance, cfpack, curseforge, market, resources, runtime, updates
from cottonap.service import Job, Service


@pytest.fixture
def instance(tmp_path):
    svc = Service(tmp_path / "profile", tmp_path / "game")
    svc.dispatch("create", {"name": "Test", "mc": "1.21.1", "loader": "fabric"})
    return svc, svc.lib.instances[svc.lib.config["active"]]


def png(size=(64, 64)):
    raw = BytesIO()
    Image.new("RGBA", size, "#daa086").save(raw, format="PNG")
    return raw.getvalue()


def test_skin_validation_and_backups(instance):
    svc, inst = instance
    for raw in (b"bad PNG", png((64, 48)), b" " * (appearance.MAX_PNG + 1)):
        with pytest.raises(ValueError):
            appearance.skin(raw)
    path = appearance.config(inst)
    path.parent.mkdir(parents=True, exist_ok=True)
    original = {
        "loadlist": [{"name": "Other", "tag": 2}, {"name": "LittleSkin", "keep": True}],
        "cache": 7,
    }
    path.write_text(json.dumps(original))
    appearance.priority(inst, "LittleSkin", "Player")
    data = appearance.sources(inst)
    assert data["cache"] == 7 and data["loadlist"][1] == original["loadlist"][0]
    first = data["loadlist"][0]
    assert first["root"] == "https://littleskin.cn/csl/" and first["keep"]
    assert json.loads(next(path.parent.glob("*.bak")).read_bytes()) == original
    appearance.priority(inst, "LocalSkin", "Player", png((64, 32)), "default")
    appearance.priority(inst, "LocalSkin", "Player", png(), "slim")
    assert len(list(appearance.local_skin(inst, "Player").parent.glob("*.bak"))) == 1
    assert appearance.sources(inst)["loadlist"][0]["model"] == "slim"
    summary = svc.dispatch("appearance", {"key": inst.key})
    assert (
        summary["preview"].startswith("data:image/png;base64,")
        and summary["priority"] == "LocalSkin"
    )
    with pytest.raises(ValueError):
        appearance.local_skin(inst, "../Player")
    path.write_bytes(b"broken")
    with pytest.raises(ValueError):
        appearance.priority(inst, "Mojang", "Player")
    assert path.read_bytes() == b"broken"


def test_official_skin_requires_identity_and_confirmation(instance, monkeypatch):
    svc, inst = instance
    seen = []

    def request(url, **opts):
        seen.append((url, opts))
        return SimpleNamespace(status_code=204)

    monkeypatch.setattr(appearance.requests, "post", request)
    monkeypatch.setattr(appearance.requests, "delete", request)
    options = {"action": "upload", "variant": "classic", "player": "Player"}
    with pytest.raises(ValueError):
        svc.dispatch("skin_profile", options)
    svc.account = {"name": "Player", "access_token": "fixture"}
    svc.pending_skin = png()
    with pytest.raises(ValueError):
        svc.dispatch("skin_profile", options)
    with pytest.raises(ValueError):
        svc.dispatch("skin_profile", dict(options, confirm=True, player="Someone"))
    assert not seen
    assert svc.dispatch("skin_profile", dict(options, confirm=True))
    assert seen[0][0] == appearance.PROFILE + "/skins"
    assert seen[0][1]["data"] == {"variant": "classic"}
    assert seen[0][1]["allow_redirects"] is False
    assert svc.dispatch("skin_profile", dict(options, action="reset", confirm=True))
    assert seen[1][0] == appearance.PROFILE + "/skins/active"
    assert not appearance.config(inst).exists()


def test_ysm_roundtrip_and_import(instance, tmp_path):
    svc, inst = instance
    config = inst.game / "config/yes_steve_model-common.toml"
    config.parent.mkdir(exist_ok=True)
    original = b"[general]\r\nDisableSelfModel = false # keep\r\nExtra = 2\r\n"
    config.write_bytes(original)
    appearance.set_flags(inst, {"DisableSelfModel": True})
    assert config.read_bytes() == original.replace(b"false", b"true")
    assert next(config.parent.glob("*.bak")).read_bytes() == original
    for invalid in [
        {"DisableSelfModel": 1},
        {"Extra": True},
        {"DisableOtherModel": True},
    ]:
        with pytest.raises(ValueError):
            appearance.set_flags(inst, invalid)
    model = tmp_path / "test.ysm"
    model.write_bytes(b"example")
    appearance.import_model(inst, model)
    with pytest.raises(ValueError):
        appearance.import_model(inst, model)
    archive = tmp_path / "archive.zip"
    for filename in ("a.txt", "../model.ysm"):
        with ZipFile(archive, "w") as z:
            z.writestr(filename, b"example")
        with pytest.raises(ValueError):
            appearance.import_model(inst, archive)
    with ZipFile(archive, "w") as z:
        z.writestr("example/ysm.json", "{}")
    appearance.import_model(inst, archive)
    view = svc.dispatch("appearance", {"key": inst.key})
    assert view["models"] == ["archive.zip", "test.ysm"]
    assert view["flags"] == {"DisableSelfModel": True}


@pytest.mark.parametrize(
    "extra", ["../escape.dat", "file.exe", "a/link.lnk", "a/mod.jar", "world/level.dat"]
)
def test_map_refuses_unsafe_or_multiple_worlds(tmp_path, extra):
    archive = tmp_path / "map.zip"
    with ZipFile(archive, "w") as z:
        z.writestr("map/level.dat", "ok")
        z.writestr("map/" + extra, "unsafe")
    stage = tmp_path / "stage"
    stage.mkdir()
    with ZipFile(archive) as z, pytest.raises(ValueError):
        resources.unpack_world(z, stage, Job("map"))
    assert not (tmp_path / "escape.dat").exists()


def test_datapacks_require_valid_world_and_compatible_version(instance, monkeypatch):
    _, inst = instance
    with pytest.raises(ValueError):
        resources.target(inst, "datapack", "../bad")
    world = inst.game / "saves/Meadow"
    world.mkdir(parents=True)
    with pytest.raises(ValueError):
        resources.target(inst, "datapack", "Meadow")
    (world / "level.dat").write_bytes(b"fixture")
    assert resources.worlds(inst) == ["Meadow"]
    metadata = {
        "project_id": "p",
        "game_versions": ["1.20.1"],
        "loaders": ["datapack"],
        "files": [{"primary": True, "filename": "sample.zip"}],
    }
    monkeypatch.setattr(market, "api", lambda *a, **kw: metadata)

    def download(file, target, check, auth):
        with ZipFile(target, "w") as z:
            z.writestr("pack.mcmeta", "{}")
            z.writestr("data/example/ok.json", "{}")

    monkeypatch.setattr(market, "download", download)
    args = {
        "project": "p",
        "version": "v",
        "source": "modrinth",
        "kind": "datapack",
        "world": "Meadow",
    }

    def install():
        return resources.install(inst, args, Job("test"), None, lambda i: None)

    with pytest.raises(ValueError, match="版本"):
        install()
    metadata["game_versions"] = [inst.mc]
    assert install().endswith("sample.zip")
    assert (world / "datapacks/sample.zip").is_file()
    with pytest.raises(ValueError, match="未覆盖"):
        install()


@pytest.mark.parametrize("loader", ["forge", "neoforge", "fabric", "quilt"])
def test_both_providers_filter_projects_and_versions(tmp_path, monkeypatch, loader):
    calls = []

    def mr(path, **params):
        calls.append(params)
        return {"hits": [], "total_hits": 0} if path == "search" else []

    monkeypatch.setattr(market, "api", mr)
    market.search("mod", mc="1.20.1", loader=loader)
    market.options("some-project", "mod", "1.20.1", loader)
    assert ["versions:1.20.1"] in json.loads(calls[0]["facets"])
    assert ["categories:" + loader] in json.loads(calls[0]["facets"])
    assert json.loads(calls[1]["game_versions"]) == ["1.20.1"]
    assert json.loads(calls[1]["loaders"]) == [loader]
    client = curseforge.Client("", tmp_path)
    calls.clear()

    def cf(path, params):
        calls.append(params)
        return {"data": []}

    monkeypatch.setattr(client, "request", cf)
    client.search("mod", mc="1.20.1", loader=loader)
    client.options("123", "mod", "1.20.1", loader)
    assert len(calls) == 2
    for p in calls:
        assert (
            p["gameVersion"] == "1.20.1"
            and p["modLoaderType"] == curseforge.LOAD[loader]
        )


def release_data():
    tag = "v19.2.3"
    name = "Cottonap-19.2.3-win64.zip"
    return {
        "tag_name": tag,
        "assets": [
            {
                "name": name,
                "browser_download_url": updates.HOME
                + "/releases/download/"
                + tag
                + "/"
                + name,
                "digest": "sha256:" + hashlib.sha256(b"zip").hexdigest(),
                "size": 3,
            }
        ],
    }


def test_stable_update_only():
    data = release_data()
    for changes in [{"tag_name": "v2.4.0-beta"}, {"draft": True}, {"prerelease": True}]:
        with pytest.raises(ValueError):
            updates.release(dict(data, **changes))
    assert updates.release(data)["newer"]
    data["assets"][0]["browser_download_url"] = "https://example.org/untrusted.zip"
    assert "asset" not in updates.release(data)


def test_update_fallback_crosscheck_and_integrity(tmp_path, monkeypatch):
    result = updates.release(release_data())
    updater = updates.Updater()

    def fetch(prefix):
        if not prefix:
            raise ValueError
        return dict(result, via="mirror")

    monkeypatch.setattr(updates, "fetch", fetch)
    updater._check("auto")
    assert updater.view["via"] == "mirror" and updater.view["status"] == "ready"

    def save():
        return updater.download(tmp_path, "mirror", Job("test"))

    with pytest.raises(ValueError, match="验证版本"):
        save()
    monkeypatch.setattr(updates, "fetch", lambda prefix: dict(result, sha="0" * 64))
    with pytest.raises(ValueError, match="不一致"):
        save()
    monkeypatch.setattr(updates, "fetch", lambda prefix: result)

    class Response:
        payload = b"bad"

        def __init__(self, url, **kwargs):
            self.url = url

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        def iter_content(self, size):
            yield self.payload

    monkeypatch.setattr(updates.requests, "get", Response)
    with pytest.raises(ValueError, match="校验"):
        save()
    assert not list((tmp_path / "updates").iterdir())
    Response.payload = b"zip"
    assert result["file"] in save()
    assert (tmp_path / "updates" / result["file"]).read_bytes() == b"zip"
    with pytest.raises(ValueError, match="未覆盖"):
        save()


def test_no_new_vanilla_instances_or_background_downloads(instance, monkeypatch):
    svc, inst = instance
    monkeypatch.setattr(
        runtime, "releases", lambda: pytest.fail("unexpected game download")
    )
    before = set(svc.lib.instances)
    with pytest.raises(ValueError, match="纯原版"):
        svc.dispatch(
            "create",
            {"name": "plain", "loader": "vanilla", "mc": "1.21.1", "prepare": True},
        )
    assert set(svc.lib.instances) == before
    inst.loader = "vanilla"
    for action in ["prepare", "launch"]:
        with pytest.raises(ValueError, match="纯原版"):
            svc.dispatch(action, {"key": inst.key})
    for prepare in [runtime.prepare, runtime.prepare_base]:
        with pytest.raises(ValueError, match="纯原版"):
            prepare(svc.lib, inst, Job("test"))
    assert not svc.jobs
    inst.version = "1.21.1"
    monkeypatch.setattr(svc, "start", lambda name, run: "existing")
    assert svc.dispatch("launch", {"key": inst.key}) == "existing"


def test_reject_packs_without_a_loader(instance, tmp_path):
    svc, inst = instance
    with pytest.raises(ValueError, match="未声明模组加载器"):
        cfpack.layout(
            {
                "manifestType": "minecraftModpack",
                "manifestVersion": 1,
                "minecraft": {"version": inst.mc, "modLoaders": []},
            }
        )
    path = tmp_path / "plain.mrpack"
    with ZipFile(path, "w") as z:
        z.writestr(
            "modrinth.index.json",
            json.dumps(
                {
                    "formatVersion": 1,
                    "game": "minecraft",
                    "dependencies": {"minecraft": inst.mc},
                    "files": [],
                }
            ),
        )
    with pytest.raises(ValueError, match="未声明模组加载器"):
        market.import_pack(svc.lib, path, Job("pack"))
    assert len(svc.lib.instances) == 1


@pytest.mark.parametrize(
    "mod_id", ["customskinloader", "custom_skin_loader", "customskinloader-bootstrap"]
)
@pytest.mark.parametrize("enabled", [True, False])
def test_csl_id_from_mod_metadata_not_filename(instance, mod_id, enabled):
    svc, inst = instance
    name = "renamed.jar" if enabled else "renamed.jar.disabled"
    with ZipFile(inst.mods / name, "w") as jar:
        jar.writestr(
            "fabric.mod.json",
            json.dumps(
                {
                    "schemaVersion": 1,
                    "id": mod_id,
                    "name": "Skin Loader",
                    "version": "15.2",
                }
            ),
        )
    view = svc.dispatch("appearance", {"key": inst.key})
    assert view["csl"] == ("enabled" if enabled else "disabled")
    assert view["ysm"] == "missing"
