"""Child process for headless UI checks. Only the disposable instance may be mutated."""

import json
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from cottonap.service import Job, Service

base = Path(__file__).resolve().parents[1]
with TemporaryDirectory(dir=base) as tmp, ExitStack() as stack:
    svc = Service(
        Path(tmp), Path(tmp) / "empty", online_updates="--dictionary" in sys.argv
    )
    if "--optimize" in sys.argv:
        svc.dispatch(
            "create",
            {
                "name": "远山的回响",
                "loader": "fabric",
                "mc": "1.20.1",
                "build": "0.16.14",
            },
        )
        pages = svc.lib.instances[svc.lib.config["active"]].game / "screenshots"
        pages.mkdir(exist_ok=True)
        for n in range(13):
            shutil.copyfile(base / "ui" / "cottonap.png", pages / f"page-{n}.png")
        # A legacy, already installed vanilla profile can still be discovered.
        legacy = svc.lib.data / "instances/legacy"
        (legacy / "game/mods").mkdir(parents=True)
        (legacy / "instance.json").write_text(
            json.dumps(
                {
                    "name": "星野漫游",
                    "mc": "1.21.4",
                    "loader": "vanilla",
                    "version": "1.21.4",
                    "build": "",
                    "java": 21,
                }
            ),
            encoding="utf-8",
        )
        svc.lib.scan()
    svc.dispatch(
        "create",
        {
            "name": "暮光群岛" if "--optimize" in sys.argv else "Cottonap Test",
            "loader": "neoforge",
            "mc": "1.21.1",
            "build": "21.1.269",
        },
    )
    initial = svc.lib.instances[svc.lib.config["active"]]
    with ZipFile(initial.mods / "sample.jar", "w") as sample:
        sample.writestr(
            "META-INF/neoforge.mods.toml",
            '[[mods]]\nmodId="sample"\ndisplayName="Sample"\nversion="1"',
        )
    stack.enter_context(patch("cottonap.cfkey.environment", return_value=""))
    if "--optimize" in sys.argv:
        from cottonap import market, optimize

        stack.enter_context(
            patch(
                "cottonap.runtime.releases",
                return_value=[{"id": "1.21.1"}, {"id": "1.20.1"}],
            )
        )

        album = initial.game / "screenshots"
        album.mkdir(exist_ok=True)
        for i, artwork in enumerate(["cottage", "cat"]):
            shutil.copyfile(
                base / "ui" / f"{artwork}.webp", album / f"相册演示 {i + 1}.webp"
            )

        for mid, ver in [
            ("sodium", "0.8.15"),
            ("gpumemleakfix", "1.8"),
            ("lithium", "0.15.4"),
            ("ferritecore", "7.0.3"),
            ("immediatelyfast", "1.6.16"),
            ("modernfix", "5.29.2"),
            ("entityculling", "1.12.3"),
        ]:
            with ZipFile(initial.mods / (mid + "-" + ver + ".jar"), "w") as f:
                f.writestr(
                    "META-INF/neoforge.mods.toml",
                    f'[[mods]]\nmodId="{mid}"\ndisplayName="{optimize.CATALOG[mid].name}"\nversion="{ver}"',
                )

        def api(path, **kwargs):
            pid = path.split("/")[1]
            key = optimize.PROJECTS[pid]
            v = {
                "id": pid,
                "project_id": pid,
                "version_type": "release",
                "game_versions": ["1.21.1"],
                "loaders": ["neoforge"],
                "version_number": "3.11.4",
                "name": optimize.CATALOG[key].name,
                "date_published": "2026-03-03",
                "files": [
                    {
                        "primary": True,
                        "filename": "dynamic-fps-3.11.4.jar",
                        "size": 162348,
                        "hashes": {"sha1": "invalid"},
                    }
                ],
            }
            return [v] if path.startswith("project/") else v

        def transfer(items, job, title, cf_key=None):
            for f, path in items:
                with ZipFile(path, "w") as z:
                    z.writestr(
                        "META-INF/neoforge.mods.toml",
                        '[[mods]]\nmodId="dynamic_fps"\ndisplayName="Dynamic FPS"\nversion="3.11.4"',
                    )

        stack.enter_context(patch.object(market, "api", side_effect=api))
        stack.enter_context(patch.object(market, "pool", side_effect=transfer))
    if "--memory" in sys.argv:
        job = Job("测试进程")
        job.view.update(
            status="done",
            detail="已启动游戏进程",
            shaderMemory={
                "count": 1,
                "heap": [160, 38],
                "state": "光影已开启",
                "reason": "光影加载",
                "time": "12:00:00",
            },
        )
        job.view["vram"] = {
            "state": "光影已开启",
            "count": 3,
            "bytes": 50331648,
            "time": "12:00:03",
            "reason": "光影加载",
            "stats": {
                "name": "Example GPU",
                "used": 3456,
                "total": 8192,
                "game": 2048,
                "shared": 16,
            },
        }
        svc.jobs.append(job)
    if "--fixtures" in sys.argv:
        from tests.cf_fixture import FakeAPI

        fake = FakeAPI()
        stack.enter_context(
            patch("cottonap.runtime.releases", return_value=[{"id": "1.21.1"}])
        )
        stack.enter_context(patch("cottonap.curseforge.market.session", return_value=fake))
        svc.cfkeys.write("fake-integration-key")
    if "--features" in sys.argv:
        from types import SimpleNamespace

        from PIL import Image

        from cottonap import market

        for mid in ["yes_steve_model", "customskinloader-bootstrap"]:
            with ZipFile(initial.mods / (mid + ".jar"), "w") as f:
                if mid == "customskinloader-bootstrap":
                    f.writestr(
                        "fabric.mod.json",
                        json.dumps(
                            {
                                "schemaVersion": 1,
                                "id": mid,
                                "name": "CustomSkinLoader",
                                "version": "15.2",
                            }
                        ),
                    )
                else:
                    f.writestr(
                        "META-INF/neoforge.mods.toml",
                        f'[[mods]]\nmodId="{mid}"\ndisplayName="{mid}"\nversion="1.0"',
                    )
        (initial.game / "config").mkdir(exist_ok=True)
        (initial.game / "config/yes_steve_model-client.toml").write_text(
            "[general]\nDisableSelfModel = false\nDisableOtherModel = false\nDisableSelfHands = false\nUseCompatibilityRenderer = false\n[extra_player_render]\nDisablePlayerRender = false\n"
        )
        world = initial.game / "saves/Meadow"
        world.mkdir(parents=True)
        (world / "level.dat").write_bytes(b"test")
        png = Path(tmp) / "skin.png"
        Image.new("RGBA", (64, 64), "#d99b5f").save(png)
        svc.window = SimpleNamespace(
            create_file_dialog=lambda *args, **kwargs: [str(png)]
        )
        stack.enter_context(
            patch(
                "cottonap.runtime.releases",
                return_value=[
                    {"id": v}
                    for v in [
                        "1.21.4",
                        "1.21.1",
                        "1.20.6",
                        "1.20.4",
                        "1.20.1",
                        "1.19.4",
                        "1.19.2",
                        "1.18.2",
                        "1.17.1",
                        "1.16.5",
                        "1.15.2",
                        "1.14.4",
                    ]
                ],
            )
        )
        hits = {
            "total": 1,
            "hits": [
                {
                    "id": "12",
                    "name": "Meadow",
                    "slug": "meadow",
                    "desc": "Example",
                    "categories": [],
                    "downloads": 504,
                    "author": "Test",
                }
            ],
        }
        files = [
            {
                "id": "123",
                "mc": ["1.20.1"],
                "loaders": ["fabric"],
                "size": 512,
                "type": "release",
                "name": "Meadow",
                "date": "2026-01-01",
            }
        ]
        for provider in (
            market,
            __import__("cottonap.curseforge", fromlist=["Client"]).Client,
        ):
            stack.enter_context(patch.object(provider, "search", return_value=hits))
            stack.enter_context(patch.object(provider, "options", return_value=files))
        stack.enter_context(
            patch("cottonap.curseforge.Client.categories", return_value=[])
        )

        def fixture_plan(mods, version, repair):
            assert mods.inst.mc == "1.20.1" and mods.inst.loader == "fabric"
            assert version == "123" and not repair
            return [
                {
                    "project": "12",
                    "title": "Meadow",
                    "file": {"filename": "meadow.jar", "size": 512},
                    "previous": [],
                    "enabled": False,
                    "present": "",
                    "root": True,
                }
            ]

        stack.enter_context(patch.object(market, "plan", side_effect=fixture_plan))
        stack.enter_context(patch("cottonap.zh.translate", return_value=None))
    for line in sys.stdin:
        seq, method, args = json.loads(line)
        if (
            method
            in (
                "launch",
                "login",
                "folder",
                "pick" if "--features" not in sys.argv else "unused",
                "website",
                "cf_web",
                "release_page",
                "download_update",
                "check_update",
                "skin_profile",
                "appearance_link",
                "prepare",
                "window",
            )
            or (
                method == "settings"
                and not all(
                    args.get(k) == v
                    for k, v in svc.lib.config.items()
                    if k
                    not in (
                        "language",
                        "githubSource",
                        "autoUpdate",
                        "ramAuto",
                        "ram",
                        "shaderCleanup",
                        "vramCleanup",
                        "fileSource",
                        "communitySource",
                        "versionSource",
                        "translate",
                        "autoDictionary",
                        "downloadThreads",
                        "speedLimit",
                        "modNames",
                        "fileNames",
                    )
                )
            )
            or (method in ("edit", "install") and args["key"].startswith("ext-"))
        ):
            result = {"ok": False, "error": "Outside test scope"}
        else:
            result = svc.call(method, args)
        print(json.dumps([seq, result]), flush=True)
