import base64
import os
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image

from cottonap import screenshots
from cottonap.service import Service


@pytest.fixture
def inst(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    return SimpleNamespace(game=game, key="test")


def test_album_is_read_only_and_sorted(inst):
    root = inst.game / "screenshots"
    assert screenshots.listing(inst) == [] and not root.exists()
    root.mkdir()
    for i, name in enumerate(("老照片.JPG", "最新截图.png")):
        target = root / name
        Image.new("RGB", (2100, 1000)).save(target)
        os.utime(target, (1000000, 1000000 + i))
    (root / "notes.txt").write_text("ignored")
    (root / "nested.png").mkdir()
    before = {p.name: (p.stat().st_mtime_ns, p.stat().st_size) for p in root.iterdir()}
    rows = screenshots.listing(inst)
    assert [r["name"] for r in rows] == ["最新截图.png", "老照片.JPG"]
    for r in rows:
        for large, expected in ((False, 540), (True, 1920)):
            result = screenshots.preview(inst, r["name"], r["stamp"], large=large)
            assert (result["width"], result["height"]) == (2100, 1000)
            with Image.open(
                BytesIO(base64.b64decode(result["url"].split(",")[1]))
            ) as frame:
                assert frame.width == expected
                frame.verify()
    assert before == {
        p.name: (p.stat().st_mtime_ns, p.stat().st_size) for p in root.iterdir()
    }


@pytest.mark.parametrize(
    "name",
    [
        "../../file.png",
        "..\\file.png",
        "C:\\x.png",
        "file.png:cmd",
        "file.cmd",
        ".",
        "",
        None,
    ],
)
def test_never_preview_arbitrary_files(inst, name):
    with pytest.raises(ValueError):
        screenshots.preview(inst, name, "")


def test_stale_thumbnail_is_rejected(inst):
    root = screenshots.directory(inst)
    root.mkdir()
    path = root / "file.png"
    Image.new("RGBA", (80, 60)).save(path)
    item = screenshots.listing(inst)[0]
    assert screenshots.preview(inst, path.name, item["stamp"])["url"].startswith(
        "data:image/webp;"
    )
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="刷新"):
        screenshots.preview(inst, path.name, item["stamp"])
    item = screenshots.listing(inst)[0]
    with pytest.raises(ValueError, match="预览"):
        screenshots.preview(inst, path.name, item["stamp"])
    path.unlink()
    with pytest.raises(ValueError, match="移走"):
        screenshots.preview(inst, path.name, item["stamp"])


def test_large_files(inst, monkeypatch):
    root = screenshots.directory(inst)
    root.mkdir()
    path = root / "large.webp"
    Image.new("RGB", (8, 8)).save(path)
    (row,) = screenshots.listing(inst)
    monkeypatch.setattr(screenshots, "MAX_PIXELS", 32)
    with pytest.raises(ValueError, match="分辨率"):
        screenshots.preview(inst, path.name, row["stamp"])
    monkeypatch.setattr(screenshots, "MAX_BYTES", 5)
    with pytest.raises(ValueError, match="MiB"):
        screenshots.preview(inst, path.name, row["stamp"])


def test_bridge_isolates_instances_and_folders(tmp_path, inst, monkeypatch):
    svc = Service(tmp_path / "data", tmp_path / "noRoot")
    other = SimpleNamespace(game=tmp_path / "other", key="other")
    svc.lib.instances = {i.key: i for i in (inst, other)}
    for i in (inst, other):
        i.mods = i.game / "mods"
    assert not svc.call("screenshots", {"key": "unknown"})["ok"]
    opened = []
    monkeypatch.setattr(os, "startfile", opened.append, raising=False)
    svc.dispatch("folder", {"key": "test", "type": "screenshots"})
    assert opened == [str(inst.game / "screenshots")]
    target = inst.game / "screenshots" / "image.png"
    Image.new("RGB", (24, 18)).save(target)
    (item,) = svc.dispatch("screenshots", {"key": "test"})
    assert svc.dispatch("screenshots", {"key": "other"}) == []
    assert not svc.call("screenshot", {"key": "other", **item})["ok"]
    assert svc.dispatch("screenshot", {"key": "test", **item})["width"] == 24


def test_link_outside_album_rejected(inst):
    root = screenshots.directory(inst)
    outside = inst.game.parent / "out"
    outside.mkdir()
    if os.name == "nt":
        # Directory junctions work on Windows without the symlink privilege.
        from _winapi import CreateJunction

        def link(path, dest):
            CreateJunction(str(dest), str(path))
    else:

        def link(path, dest):
            path.symlink_to(dest, target_is_directory=True)

    link(root, outside)
    with pytest.raises(ValueError):
        screenshots.listing(inst)
    if root.is_junction():
        root.rmdir()
    else:
        root.unlink()
    root.mkdir()
    if os.name == "nt":
        link(root / "link.png", outside)
    else:
        hidden = outside / "hidden.png"
        Image.new("RGB", (2, 2)).save(hidden)
        (root / "link.png").symlink_to(hidden)
    assert not screenshots.listing(inst)
    with pytest.raises(ValueError):
        screenshots.preview(inst, "link.png", "")
