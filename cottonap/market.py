"""Modrinth v2 search, required dependency plans, verified downloads and mrpack import."""

import hashlib
import json
import re
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from contextvars import copy_context
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlparse
from zipfile import ZipFile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import VERSION, network, zh
from .library import digest, folder, limited, safe_name

API = "https://api.modrinth.com/v2/"
ALLOWED = {
    "bmclapi2.bangbang93.com",
    "cdn.modrinth.com",
    "cdn-raw.modrinth.com",
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "raw.githubusercontent.com",
    "gitlab.com",
    "mod.mcimirror.top",
    "edge.forgecdn.net",
    "mediafilez.forgecdn.net",
    "mediafiles.forgecdn.net",
    "media.forgecdn.net",
    "maven.fabricmc.net",
    "maven.neoforged.net",
    "maven.minecraftforge.net",
    "resources.download.minecraft.net",
    "libraries.minecraft.net",
    "piston-data.mojang.com",
    "piston-meta.mojang.com",
    "meta.fabricmc.net",
    "launchermeta.mojang.com",
    "launcher.mojang.com",
}
MIB = 1024**2
_tls = threading.local()


def session():
    if not hasattr(_tls, "session"):
        s = requests.Session()
        s.headers.update(
            {
                "User-Agent": f"CottonapLauncher/{VERSION} (Minecraft Java desktop launcher for Windows)"
            }
        )
        s.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=2, backoff_factor=0.4, status_forcelist=(500, 502, 503, 504)
                )
            ),
        )
        _tls.session = s
    return _tls.session


def api(path, **params):
    origins = network.sources("communitySource", API, network.MCIM + "/modrinth/v2/")
    for idx, origin in enumerate(origins):
        try:
            r = session().get(
                origin + path,
                params=params,
                timeout=(4, 7) if idx + 1 < len(origins) else (8, 25),
            )
            if r.ok:
                return r.json()
        except (requests.RequestException, ValueError):
            if idx + 1 == len(origins):
                raise
    if r.status_code == 404:
        raise ValueError("Modrinth 没有收录这个项目或文件版本")
    if r.status_code == 429:
        raise ValueError("Modrinth 请求过于频繁，请稍后重试")
    r.raise_for_status()
    return r.json()


def ident(s):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", s):
        raise ValueError("无效项目编号")
    return s


def search(kind, query="", mc="", loader="", category="", offset=0, order="relevance"):
    if kind not in (
        "modpack",
        "mod",
        "resourcepack",
        "datapack",
        "shader",
    ) or order not in ("relevance", "downloads", "updated", "newest"):
        raise ValueError("不支持的筛选条件")
    facets = [[f"project_type:{kind}"]]
    if mc:
        facets.append(["versions:" + mc])
    for facet in [loader, category]:
        if facet and facet != "vanilla":
            facets.append(["categories:" + ident(facet)])
    data = api(
        "search",
        query=query[:120],
        facets=json.dumps(facets),
        index=order,
        limit=18,
        offset=max(0, int(offset)),
    )
    return {
        "total": data["total_hits"],
        "hits": [
            {
                "id": i["project_id"],
                "name": i["title"],
                "desc": i["description"],
                "author": i["author"],
                "icon": i["icon_url"],
                "downloads": i["downloads"],
                "categories": i["display_categories"],
                "slug": i["slug"],
            }
            for i in data["hits"]
        ],
    }


def versions(project, mc="", loader=""):
    params = {"include_changelog": "false"}
    if mc:
        params["game_versions"] = json.dumps([mc])
    if loader and loader != "vanilla":
        params["loaders"] = json.dumps([loader])
    return sorted(
        api(f"project/{ident(project)}/version", **params),
        key=lambda v: v["date_published"],
        reverse=True,
    )


def main_file(v, ext):
    candidates = [f for f in v["files"] if f["filename"].lower().endswith(ext)]
    if not candidates:
        raise ValueError(f"{v['name']} 没有可安装的 {ext} 文件")
    return next((f for f in candidates if f["primary"]), candidates[0])


def options(project, kind, mc="", loader=""):
    results = []
    requested = "datapack" if kind == "datapack" else loader
    for v in versions(project, mc, requested):
        if (mc and mc not in v["game_versions"]) or (
            requested and requested != "vanilla" and requested not in v["loaders"]
        ):
            continue
        try:
            f = main_file(v, {"mod": ".jar", "modpack": ".mrpack"}.get(kind, ".zip"))
        except ValueError:
            continue
        results.append(
            {
                "id": v["id"],
                "name": v["name"],
                "label": v["version_number"],
                "mc": v["game_versions"],
                "loaders": v["loaders"],
                "size": f["size"],
                "date": v["date_published"][:10],
                "type": v["version_type"],
            }
        )
    return results


@contextmanager
def response(url, cf_key=None):
    # Community CDNs choose a mirror node at request time. Accept public HTTPS nodes
    # only on redirects from a known mirror, never on ordinary package-supplied URLs.
    mirror = url.startswith(
        (network.BMCL + "/", network.MCIM + "/files/", network.MCIM + "/data/")
    )
    for hop in range(6):
        parsed = urlparse(url)
        if (
            parsed.scheme != "https"
            or (
                parsed.hostname not in ALLOWED
                and not (mirror and hop and network.public_node(parsed.hostname))
            )
            or parsed.port not in (None, 443)
            or parsed.username is not None
        ):
            raise ValueError(f"不支持的下载来源 · {parsed.hostname}")
        headers = {}
        if (
            not mirror
            and not hop
            and cf_key
            and parsed.hostname == "edge.forgecdn.net"
            and parsed.path.startswith("/files/")
        ):
            headers["x-api-key"] = cf_key
        with session().get(
            url, headers=headers, stream=True, allow_redirects=False, timeout=(5, 12)
        ) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers["Location"])
                continue
            r.raise_for_status()
            yield r
            return
    raise ValueError("下载地址重定向次数过多")


def download(file, dest, check=lambda: None, cf_key=None):
    hashes = {
        k: v.lower()
        for k, v in file["hashes"].items()
        if k in ("sha512", "sha1", "sha256")
    }
    size = file.get("size", file.get("fileSize"))
    if not hashes or (size is not None and not 0 <= size <= 1536 * MIB):
        raise ValueError(f"文件缺少校验值或大小异常 · {dest.name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (
        file.get("source") == "curseforge"
        and "local" in file
        and isinstance(file["local"], Path)
    ):
        check()
        with file["local"].open("rb") as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out, MIB)
        if dest.stat().st_size != size or digest(dest) != hashes["sha1"]:
            dest.unlink(missing_ok=True)
            raise ValueError("手动下载的文件校验失败 · " + dest.name)
        return
    urls = network.urls(file.get("downloads") or [file.get("url")], cf_key)
    limiter = network.limit.get() or network.Limiter(network.pref("speedLimit"))
    for index, url in enumerate(urls):
        try:
            check()
            actual = {k: hashlib.new(k) for k in hashes}
            count = 0
            remote = (
                response(url, cf_key)
                if cf_key and file.get("source") == "curseforge"
                else response(url)
            )
            with remote as r, dest.open("xb") as out:
                for part in r.iter_content(256 * 1024):
                    check()
                    count += len(part)
                    if count > (size if size is not None else 1536 * MIB):
                        raise ValueError("下载超出声明大小")
                    limiter.wait(len(part), check)
                    out.write(part)
                    for h in actual.values():
                        h.update(part)
            if (size is not None and size != count) or any(
                h.hexdigest() != hashes[k] for k, h in actual.items()
            ):
                raise ValueError(f"文件校验失败 · {dest.name}")
            return
        except FileExistsError:
            raise ValueError(f"下载目标重复 · {dest.name}")
        except (ValueError, requests.RequestException):
            dest.unlink(missing_ok=True)
            if index == len(urls) - 1:
                raise


def pool(items, job, title, cf_key=None):
    if not items:
        return
    job.progress(title, 0, len(items))
    with ThreadPoolExecutor(max_workers=network.pref("downloadThreads")) as executor:
        futures = {
            executor.submit(
                copy_context().run, download, f, path, job.check, cf_key
            ): path
            for f, path in items
        }
        try:
            for n, future in enumerate(as_completed(futures), 1):
                future.result()
                job.progress(f"{title} · {futures[future].name}", n, len(items))
        finally:
            for future in futures:
                future.cancel()


def plan(mods, version=None, repair=None, *, roots=None, known_projects=None):
    """Prefer an already installed compatible release. Exact requirements always win or fail explicitly."""
    inst = mods.inst
    if inst.loader == "vanilla":
        raise ValueError("请先选择带模组加载器的实例")
    if roots is None:
        roots = [
            api("version_file/" + digest(mods.files[repair]), algorithm="sha1")
            if repair
            else api("version/" + ident(version))
        ]
    root_ids = {v["project_id"] for v in roots}
    chosen, blocked, locks, catalog = {}, [], {}, {}
    local = {}
    for name, item in mods.entries.items():
        local.setdefault(item["size"], []).append(name)
    hashes = {}

    def installed(file):
        for k in local.get(file["size"], []):
            if k not in hashes:
                hashes[k] = digest(mods.files[k])
            if hashes[k] == file["hashes"]["sha1"]:
                return k
        return None

    def walk(v, locked=False):
        pid = v["project_id"]
        if pid in chosen:
            if locked and chosen[pid]["id"] != v["id"]:
                raise ValueError(f"前置版本冲突 · {v['name']}，请尝试其他版本")
            return
        if len(chosen) >= 100:
            raise ValueError("前置数量超出限制")
        if inst.mc not in v["game_versions"] or inst.loader not in v["loaders"]:
            raise ValueError(f"{v['name']} 与 {inst.mc} / {inst.loader} 不兼容")
        f = main_file(v, ".jar")
        safe_name(f["filename"])
        match = installed(f)
        old_files = []
        if match not in mods.enabled and mods.enabled:
            if pid not in catalog:
                catalog[pid] = versions(pid, inst.mc, inst.loader)
            for other in catalog[pid]:
                if other["id"] == v["id"]:
                    continue
                for other_file in other["files"]:
                    if other_file["filename"].lower().endswith(".jar"):
                        previous = installed(other_file)
                        if previous in mods.enabled:
                            old_files.append(previous)
        chosen[pid] = {
            "id": v["id"],
            "project": pid,
            "file": f,
            "title": v["name"],
            "version": v["version_number"],
            "previous": sorted(set(old_files)),
            "present": match,
            "enabled": match in mods.enabled,
            "root": pid in root_ids,
        }
        deps = v.get("dependencies", [])
        for dep in deps:
            if dep["dependency_type"] == "incompatible":
                blocked.append(dep)
            if (
                dep["dependency_type"] == "required"
                and dep.get("version_id")
                and dep.get("project_id")
            ):
                locks[dep["project_id"]] = dep["version_id"]
        for dep in sorted(deps, key=lambda d: not bool(d.get("version_id"))):
            if dep["dependency_type"] != "required":
                continue
            p = dep.get("project_id")
            exact = dep.get("version_id") or locks.get(p)
            if exact:
                walk(api("version/" + ident(exact)), True)
            elif not p:
                raise ValueError(
                    f"项目声明了需手动安装的前置 · {dep.get('file_name') or '未知文件'}"
                )
            elif p not in chosen:
                choices = versions(p, inst.mc, inst.loader)
                catalog[p] = choices
                if not choices:
                    raise ValueError(
                        f"找不到匹配的前置 · {p} · {inst.mc} / {inst.loader}"
                    )
                old = next(
                    (
                        x
                        for x in choices
                        if any(
                            installed(f) in mods.enabled
                            for f in x["files"]
                            if f["filename"].endswith(".jar")
                        )
                    ),
                    None,
                )
                walk(
                    old
                    or next(
                        (x for x in choices if x["version_type"] == "release"),
                        choices[0],
                    )
                )

    for root in roots:
        walk(root, True)
    known = {
        i["source"].get("project"): i["source"].get("id")
        for i in mods.entries.values()
        if i["enabled"] and i["source"]
    }
    known.update(known_projects or {})
    known.update({p: x["id"] for p, x in chosen.items()})
    for dep in blocked:
        p, ver = dep.get("project_id"), dep.get("version_id")
        if (ver and ver in known.values()) or (not ver and p in known):
            raise ValueError(f"项目声明与当前模组冲突 · {p or ver}")
    return list(chosen.values())


def apply_plan(lib, inst, rows, job, cf_key=None, *, before_commit=None):
    inst.game.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=inst.game, prefix=".cottonap-") as stage:
        transfers, jars = [], []
        for row in rows:
            if row["enabled"]:
                continue
            f = row["file"]
            path = Path(stage) / safe_name(row.get("target") or zh.filename(row))
            if row["present"]:
                # Re-enable the existing file without changing a locally translated name.
                path = Path(stage) / safe_name(row["present"])
                shutil.copyfile(
                    inst.mods / lib.mods(inst).files[row["present"]].name, path
                )
                if digest(path) != f["hashes"]["sha1"]:
                    raise ValueError("本地文件发生变化，请重新解析")
            else:
                transfers.append((f, path))
            jars.append(
                (
                    path,
                    {
                        "id": row["id"],
                        "project": row["project"],
                        "provider": row.get("provider", "modrinth"),
                        "slug": row.get("slug", ""),
                        "category": row.get("category", "")
                        if row["root"]
                        else "前置库",
                    },
                )
            )
        pool(transfers, job, "下载模组", cf_key)
        job.check()
        if before_commit:
            before_commit(jars)
            job.check()
        lib.mods(inst).install(jars, {name for r in rows for name in r["previous"]})
        return f"已安装或启用 {len(jars)} 个模组"


def import_pack(lib, archive, job):
    with (
        ZipFile(archive) as z,
        TemporaryDirectory(dir=lib.data, prefix=".pack-") as temp,
    ):
        stage = Path(temp) / "instance"
        game = stage / "game"
        game.mkdir(parents=True)
        index = json.loads(limited(z, "modrinth.index.json", 16 * MIB))
        if index.get("formatVersion") != 1 or index.get("game") != "minecraft":
            raise ValueError("仅支持 Minecraft 的 Modrinth v1 整合包")
        deps = index["dependencies"]
        mc = deps["minecraft"]
        loaders = {
            "forge": "forge",
            "neoforge": "neoforge",
            "fabric-loader": "fabric",
            "quilt-loader": "quilt",
        }
        other = set(deps) - {"minecraft"}
        if len(other) > 1 or not other.issubset(loaders):
            raise ValueError("整合包的加载器暂不支持")
        if not other:
            raise ValueError("整合包未声明模组加载器")
        key = next(iter(other))
        loader = loaders[key]
        transfers, seen = [], set()
        total = 0
        if len(index["files"]) > 12000 or len(z.infolist()) > 50000:
            raise ValueError("整合包文件过多")
        for f in index["files"]:
            if (f.get("env") or {}).get("client") in ("unsupported", "optional"):
                continue
            dest = folder(game, f["path"])
            if dest in seen:
                raise ValueError(f"整合包存在重复路径 · {dest.name}")
            seen.add(dest)
            if not isinstance(f.get("fileSize"), int) or f["fileSize"] < 0:
                raise ValueError("整合包文件大小无效")
            total += f["fileSize"]
            transfers.append((f, dest))
        if total + sum(i.file_size for i in z.infolist()) > min(
            16 * 1024 * MIB, shutil.disk_usage(game).free
        ):
            raise ValueError("整合包解压后过大或可用磁盘空间不足")
        pool(transfers, job, "安装整合包")
        for prefix in ("overrides/", "client-overrides/"):
            for entry in z.infolist():
                job.check()
                if not entry.filename.startswith(prefix) or entry.is_dir():
                    continue
                dest = folder(game, entry.filename[len(prefix) :])
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(entry) as src, dest.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
        name = index["name"].strip()[:56] or "Modrinth 整合包"
        job.check()
        lib.publish(stage, name, mc, loader, deps.get(key, ""))
        return f"已创建独立实例 · {name}"


def install_pack(lib, version, job):
    v = api("version/" + ident(version))
    f = main_file(v, ".mrpack")
    with TemporaryDirectory(dir=lib.data, prefix=".download-") as temp:
        dest = Path(temp) / "pack.mrpack"
        job.progress("下载整合包清单")
        download(f, dest, job.check)
        return import_pack(lib, dest, job)
