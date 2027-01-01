"""Install a CurseForge client manifest into a new isolated Cottonap instance."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from . import market
from .curseforge import LOAD, compatible, number
from .library import folder, limited, save, version_token


def require_available(entries, job):
    manual = [f["manual"] for f in entries if f.get("manual")]
    if manual:
        job.view["manual"] = manual
        raise ValueError(
            f"{len(manual)} 个文件需要从官网下载。放入手动文件目录后重新安装，启动器会校验文件。"
        )


def batch(client, ids, path, key, job):
    result = {}
    ids = sorted(set(ids))
    for n in range(0, len(ids), 50):
        job.progress("匹配 CurseForge 文件和项目", n, len(ids))
        for item in client.request(path, body={key: ids[n : n + 50]})["data"]:
            if item.get("gameId") != 432:
                raise ValueError("清单含有非 Minecraft 项目")
            result[item["id"]] = item
    if missing := set(ids) - result.keys():
        raise ValueError(f"CurseForge 未返回清单所需的项目或文件 · {min(missing)}")
    return result


def layout(manifest):
    if manifest.get("manifestType") != "minecraftModpack" or manifest.get("manifestVersion") != 1:
        raise ValueError("仅支持含 manifest.json 的 CurseForge 客户端整合包")
    minecraft = manifest["minecraft"]
    mc = version_token(minecraft["version"])
    loaders = minecraft.get("modLoaders") or []
    if not loaders:
        raise ValueError("整合包未声明模组加载器")
    raw = next((item["id"] for item in loaders if item.get("primary")), loaders[0]["id"])
    kind, _, build = raw.partition("-")
    loader = kind.lower()
    if loader not in LOAD:
        raise ValueError(f"不支持的加载器 · {kind}")
    if build.startswith(mc + "-"):
        build = build[len(mc) + 1 :]
    build = build.removeprefix("loader-")
    return mc, loader, version_token(build)


def import_pack(client, lib, archive, job):
    try:
        z = ZipFile(archive)
    except BadZipFile:
        raise ValueError("整合包不是有效的 ZIP 文件") from None
    with z, TemporaryDirectory(dir=lib.data, prefix=".cfpack-") as tmp:
        stage = Path(tmp) / "instance"
        game = stage / "game"
        game.mkdir(parents=True)
        if "manifest.json" not in z.namelist():
            raise ValueError("整合包根目录没有 manifest.json，请选择 CurseForge 客户端 ZIP")
        manifest = json.loads(limited(z, "manifest.json", 16 * market.MIB).decode("utf-8-sig"))
        mc, loader, build = layout(manifest)
        items = manifest["files"]
        if not isinstance(items, list) or len(items) > 12000 or len(z.infolist()) > 50000:
            raise ValueError("整合包文件清单异常")
        prefix = (manifest.get("overrides") or "overrides").rstrip("/")
        folder(game, prefix)
        overrides = []
        size = 0
        seen = set()
        for info in z.infolist():
            if not info.filename.startswith(prefix + "/") or info.is_dir():
                continue
            path = folder(game, info.filename[len(prefix) + 1 :])
            if path in seen:
                raise ValueError("整合包中有重复路径 · " + path.name)
            seen.add(path)
            size += info.file_size
            overrides.append((info, path))
        required = [(number(f["projectID"]), number(f["fileID"])) for f in items if f.get("required", True)]
        files = batch(client, [fid for _, fid in required], "mods/files", "fileIds", job)
        projects = batch(client, [pid for pid, _ in required], "mods", "modIds", job)
        transfers = []
        sources = {}
        for pid, fid in required:
            job.check()
            row, project = files[fid], projects[pid]
            if row["modId"] != pid or row.get("isServerPack") or row.get("isEarlyAccessContent"):
                raise ValueError(f"整合包文件与客户端清单不匹配 · {fid}")
            kind, directory, suffix = {
                6: ("mod", "mods", ".jar"),
                12: ("resources", "resourcepacks", ".zip"),
                6552: ("shaders", "shaderpacks", ".zip"),
            }.get(project.get("classId"), (None, None, None))
            if not kind or not row["fileName"].lower().endswith(suffix):
                raise ValueError("暂不支持该整合包文件类型 · " + row["fileName"])
            record = client.resolve(row, project, kind)
            dest = folder(game, directory + "/" + record["filename"])
            if dest in seen:
                raise ValueError("整合包文件重复 · " + dest.name)
            seen.add(dest)
            if not isinstance(record["size"], int) or record["size"] < 0:
                raise ValueError("整合包文件大小无效")
            size += record["size"]
            transfers.append((record, dest))
            if kind == "mod":
                sources[record["filename"]] = {"provider": "curseforge", "id": fid, "project": pid}
        if size > min(16 * 1024 * market.MIB, shutil.disk_usage(game).free):
            raise ValueError("整合包超出解压上限或可用磁盘空间不足")
        require_available((f for f, _ in transfers), job)
        market.pool(transfers, job, "安装 CurseForge 整合包", client.key)
        for info, path in overrides:
            job.check()
            path.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst, market.MIB)
        name = (manifest.get("name") or "").strip()[:56] or "CurseForge 整合包"
        job.check()
        save(stage / "curseforge-sources.json", sources)
        hint = manifest["minecraft"].get("recommendedRam")
        if type(hint) is int and 1024 <= hint <= 32768:
            save(stage / "recommended-memory.json", hint)
        lib.publish(stage, name, mc, loader, build)
        return f"已创建独立实例 · {name}"


def install_pack(client, lib, project, version, job):
    job.progress("核对 CurseForge 整合包")
    p = client.project(project, "modpack")
    row = client.file(project, version)
    if not compatible(row, "modpack", "", ""):
        raise ValueError("未找到可安装的客户端整合包")
    record = client.resolve(row, p, "modpack")
    require_available([record], job)
    with TemporaryDirectory(dir=lib.data, prefix=".cf-") as tmp:
        dest = Path(tmp) / "pack.zip"
        job.progress("下载 " + record["filename"])
        market.download(record, dest, job.check, client.key)
        return import_pack(client, lib, dest, job)
