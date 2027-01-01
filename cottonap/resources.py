"""Instance-scoped community content. Never extract a map into an existing world."""

import shutil
import stat
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from . import cfpack, curseforge, market
from .library import folder, safe_name

DIRS = {
    "resourcepack": "resourcepacks",
    "shader": "shaderpacks",
    "world": "saves",
    "datapack": "datapacks",
}


def directory(root, part):
    dest = folder(root, part)
    if (
        dest.is_junction()
        or dest.is_symlink()
        or dest.resolve() != root.resolve() / part
    ):
        raise ValueError("无效的资源目录")
    return dest


def worlds(inst):
    root = directory(inst.game, "saves")
    if not root.is_dir():
        return []
    return sorted(
        p.name
        for p in root.iterdir()
        if not p.is_symlink() and not p.is_junction() and (p / "level.dat").is_file()
    )


def target(inst, kind, world=""):
    if kind == "datapack":
        if safe_name(world) not in worlds(inst):
            raise ValueError("请选择当前实例的存档")
        return directory(directory(directory(inst.game, "saves"), world), "datapacks")
    return directory(inst.game, DIRS[kind])


def unpack_world(archive, stage, job):
    paths = [
        i
        for i in archive.infolist()
        if not i.is_dir() and not i.filename.startswith("__MACOSX/")
    ]
    roots = [i.filename[:-9] for i in paths if i.filename.split("/")[-1] == "level.dat"]
    if len(roots) != 1 or len(paths) > 60000:
        raise ValueError("请选择只含一个有效世界的地图包")
    total = sum(i.file_size for i in paths)
    if total > min(8 * 1024 * market.MIB, shutil.disk_usage(stage).free):
        raise ValueError("地图解压后过大或空间不足")
    prefix = roots[0]
    for entry in paths:
        job.check()
        if not entry.filename.startswith(prefix):
            continue
        if stat.S_ISLNK(entry.external_attr >> 16):
            raise ValueError("不支持链接文件")
        dest = folder(stage, entry.filename[len(prefix) :])
        if dest.suffix.lower() in {
            ".exe",
            ".cmd",
            ".bat",
            ".scr",
            ".lnk",
            ".dll",
            ".ps1",
            ".vbs",
            ".com",
            ".jar",
            ".msi",
            ".url",
        }:
            raise ValueError("地图含有可执行文件")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(entry) as src, dest.open("xb") as output:
            shutil.copyfileobj(src, output, market.MIB)


def install(inst, a, job, client, writable):
    kind = a["kind"]
    dest = target(inst, kind, a.get("world", ""))
    project, ver = a["project"], a["version"]
    job.progress("检查资源版本")
    if a["source"] == "curseforge":
        row = client.file(project, ver)
        if not curseforge.compatible(row, kind, inst.mc, ""):
            raise ValueError("资源与游戏版本不匹配")
        f = client.resolve(row, client.project(project, kind), kind)
        cfpack.require_available([f], job)
    elif a["source"] == "modrinth" and kind != "world":
        row = market.api("version/" + market.ident(ver))
        if (
            row["project_id"] != project
            or inst.mc not in row["game_versions"]
            or (kind == "datapack" and "datapack" not in row["loaders"])
        ):
            raise ValueError("资源与游戏版本不匹配")
        f = market.main_file(row, ".zip")
    else:
        raise ValueError("未知下载源")
    name = safe_name(f["filename"])
    if not name.lower().endswith(".zip"):
        raise ValueError("请选择 ZIP 文件")
    final = dest / safe_name(name[:-4] if kind == "world" else name)
    if final.exists() or final.is_symlink() or final.is_junction():
        raise ValueError("同名资源已存在，未覆盖")
    job.progress("下载资源 · " + name)
    with TemporaryDirectory(dir=inst.game, prefix=".cottonap-") as tmp:
        local = Path(tmp) / "download.zip"
        market.download(f, local, job.check, client.key if client else None)
        try:
            with ZipFile(local) as z:
                if kind == "world":
                    local = Path(tmp) / "world"
                    local.mkdir()
                    unpack_world(z, local, job)
                elif kind == "shader":
                    if not any(n.startswith("shaders/") for n in z.namelist()):
                        raise ValueError("压缩包缺少 shaders 目录")
                elif "pack.mcmeta" not in z.namelist() or not any(
                    n.startswith("data/" if kind == "datapack" else "assets/")
                    for n in z.namelist()
                ):
                    raise ValueError("压缩包不符合资源格式")
        except BadZipFile as exc:
            raise ValueError("请选择 ZIP 文件") from exc
        job.check()
        writable(inst)
        if (
            target(inst, kind, a.get("world", "")) != dest
            or final.exists()
            or final.is_symlink()
            or final.is_junction()
        ):
            raise ValueError("目标已改变，请重新检查")
        dest.mkdir(parents=True, exist_ok=True)
        local.rename(final)
    return "已安装 · " + final.name
