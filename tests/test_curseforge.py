import hashlib
import json
import os

import pytest

from cottonap import cfpack, curseforge, market
from cottonap.service import Cancelled, Job, Service
from tests.cf_fixture import FakeAPI, archive, manifest


@pytest.fixture
def context(tmp_path, monkeypatch):
    fake = FakeAPI()
    monkeypatch.setattr(market, "session", lambda: fake)
    monkeypatch.setattr("cottonap.cfkey.environment", lambda: "fake-integration-key")
    service = Service(tmp_path / "state", tmp_path / "external")
    service.dispatch("create", {"name": "Test", "mc": "1.21.1", "loader": "neoforge"})
    inst = next(iter(service.lib.instances.values()))
    return service, inst, fake


def test_search_filters_and_file_selection(context):
    s, i, f = context
    client = s.curse()
    assert client.search("mod", "light", i.mc, i.loader, "412", 18, "downloads")["hits"][0]["id"] == "1"
    assert f.calls[-1][2] == {
        "gameId": 432,
        "classId": 6,
        "searchFilter": "light",
        "pageSize": 18,
        "index": 18,
        "categoryId": 412,
        "modLoaderType": 6,
        "sortOrder": "desc",
        "sortField": 6,
        "gameVersion": "1.21.1",
    }
    assert client.search("modpack", "Island", loader="fabric")["hits"][0]["id"] == "4"
    assert "modLoaderType" not in f.calls[-1][2]
    assert f.calls[-1][2]["classId"] == 4471
    assert client.options("1", "mod", "1.21.1", "fabric") == []
    assert client.options("1", "mod", i.mc, i.loader)[0]["id"] == "100"
    assert client.categories("mod")[0]["id"] == "412"
    f.files[400]["isServerPack"] = True
    assert not client.options(4, "modpack")


def test_recursive_plan_install_reenable_and_repair(context):
    s, i, f = context
    cf = s.curse()
    plan = cf.plan(s.lib.mods(i), 1, 100)
    assert [m["project"] for m in plan] == [1, 2, 3]
    f.redirect = True
    market.apply_plan(s.lib, i, plan, Job("download"), cf.key)
    assert len(s.lib.mods(i).enabled) == 3
    assert ("mediafilez.forgecdn.net", False) in f.downloads
    assert not any(host != "edge.forgecdn.net" and has_key for host, has_key in f.downloads)
    first = f.files[100]["fileName"]
    last = f.files[300]["fileName"]
    assert s.lib.mods(i).entries[first]["source"]["provider"] == "curseforge"
    s.lib.mods(i).edit("toggle", files=[last], enabled=False)
    f.downloads.clear()
    plan = cf.plan(s.lib.mods(i), repair=first)
    assert plan[-1]["present"] == last and not plan[-1]["enabled"]
    market.apply_plan(s.lib, i, plan, Job("enable"), cf.key)
    assert len(s.lib.mods(i).enabled) == 3
    assert not f.downloads


def test_fingerprint_localized_file_and_sha1(context):
    s, i, f = context
    name = "本地中文名.jar"
    (i.mods / name).write_bytes(f.blobs[100])
    plan = s.curse().plan(s.lib.mods(i), repair=name)
    assert plan[0]["present"] == name
    assert f.calls[0][1] == "fingerprints/432"
    f.files[100]["hashes"][0]["value"] = "0" * 40
    with pytest.raises(ValueError, match="完全匹配"):
        s.curse().plan(s.lib.mods(i), repair=name)


def test_incompatible_and_wrong_game(context):
    s, i, f = context
    cf = s.curse()
    f.files[100]["dependencies"].append({"modId": 3, "relationType": 5})
    with pytest.raises(ValueError, match="不兼容"):
        cf.plan(s.lib.mods(i), 1, 100)
    f.files[300]["gameVersions"] = ["Fabric", "1.21.1"]
    with pytest.raises(ValueError, match="匹配的前置"):
        cf.plan(s.lib.mods(i), 1, 100)
    with pytest.raises(ValueError, match="不匹配"):
        cf.plan(s.lib.mods(i), 1, 200)


def test_bad_download_no_partial_install(context):
    s, i, f = context
    cf = s.curse()
    rows = cf.plan(s.lib.mods(i), 1, 100)
    f.blobs[300] = b"x" * len(f.blobs[300])
    with pytest.raises(ValueError, match="文件校验失败"):
        market.apply_plan(s.lib, i, rows, Job("download"), cf.key)
    assert s.lib.mods(i).enabled == set()


def test_no_distribution_manual_checked(context):
    s, i, f = context
    cf = s.curse()
    f.projects[2]["allowModDistribution"] = False
    rows = cf.plan(s.lib.mods(i), 1, 100)
    assert rows[1]["file"]["manual"]["version"] == "200"
    assert "url" not in rows[1]["file"]
    cf.manual.mkdir()
    local = cf.manual / f.files[200]["fileName"]
    local.write_bytes(b"wrong")
    assert "manual" in cf.plan(s.lib.mods(i), 1, 100)[1]["file"]
    local.write_bytes(f.blobs[200])
    rows = cf.plan(s.lib.mods(i), 1, 100)
    assert rows[1]["file"]["local"] == local
    market.apply_plan(s.lib, i, rows, Job("test"), cf.key)
    assert len(f.downloads) == 2 and len(s.lib.mods(i).enabled) == 3


def test_pack_exact_pins_resourcepacks_and_shaders(context):
    s, original, f = context
    cfpack.install_pack(s.curse(), s.lib, 4, 400, Job("pack"))
    inst = s.lib.instances[s.lib.config["active"]]
    assert inst.key != original.key and inst.loader == "neoforge" and inst.build == "21.1.269"
    assert len(s.lib.mods(inst).enabled) == 3
    assert (inst.game / "config/my-file.json").read_text() == "{}"
    for fid, folder in [(500, "resourcepacks"), (600, "shaderpacks")]:
        assert (inst.game / folder / f.files[fid]["fileName"]).read_bytes() == f.blobs[fid]
    assert not original.files()
    assert ("POST", "mods/files", None) in f.calls and ("POST", "mods", None) in f.calls


def test_pack_manual_or_cancel_no_instance(context):
    s, i, f = context
    f.files[200]["downloadUrl"] = None
    job = Job("restricted")
    with pytest.raises(ValueError, match="官网"):
        cfpack.install_pack(s.curse(), s.lib, 4, 400, job)
    assert job.view["manual"][0]["name"] == f.files[200]["fileName"]
    assert list(s.lib.instances) == [i.key]
    job.cancel.set()
    with pytest.raises(Cancelled):
        cfpack.install_pack(s.curse(), s.lib, 4, 400, job)
    assert list(s.lib.instances) == [i.key]


@pytest.mark.parametrize(
    "path", ["settings/../../evil", "settings/C:/evil.txt", "settings/config/file.txt:stream"]
)
def test_bad_override(context, tmp_path, path):
    s, i, f = context
    zipfile = tmp_path / "bad.zip"
    zipfile.write_bytes(archive({"manifest.json": json.dumps(manifest()), path: "oops"}))
    with pytest.raises(ValueError):
        cfpack.import_pack(s.curse(), s.lib, zipfile, Job("pack"))
    assert list(s.lib.instances) == [i.key] and not f.downloads


def test_official_key_not_leaked(context):
    s, _i, f = context
    assert "fake-integration-key" not in json.dumps(s.state())
    f.status = 403
    r = s.call("cf_configure", {"value": "fake-integration-key"})
    assert not r["ok"] and "fake-integration-key" not in str(r)
    assert not s.cfkeys.path.exists()
    f.status = 429
    assert "频繁" in s.call("search", {"source": "curseforge", "kind": "mod"})["error"]


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI")
def test_encrypted_key(context):
    s, _i, _f = context
    result = s.call("cf_configure", {"value": "fake-integration-key"})
    assert result["ok"] and result["value"]["curseforge"] == "saved"
    assert b"fake-integration-key" not in s.cfkeys.path.read_bytes()
    assert s.cfkeys.read() == "fake-integration-key"
    s.call("cf_configure", {"clear": True})
    assert not s.cfkeys.path.exists()


def test_untrusted_file_url(context):
    s, i, f = context
    f.files[200]["downloadUrl"] = "https://edge.forgecdn.net@bad.invalid/files/200/1/test.jar"
    with pytest.raises(ValueError, match="下载地址"):
        s.curse().plan(s.lib.mods(i), 1, 100)
    assert not f.downloads


def test_official_website_links():
    assert (
        curseforge.webpage("file", "mod", "jei", "123")
        == "https://www.curseforge.com/minecraft/mc-mods/jei/download/123"
    )
    assert "class=modpacks" in curseforge.webpage("search", "modpack", query="A B")
    with pytest.raises(ValueError):
        curseforge.webpage("file", "mod", "../../invalid", "123")


def test_multi_repair_pins_and_deduplicates(context):
    s, i, f = context
    (i.mods / "one.jar").write_bytes(f.blobs[100])
    (i.mods / "two.jar").write_bytes(f.blobs[200])
    c = s.curse()
    rows = c.plan(s.lib.mods(i), repair=["one.jar", "two.jar"])
    assert len(rows) == 3
    assert [r["project"] for r in rows if r["root"]] == [1, 2]
    assert len([call for call in f.calls if call[1] == "fingerprints/432"]) == 1
    market.apply_plan(s.lib, i, rows, Job("test"), c.key)
    assert len(f.downloads) == 1 and len(s.lib.mods(i).enabled) == 3


def test_installed_local_credentials_not_forwarded(monkeypatch):
    from cottonap import cfkey

    monkeypatch.setenv("CURSEFORGE_API_KEY", "fake-local-secret")
    monkeypatch.setattr(cfkey, "_inherited", {})
    cfkey.isolate_credentials()
    assert "CURSEFORGE_API_KEY" not in os.environ
    assert cfkey._inherited["CURSEFORGE_API_KEY"] == "fake-local-secret"


def test_no_key_search_dependencies_and_pack(context, monkeypatch):
    s, i, f = context
    f.mirror = True
    monkeypatch.setattr("cottonap.cfkey.environment", lambda: "")
    s.curse().validate()
    assert s.state()["curseforge"] == "none"
    for q in ["light", "1", "https://www.curseforge.com/minecraft/mc-mods/lighthouse"]:
        assert (
            s.dispatch("search", {"source": "curseforge", "kind": "mod", "query": q})["hits"][0]["id"] == "1"
        )
    assert (
        s.dispatch("search", {"source": "curseforge", "kind": "modpack", "query": "Island"})["hits"][0]["id"]
        == "4"
    )
    versions = s.dispatch(
        "versions", {"source": "curseforge", "project": "1", "kind": "mod", "mc": i.mc, "loader": i.loader}
    )
    plan = s.dispatch(
        "plan", {"source": "curseforge", "project": "1", "version": versions[0]["id"], "key": i.key}
    )
    assert len(plan["items"]) == 3
    c = s.curse()
    rows = s.plans[plan["token"]][1]
    assert rows[0]["file"]["downloads"][1].startswith("https://mod.mcimirror.top/files/")
    market.apply_plan(s.lib, i, rows, Job("test"))
    first = f.files[100]["fileName"]
    assert len(c.plan(s.lib.mods(i), repair=[first])) == 3
    cfpack.install_pack(c, s.lib, 4, 400, Job("pack"))
    assert len(s.lib.instances) == 2
    assert f.downloads and not any(key for _, key in f.downloads)


def test_no_key_restricted_stays_manual(context):
    s, i, f = context
    f.mirror = True
    f.projects[1]["allowModDistribution"] = False
    c = curseforge.Client("", s.lib.data)
    record = c.plan(s.lib.mods(i), 1, 100)[0]["file"]
    assert record["manual"]["version"] == "100" and "downloads" not in record and "url" not in record


def test_mirror_fallback_does_not_leak_credentials(context, monkeypatch, tmp_path):
    s, i, f = context
    f.mirror = True
    c = curseforge.Client("", s.lib.data)
    entry = c.plan(s.lib.mods(i), 1, 100)[0]["file"]
    original = f.get

    def get(url, **kwargs):
        if url.startswith("https://edge."):
            raise market.requests.ConnectionError()
        return original(url, **kwargs)

    monkeypatch.setattr(f, "get", get)
    market.download(entry, tmp_path / "mod.jar")
    assert f.downloads == [("mod.mcimirror.top", False)]
    assert (tmp_path / "mod.jar").read_bytes() == f.blobs[100]


def test_repair_known_pack_uses_verified_file_ids(context):
    s, i, f = context
    c = s.curse()
    cfpack.install_pack(c, s.lib, 4, 400, Job("test"))
    pack = s.lib.instances[s.lib.config["active"]]
    assert pack.key != i.key
    mods = s.lib.mods(pack)
    f.calls.clear()
    assert len(c.plan(mods, repair=list(mods.files))) == 3
    assert f.calls[0][1] == "mods/files" and all(call[1] != "fingerprints/432" for call in f.calls)
    f.calls.clear()
    first = f.files[100]["fileName"]
    assert c.plan(mods, repair=[first])[0]["id"] == 100
    assert f.calls[0][1] == "mods/1/files/100" and all(call[1] != "fingerprints/432" for call in f.calls)
    mods.files[first].write_bytes(f.blobs[200])
    assert c.identify_many(mods, [first])[0]["id"] == 200
    assert f.calls[-1][1] == "fingerprints/432"


def test_transient_fingerprint_failure_retries(context, monkeypatch):
    s, i, f = context
    (i.mods / "new.jar").write_bytes(f.blobs[100])
    f.status = 502
    monkeypatch.setattr(curseforge.time, "sleep", lambda delay: setattr(f, "status", 200))
    assert s.curse().identify_many(s.lib.mods(i), ["new.jar"])[0]["id"] == 100
    assert [call[1] for call in f.calls] == ["fingerprints/432", "fingerprints/432"]


def test_private_environment_is_not_passed_to_game(monkeypatch):
    from cottonap import cfkey, portable

    monkeypatch.setattr(portable, "_PREVIEWS", (hashlib.sha256(b"preview").hexdigest(),))
    monkeypatch.setattr(cfkey, "_inherited", {})
    name = "PREVIEW_CURSEFORGE_API_KEY"
    monkeypatch.setenv(name, "sample")
    monkeypatch.setenv("UNRELATED_CURSEFORGE_API_KEY", "other")
    cfkey.isolate_credentials()
    assert name not in os.environ
    assert cfkey._inherited[name] == "sample"
    assert os.environ["UNRELATED_CURSEFORGE_API_KEY"] == "other"
