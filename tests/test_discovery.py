from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from cottonap import market, network, runtime, zh
from cottonap.service import Service
from cottonap.portable import data_root, portable_profile


def test_reject_unrelated_profiles(tmp_path):
    base = tmp_path / "Cottonap"
    unrelated = tmp_path / "Other" / "OtherData"
    (unrelated / "presets").mkdir(parents=True)
    (base / "OtherData" / "instances").mkdir(parents=True)
    assert portable_profile(base) == (base / "CottonapData", None)


def test_legacy_and_clean_data(tmp_path, monkeypatch):
    from hashlib import sha256
    from cottonap import portable

    monkeypatch.setattr(portable, "_PREVIEWS", tuple(
        sha256(n.encode()).hexdigest() for n in ("second", "first")
    ))
    base = tmp_path / "Cottonap"
    assert data_root(base) == base / "CottonapData"
    old = tmp_path / "First" / "FirstData"
    old.mkdir(parents=True)
    (old / "settings.json").write_text("{}")
    assert portable_profile(base) == (old, r"Local\FirstLauncherDesktop")
    previous = tmp_path / "Second" / "SecondData"
    (previous / "presets").mkdir(parents=True)
    assert data_root(base) == previous
    local = base / "SecondData"
    (local / "instances").mkdir(parents=True)
    assert data_root(base) == local
    current = base / "CottonapData"
    current.mkdir(parents=True)
    assert data_root(base) == current


@pytest.mark.parametrize(
    "keyword,en",
    [
        ("机械动力", "create"),
        ("钠", "sodium"),
        ("中央厨房", "create central kitchen"),
        ("天空工厂四", "skyfactory 4"),
        ("海洋乐事", "ocean's delight"),
        ("旅行地图", "journeymap"),
        ("农夫乐事", "farmer's delight"),
        ("锂", "lithium"),
        ("合成表", "just enough items"),
        ("暮色", "twilight forest"),
        ("未收录的中文词", "未收录的中文词"),
    ],
)
def test_names(keyword, en):
    assert zh.query(keyword) == en


def test_category_labels_preserve_unknown_and_modrinth():
    assert zh.category("Farming") == "农业"
    assert zh.category("Create") == "机械动力"
    assert zh.category("An unknown label") == "An unknown label"
    hit = {
        "id": "8",
        "slug": "oceans-delight",
        "name": "Ocean's Delight",
        "categories": ["Food", "Addons"],
    }
    token = network.policy.set({"translate": False})
    try:
        for provider, labels in [
            ("curseforge", ["食物", "附属模组"]),
            ("modrinth", ["Food", "Addons"]),
        ]:
            data = zh.discover(lambda **kw: {"hits": [hit.copy()]}, {}, provider, None)
            assert data["hits"][0]["zh"] == "海洋乐事"
            assert data["hits"][0]["categories"] == labels
    finally:
        network.policy.reset(token)


def test_local_and_file_format():
    assert (
        zh.local({"file": "custom.jar", "ids": ["jei"], "name": "example"})
        == "物品管理器"
    )
    assert (
        zh.local(
            {"file": "[个人备注] custom.jar", "ids": ["create"], "name": "Example"}
        )
        == "个人备注"
    )
    row = {
        "project": "x",
        "file": {"filename": "create-1.21.1-6.0.4.jar"},
        "title": "Project",
    }
    assert zh.filename(row) == row["file"]["filename"]
    token = network.policy.set({"fileNames": "chinese"})
    try:
        assert zh.filename(row) == "[机械动力] create-1.21.1-6.0.4.jar"
        row["present"] = "existing.jar"
        assert zh.filename(row) == "create-1.21.1-6.0.4.jar"
    finally:
        network.policy.reset(token)


def test_queries_keep_filter_translation_and_cache_miss():
    hit = {"id": "1", "slug": "create", "name": "Create", "desc": "Current"}

    def search(**args):
        assert args == {
            "query": "create",
            "mc": "1.21.1",
            "loader": "neoforge",
            "kind": "mod",
            "offset": 18,
        }
        return {"hits": [hit.copy()], "total": 28}

    def post(url, **kw):
        assert url.endswith("translate/curseforge") and kw["json"] == {"modids": [1]}
        return SimpleNamespace(
            status_code=200,
            json=lambda: [{"modid": 1, "original": "Current", "translated": "描述"}],
        )

    params = {
        "query": "机械动力",
        "mc": "1.21.1",
        "loader": "neoforge",
        "kind": "mod",
        "offset": 18,
    }
    res = zh.discover(search, params, "curseforge", SimpleNamespace(post=post))
    assert res["hits"][0]["zh"] == "机械动力"
    assert res["hits"][0]["desc"] == "描述"
    hit["desc"] = "Updated"
    assert (
        zh.discover(search, params, "curseforge", SimpleNamespace(post=post))["hits"][
            0
        ]["desc"]
        == "Updated"
    )


def test_distinct_sources_persist(monkeypatch, tmp_path):
    s = Service(tmp_path / "data", tmp_path / "empty")
    monkeypatch.setattr(runtime, "java_paths", lambda *a: {})
    values = {
        "fileSource": "mirror",
        "communitySource": "official",
        "versionSource": "auto",
        "translate": False,
        "downloadThreads": 11,
        "speedLimit": 4,
        "modNames": "file",
        "fileNames": "chinese",
    }
    s.dispatch("settings", {**s.lib.config, **values})
    s2 = Service(s.lib.data, tmp_path / "empty")
    assert all(s2.lib.config[k] == v for k, v in values.items())
    monkeypatch.setattr(s2.cfkeys, "read", lambda: "")
    with pytest.raises(ValueError, match="密钥"):
        s2.curse()
    for field, value in [
        ("fileSource", "untrusted"),
        ("downloadThreads", 90),
        ("speedLimit", -1),
        ("translate", "false"),
    ]:
        assert not s.call("settings", {**s.lib.config, field: value})["ok"]
    assert network.pref("fileSource") == "auto"


def test_sources_and_redirects(monkeypatch):
    url = "https://cdn.modrinth.com/data/test/versions/123/a.jar"
    assert network.urls([url])[0] == url
    token = network.policy.set({"fileSource": "mirror"})
    try:
        assert urlsplit(network.urls([url])[0]).hostname == "mod.mcimirror.top"
        assert network.urls(["https://resources.download.minecraft.net/aa/aaa"])[
            0
        ].endswith("/assets/aa/aaa")
        assert network.urls(["https://site.invalid/test"]) == [
            "https://site.invalid/test"
        ]
        assert not network.public_node("127.0.0.1")
        with pytest.raises(ValueError), market.response("https://unlisted.invalid/jar"):
            pass
        network.policy.set({"fileSource": "official"})
        assert network.urls([url]) == [url]
        assert network.urls(
            ["https://edge.forgecdn.net/files/a", "https://mod.mcimirror.top/files/a"]
        ) == ["https://edge.forgecdn.net/files/a"]
    finally:
        network.policy.reset(token)


def test_manifest_mirror_failure_fallback(monkeypatch):
    paths = []

    def fake(url):
        paths.append(url)
        if len(paths) == 1:
            raise ValueError("no manifest")
        return {"versions": [{"id": "test", "type": "release"}]}

    monkeypatch.setattr(runtime, "get_json", fake)
    token = network.policy.set({"versionSource": "mirror"})
    try:
        assert runtime.releases()[0]["id"] == "test"
        assert paths[0].startswith(network.BMCL) and "mojang.com" in paths[1]
    finally:
        network.policy.reset(token)
