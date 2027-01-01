"""Synthetic sources exercise the updater without checking upstream tables into the repository."""

import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
import requests

from cottonap import catalog, catalog_sync, network, zh
from cottonap.service import Service
from tests.test_launcher import jar


def tables(title="青色试验台"):
    return {
        "wiki": (
            f"\nbench@worktop|{title} (Aqua Bench)¨@fabric-worktop|试验台织物版*\n"
            "both@|旅行/行走*\n@only-mr|仅右侧*\nonly-cf|仅左侧*\nno-name\n"
            "001002003004005"
        ).encode(),
        "mod": (
            f"# synthetic data\n2,bench,worktop,{title},Aqua Bench,AB,odd_id;shared\n"
            "12,marble,marble,大理石,Marble,,shared;rocks\n"
            "13,coffee,coffee,Coffee Shop,,,coffee\n"
            "14,,,本地工具,Tools\\, Plus,,unique_tool\n"
        ).encode(),
        "modpack": "2,bench,worktop,碧蓝群岛,Aqua Pack,AP\n".encode(),
    }


@pytest.fixture(autouse=True)
def minimum(monkeypatch):
    monkeypatch.setattr(catalog, "MINIMUM", dict.fromkeys(catalog_sync.PATHS, 1))


def build():
    return catalog.Index({k: catalog.parse(k, v) for k, v in tables().items()})


@pytest.fixture
def index():
    value = build()
    token = catalog.current.set(value)
    try:
        yield value
    finally:
        catalog.current.reset(token)


def test_wiki_platforms_and_export_ids(index):
    assert index.counts == {"mod": 6, "modpack": 1}
    assert index.match("mod", "curseforge", "bench").number == 2
    assert index.match("mod", "modrinth", "bench") is None
    assert index.match("mod", "modrinth", "fabric-worktop").number == 2
    assert index.match("mod", "modrinth", "only-cf") is None
    assert index.match("mod", "curseforge", "only-mr") is None
    assert index.match("modpack", "modrinth", "worktop").zh == "碧蓝群岛"
    assert index.find(["Tools, Plus"]).zh == "本地工具"
    assert index.find(["coffee"]) is None
    assert index.find([], ids=["shared"]) is None
    assert index.find([], ids=["ODD_ID"]).zh == "青色试验台"
    assert zh.query("行走") == "both"
    assert zh.query("青色") == "Aqua Bench"
    assert zh.query("碧蓝群岛", "modpack") == "Aqua Pack"
    assert zh.query("Aqua Bench") == "Aqua Bench"
    assert zh.query("本地工具") == "Tools Plus"
    assert zh.query("钠") == "sodium"


def test_alias_and_safe_filename(index):
    item = {"name": "Unknown", "ids": ["odd_id"], "file": "example.jar"}
    label, aliases = zh.local_names(item)
    assert label == "青色试验台" and "Aqua Bench" in aliases and "AB" in aliases
    assert zh.local(dict(item, file="[我写的备注] example.jar")) == "我写的备注"
    row = {"file": {"filename": "mod.jar"}, "title": "Unknown", "slug": "both"}
    token = network.policy.set({"fileNames": "chinese"})
    try:
        assert zh.filename(row) == "[旅行·行走] mod.jar"
    finally:
        network.policy.reset(token)


def test_exact_cf_after_unrelated_hit_and_filtered_modrinth(index):
    calls = []

    def search(**args):
        calls.append(args["query"])
        assert (
            args["mc"] == "1.20.1"
            and args["loader"] == "forge"
            and args["category"] == "3"
        )
        key = {
            "worktop": "worktop",
            "https://www.curseforge.com/minecraft/mc-mods/bench": "bench",
        }.get(args["query"], "other")
        return {"total": 1, "hits": [{"name": "Example", "id": "17", "slug": key}]}

    params = {
        "query": "青色试验台",
        "kind": "mod",
        "mc": "1.20.1",
        "loader": "forge",
        "category": "3",
    }
    token = network.policy.set({"translate": False})
    try:
        for provider, key in [("curseforge", "bench"), ("modrinth", "worktop")]:
            val = zh.discover(search, params, provider, None)
            assert val["hits"][0]["slug"] == key
            assert val["hits"][0]["zh"] == "青色试验台"
            assert val["total"] == 2
        calls.clear()
        zh.discover(search, dict(params, offset=18), "curseforge", None)
        assert calls == ["Aqua Bench"]
    finally:
        network.policy.reset(token)


class Response:
    def __init__(self, raw, status=200):
        self.status_code = status
        self.headers = {"ETag": '"tag"'}
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def iter_content(self, size):
        yield self.raw[:4]
        yield self.raw[4:]


def ready(dic):
    limit = time.monotonic() + 5
    while dic.status()["running"]:
        assert time.monotonic() < limit
        time.sleep(0.01)
    return dic.status()


def install_server(monkeypatch, respond):
    def get(url, *, headers, allow_redirects, stream, timeout):
        assert not allow_redirects and stream and timeout
        assert set(headers) <= {"User-Agent", "If-None-Match"}
        kind = next(
            k for k in catalog_sync.PATHS if url in catalog_sync.origins(k, "auto")
        )
        return respond(kind, url, headers)

    monkeypatch.setattr("cottonap.updates.Updater.check", lambda *args: {})
    monkeypatch.setattr(requests, "get", get)


def test_background_refresh_restart_and_day_interval(tmp_path, monkeypatch):
    now = [1781234567]
    monkeypatch.setattr(catalog_sync.time, "time", lambda: now[0])
    calls = []

    def check(kind, url, headers):
        calls.append(kind)
        if len(calls) > 3:
            assert headers["If-None-Match"] == '"tag"'
            return Response(b"", 304)
        return Response(tables()[kind])

    install_server(monkeypatch, check)
    s = Service(tmp_path, tmp_path / "empty", online_updates=True)
    status = ready(s.dictionary)
    assert status["counts"]["mod"] == 6 and not status["failed"] and len(calls) == 3
    fresh = Service(tmp_path, tmp_path / "empty", online_updates=True)
    assert fresh.dispatch("poll", {})["dictionary"]["counts"] == status["counts"]
    assert len(calls) == 3
    now[0] += catalog_sync.DAY
    fresh.dispatch("poll", {})
    result = ready(fresh.dictionary)
    assert len(calls) == 6 and not result["failed"] and not result["revision"]
    assert result["checked"] != status["checked"]
    assert not fresh.dictionary.start("auto")


def test_partial_failure_keeps_previous_file_and_manual_retry(tmp_path, monkeypatch):
    install_server(monkeypatch, lambda k, *_: Response(tables()[k]))
    d = catalog_sync.Dictionary(tmp_path)
    assert d.start("auto")
    assert ready(d)["revision"] == 1
    saved = d.path("wiki").read_bytes()
    first = d.index

    def broken(kind, *args):
        if kind == "wiki":
            return Response(tables()["wiki"][:-3])
        if kind == "mod":
            return Response(b"<html>empty</html>\n")
        raise requests.Timeout()

    install_server(monkeypatch, broken)
    assert d.start("auto", manual=True)
    assert len(ready(d)["failed"]) == 3 and d.path("wiki").read_bytes() == saved
    assert d.index is first and not d.start("auto")
    install_server(monkeypatch, lambda k, *_: Response(tables("新的译名")[k]))
    assert d.start("auto", manual=True)
    assert ready(d)["revision"] == 2
    assert first.match("mod", "modrinth", "worktop").zh == "青色试验台"
    assert d.index.match("mod", "modrinth", "worktop").zh == "新的译名"
    assert not list(d.root.glob("*.tmp"))


def test_switch_off_manual_mirror_single_worker_and_local_scan(tmp_path, monkeypatch):
    started, release = Event(), Event()
    calls = []

    def server(kind, url, headers):
        calls.append(url)
        if "jsdelivr" in url:
            return Response(b"nothing", 503)
        started.set()
        assert release.wait(3)
        return Response(tables()[kind])

    install_server(monkeypatch, server)
    svc = Service(tmp_path, tmp_path / "empty")
    svc.dispatch(
        "settings", dict(svc.lib.config, autoDictionary=False, communitySource="mirror")
    )
    s = Service(tmp_path, tmp_path / "empty", online_updates=True)
    assert not s.dispatch("poll", {})["dictionary"]["running"] and not calls
    assert s.dispatch("dictionary_update", {})["running"] and started.wait(2)
    try:
        with ThreadPoolExecutor(4) as pool:
            assert not any(
                pool.map(lambda _: s.dictionary.start("mirror", manual=True), range(12))
            )
        assert not s.busy
        assert not s.dictionary.index.counts["mod"]
    finally:
        release.set()
    assert not ready(s.dictionary)["failed"] and len(calls) == 6
    s.dispatch("create", {"name": "Local", "mc": "1.20.1", "loader": "fabric"})
    key = s.lib.config["active"]
    jar(s.lib.instances[key].mods / "odd.jar", "odd_id")
    assert s.dispatch("mods", {"key": key})["items"][0]["zh"] == "青色试验台"
    assert not zh.lookup("odd_id")
    assert not s.call("settings", dict(s.lib.config, autoDictionary="yes"))["ok"]


def test_official_only_no_mirror_corruption_and_size_bound(tmp_path, monkeypatch):
    def server(kind, url, headers):
        assert "raw.githubusercontent.com" in url
        return Response(tables()[kind])

    install_server(monkeypatch, server)
    d = catalog_sync.Dictionary(tmp_path)
    assert d.start("official") and not ready(d)["failed"]
    d.path("modpack").write_bytes(d.path("modpack").read_bytes()[:-1])
    cached = catalog_sync.Dictionary(tmp_path)
    assert cached.index.counts == {"mod": 6, "modpack": 0}
    old = d.path("wiki").read_bytes()
    monkeypatch.setattr(catalog_sync, "MAX_BYTES", 9)
    assert d.start("official", manual=True) and len(ready(d)["failed"]) == 3
    assert d.path("wiki").read_bytes() == old


@pytest.mark.parametrize(
    "kind,raw",
    [
        ("wiki", b"malformed"),
        ("wiki", b"entry\nshort"),
        ("mod", b"1,partial\n"),
        ("modpack", b"1,bad,no,fields\n"),
        ("modpack", b"\xff\x00\n"),
    ],
)
def test_corrupt_payloads_rejected(kind, raw):
    with pytest.raises(ValueError):
        catalog.parse(kind, raw)
