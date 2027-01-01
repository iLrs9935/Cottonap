"""CurseForge v1 desktop client. MCIM for players, optional official access for developers."""

import re
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

import requests
from murmurhash2 import murmurhash2

from . import market
from .library import digest, safe_name

MIRROR = "https://mod.mcimirror.top/curseforge/v1/"
BASE = "https://api.curseforge.com/v1/"
SITE = "https://www.curseforge.com"
HELP = "https://support.curseforge.com/support/solutions/articles/9000208346-about-the-curseforge-api-and-how-to-apply-for-a-key"
CLASSES = {
    "mod": 6,
    "modpack": 4471,
    "shader": 6552,
    "datapack": 6945,
    "world": 17,
    "resourcepack": 12,
}
PATHS = {
    "shader": "shaders",
    "world": "worlds",
    "datapack": "data-packs",
    "resourcepack": "texture-packs",
    "mod": "mc-mods",
    "modpack": "modpacks",
    "resources": "texture-packs",
    "shaders": "shaders",
}
LOAD = {"forge": 1, "fabric": 4, "quilt": 5, "neoforge": 6}
SORT = {"relevance": 2, "downloads": 6, "updated": 3, "newest": 11}
RELEASE = {1: "release", 2: "beta", 3: "alpha"}
CDNS = {
    "media.forgecdn.net",
    "mediafilez.forgecdn.net",
    "edge.forgecdn.net",
    "mediafiles.forgecdn.net",
}
ALIASES = {
    "just-enough-items": "jei",
    "just-enough-items-jei": "jei",
    "journey-map": "journeymap",
    "atm10": "all-the-mods-10",
    "atm9": "all-the-mods-9",
    "better-mc": "better-mc-forge-bmc4",
    "create-mod": "create",
    "all-the-mods-10-atm10": "all-the-mods-10",
    "rei": "roughly-enough-items",
}


def number(value):
    if not re.fullmatch(r"[1-9][0-9]{0,9}", str(value)) or int(value) > 4294967295:
        raise ValueError("无效的 CurseForge 编号")
    return int(value)


def webpage(action="help", kind="mod", slug="", version="", query=""):
    if action == "help":
        return HELP
    if action == "search":
        return (
            SITE
            + "/minecraft/search?"
            + urlencode(
                {
                    "page": 1,
                    "pageSize": 20,
                    "sortBy": "relevancy",
                    "search": query[:120],
                    "class": PATHS[kind],
                }
            )
        )
    url = f"{SITE}/minecraft/{PATHS[kind]}/{market.ident(slug)}"
    return url + (f"/download/{number(version)}" if version else "")


def fingerprint(path):
    # CF's file identifier uses normalized bytes. Always verify SHA-1 as well.
    if path.stat().st_size > 512 * market.MIB:
        raise ValueError("模组过大，无法计算文件指纹")
    return murmurhash2(path.read_bytes().translate(None, b"\x09\x0a\x0d\x20"), 1)


def file_tags(row):
    tags = row.get("gameVersions") or []
    loaders = [k for k in LOAD if any(t.lower() == k for t in tags)]
    if not loaders:
        loaders = [
            k
            for k in LOAD
            if re.search(
                r"(?:^|[._+ -])" + k + r"(?:[._+ -]|$)", row["fileName"].lower()
            )
        ]
    games = [s for s in tags if re.match(r"^\d+\.\d+", s)]
    return games, loaders


def compatible(row, kind, mc, loader):
    if (
        row.get("gameId", 432) != 432
        or row.get("isServerPack")
        or row.get("isAvailable") is False
    ):
        return False
    if row.get("exposeAsAlternative") or row.get("isEarlyAccessContent"):
        return False
    if not row["fileName"].lower().endswith(".jar" if kind == "mod" else ".zip"):
        return False
    games, loaders = file_tags(row)
    return (not mc or mc in games) and (
        not loader or loader in loaders or (kind == "modpack" and not loaders)
    )


def choice(row):
    games, loaders = file_tags(row)
    return {
        "id": str(row["id"]),
        "name": row.get("displayName") or row["fileName"],
        "label": row["fileName"],
        "mc": games,
        "loaders": loaders,
        "date": row["fileDate"][:10],
        "size": row["fileLength"],
        "type": RELEASE.get(row.get("releaseType"), "release"),
    }


def sha1(row):
    value = next((h["value"] for h in row.get("hashes", []) if h.get("algo") == 1), "")
    if not re.fullmatch("[a-fA-F0-9]{40}", value):
        raise ValueError("CurseForge 未提供有效的 SHA-1 校验值 · " + row["fileName"])
    return value.lower()


def project_slug(kind, query):
    """Accept project links and well-known aliases without losing keyword search."""
    q = query.strip().lower()
    if q.startswith("https://"):
        parsed = urlparse(q)
        parts = parsed.path.strip("/").split("/")
        if (
            parsed.hostname not in ("www.curseforge.com", "curseforge.com")
            or parts[:2] != ["minecraft", PATHS[kind]]
            or len(parts) < 3
        ):
            raise ValueError("请粘贴对应类型的 CurseForge Minecraft 项目链接")
        return market.ident(parts[2])
    q = re.sub(r"\s+", "-", q)
    return ALIASES.get(q)


class Client:
    def __init__(self, key, data, fallback=None):
        self.key = key
        self.fallback = fallback
        self.manual = Path(data) / "CurseForge"

    def request(self, path, params=None, body=None):
        headers = {"Accept": "application/json"}
        base = MIRROR
        if self.key:
            if not self.key.isascii() or not self.key.isprintable() or " " in self.key:
                raise ValueError("密钥格式无效，请重新输入")
            headers["x-api-key"] = self.key
            base = BASE
        try:
            # Requests retries GET. The batch and fingerprint POSTs here are read-only.
            attempts = (
                3
                if body is not None
                and path in ("mods", "mods/files", "fingerprints/432")
                else 1
            )
            for attempt in range(attempts):
                if attempt:
                    time.sleep(0.4 * 2 ** (attempt - 1))
                r = market.session().request(
                    "GET" if body is None else "POST",
                    base + path,
                    params=params,
                    json=body,
                    headers=headers,
                    timeout=(8, 28),
                    allow_redirects=False,
                )
                if r.status_code not in (502, 503, 504):
                    break
        except requests.RequestException:
            if self.fallback:
                return self.fallback.request(path, params, body)
            raise ValueError(
                "无法连接 CurseForge 官方 API"
                if self.key
                else "无法连接 MCIM 镜像，请稍后重试"
            ) from None
        if self.fallback and (r.status_code >= 500 or r.status_code == 404):
            return self.fallback.request(path, params, body)
        if r.status_code in (401, 403) and self.key:
            raise ValueError("CurseForge 拒绝访问，请检查开发者 API 密钥与访问权限")
        if r.status_code == 429:
            raise ValueError("CurseForge 请求过于频繁，请稍后重试")
        if r.status_code == 404:
            raise ValueError("CurseForge 找不到该项目或文件")
        if r.status_code != 200:
            raise ValueError(f"CurseForge 服务异常 · HTTP {r.status_code}")
        try:
            result = r.json()
            if "data" not in result:
                raise ValueError
            return result
        except (ValueError, TypeError):
            raise ValueError("CurseForge 返回了无效数据") from None

    def validate(self):
        if not self.key:
            self.categories("mod")
            return
        result = self.request("games/432")
        if result["data"].get("id") != 432:
            raise ValueError("未能验证 CurseForge 的 Minecraft 访问权限")

    def search(
        self, kind, query="", mc="", loader="", category="", offset=0, order="relevance"
    ):
        offset = int(offset)
        if offset < 0 or offset >= 10000:
            raise ValueError("超出 CurseForge 搜索范围")
        params = {
            "gameId": 432,
            "classId": CLASSES[kind],
            "searchFilter": query.strip()[:120],
            "sortOrder": "desc",
            "index": offset,
            "pageSize": min(18, 10000 - offset),
        }
        if order != "relevance" or not query.strip() or not self.key:
            params["sortField"] = SORT[order]
        if category:
            params["categoryId"] = number(category)
        if mc:
            params["gameVersion"] = mc
            if loader:
                params["modLoaderType"] = LOAD[loader]
        query = query.strip()
        if query.isdecimal():
            project = self.project(query, kind)
            if kind == "mod" and (mc or loader) and not next(self.files(query, kind, mc, loader), None):
                return {"total": 0, "hits": []}
            result = {"data": [project]}
        else:
            slug = project_slug(kind, query)
            if slug:
                params.pop("searchFilter")
                params["slug"] = slug
            result = self.request("mods/search", params=params)
        hits = []
        for p in result["data"]:
            if p.get("gameId") != 432 or p.get("classId") != CLASSES[kind]:
                continue
            hits.append(
                {
                    "id": str(p["id"]),
                    "slug": p["slug"],
                    "name": p["name"],
                    "desc": p["summary"],
                    "author": ", ".join(a["name"] for a in p["authors"][:2]),
                    "icon": (p.get("logo") or {}).get("thumbnailUrl", ""),
                    "downloads": p["downloadCount"],
                    "categories": [c["name"] for c in p["categories"]],
                    "restricted": p.get("allowModDistribution") is False,
                }
            )
        return {
            "hits": hits,
            "total": min(
                10000, result.get("pagination", {}).get("totalCount", len(hits))
            ),
        }

    def categories(self, kind):
        data = self.request(
            "categories", params={"gameId": 432, "classId": CLASSES[kind]}
        )["data"]
        return [
            {"id": str(c["id"]), "name": c["name"]}
            for c in data
            if not c.get("isClass") and c.get("classId", CLASSES[kind]) == CLASSES[kind]
        ]

    def files(self, project, kind, mc="", loader=""):
        pid = number(project)
        params = {"pageSize": 50}
        if mc:
            params["gameVersion"] = mc
        if loader and mc:
            params["modLoaderType"] = LOAD[loader]
        for start in range(0, 10000, 50):
            response = self.request(
                f"mods/{pid}/files", params=dict(params, index=start)
            )
            data = response["data"]
            if not data:
                break
            for row in data:
                if row["modId"] == pid and compatible(row, kind, mc, loader):
                    yield row
            if start + len(data) >= response.get("pagination", {}).get(
                "totalCount", len(data)
            ):
                break

    def options(self, project, kind, mc="", loader="", count=100):
        from itertools import islice

        return [
            choice(r)
            for r in islice(
                self.files(project, kind, mc, loader), min(10000, number(count))
            )
        ]

    def project(self, pid, kind):
        pid = number(pid)
        p = self.request(f"mods/{pid}")["data"]
        if p["id"] != pid or p["gameId"] != 432 or p["classId"] != CLASSES[kind]:
            raise ValueError("CurseForge 项目类型不匹配")
        return p

    def file(self, pid, fid):
        pid, fid = number(pid), number(fid)
        row = self.request(f"mods/{pid}/files/{fid}")["data"]
        if (row["modId"], row["id"], row["gameId"]) != (pid, fid, 432):
            raise ValueError("CurseForge 文件与项目不匹配")
        return row

    def resolve(self, row, project, kind):
        """Keep restricted files manual. Do not synthesize CDN download URLs."""
        name = safe_name(row["fileName"])
        entry = {
            "filename": name,
            "hashes": {"sha1": sha1(row)},
            "size": row["fileLength"],
            "source": "curseforge",
        }
        if project["id"] != row["modId"] or row.get("gameId") != 432:
            raise ValueError("文件项目不匹配")
        local = self.manual / name
        if (
            local.is_file()
            and not local.is_symlink()
            and digest(local) == entry["hashes"]["sha1"]
        ):
            return dict(entry, local=local)
        permitted = (
            project.get("allowModDistribution") is not False
            and row.get("isAvailable") is not False
        )
        url = row.get("downloadUrl") if permitted else None
        if url:
            parsed = urlparse(url)
            if (
                parsed.scheme != "https"
                or parsed.hostname not in CDNS
                or parsed.username is not None
                or parsed.port not in (None, 443)
            ):
                raise ValueError(f"无效的 CurseForge 下载地址 · {name}")
            if (
                not self.key
                and parsed.hostname == "edge.forgecdn.net"
                and parsed.path.startswith("/files/")
            ):
                mirror = parsed._replace(netloc="mod.mcimirror.top").geturl()
                return dict(entry, downloads=[url, mirror])
            return dict(entry, url=url)
        return dict(
            entry,
            manual={
                "kind": kind,
                "slug": market.ident(project["slug"]),
                "version": str(row["id"]),
                "name": name,
            },
        )

    def identify_many(self, mods, keys):
        selected = []
        for start in range(0, len(keys), 50):
            batch = keys[start : start + 50]
            checks = {
                k: (mods.files[k].stat().st_size, digest(mods.files[k])) for k in batch
            }
            known = {
                k: mods.entries[k]["source"]
                for k in batch
                if mods.entries[k]["source"].get("provider") == "curseforge"
            }
            verified = {}
            if known:
                ids = sorted({number(source["id"]) for source in known.values()})
                if len(ids) == 1:
                    rows = [self.file(next(iter(known.values()))["project"], ids[0])]
                else:
                    rows = self.request("mods/files", body={"fileIds": ids})["data"]
                lookup = {
                    (r["modId"], r["id"]): r for r in rows if r.get("gameId") == 432
                }
                for k, source in known.items():
                    row = lookup.get((source["project"], source["id"]))
                    if row and (row["fileLength"], sha1(row)) == checks[k]:
                        verified[k] = row
            missing = [k for k in batch if k not in verified]
            if missing:
                body = {"fingerprints": [fingerprint(mods.files[k]) for k in missing]}
                result = self.request("fingerprints/432", body=body)["data"]
                found = {}
                for match in result.get("exactMatches", []):
                    row = match["file"]
                    if row.get("gameId") == 432:
                        found[(row["fileLength"], sha1(row))] = row
                for k in missing:
                    if checks[k] not in found:
                        raise ValueError(
                            f"CurseForge 没有找到完全匹配的版本 · {k}。请取消勾选该文件或单独尝试 Modrinth。"
                        )
                    verified[k] = found[checks[k]]
            selected.extend(verified[k] for k in batch)
        return selected

    def plan(self, mods, project=None, version=None, repair=None):
        inst = mods.inst
        if inst.loader not in LOAD:
            raise ValueError("请选择带加载器的实例")
        if repair or isinstance(repair, list):
            roots = self.identify_many(
                mods, repair if isinstance(repair, list) else [repair]
            )
        else:
            roots = [self.file(project, version)]
        pins = {r["modId"]: r for r in roots}
        if not roots or len(pins) != len(roots):
            raise ValueError("请选择模组，每个项目只选一个版本")
        local = {}
        for name, meta in mods.entries.items():
            local.setdefault(meta["size"], []).append(name)
        checks = {}

        def installed(row):
            for name in local.get(row["fileLength"], []):
                if name not in checks:
                    checks[name] = digest(mods.files[name])
                if checks[name] == sha1(row):
                    return name
            return None

        # No need to scan historical dependency releases when all enabled jars were pinned.
        possible_previous = mods.enabled - {installed(row) for row in roots}
        chosen = {}
        blocked = set()

        def walk(pid):
            pid = number(pid)
            if pid in chosen:
                return
            if len(chosen) >= len(pins) + 100:
                raise ValueError("必需前置数量过多")
            selected = pins.get(pid)
            p = self.project(pid, "mod")
            candidates = []
            if selected is None or (mods.enabled and not installed(selected)):
                for f in self.files(pid, "mod", inst.mc, inst.loader):
                    candidates.append(f)
                    if len(candidates) >= 200 or (
                        not possible_previous and f.get("releaseType") == 1
                    ):
                        break
            if selected is None:
                if not candidates:
                    raise ValueError(
                        f"缺少与 {inst.mc} / {inst.loader} 匹配的前置 · {p['name']}"
                    )
                selected = next(
                    (f for f in candidates if installed(f) in mods.enabled), None
                )
                if not selected:
                    selected = next(
                        (f for f in candidates if f.get("releaseType") == 1),
                        candidates[0],
                    )
            if not compatible(selected, "mod", inst.mc, inst.loader):
                raise ValueError(f"{p['name']} 与 {inst.mc} / {inst.loader} 不匹配")
            match = installed(selected)
            previous = {
                name
                for f in candidates
                if (name := installed(f)) in mods.enabled and name != match
            }
            entry = self.resolve(selected, p, "mod")
            if match:
                entry.pop("manual", None)
            chosen[pid] = {
                "id": selected["id"],
                "project": pid,
                "provider": "curseforge",
                "file": entry,
                "previous": sorted(previous),
                "present": match,
                "enabled": match in mods.enabled,
                "root": pid in pins,
                "slug": p.get("slug"),
                "title": p["name"]
                + (
                    " · " + selected["displayName"]
                    if selected.get("displayName")
                    and selected["displayName"] != selected["fileName"]
                    else ""
                ),
            }
            for relation in selected.get("dependencies") or []:
                if relation["relationType"] == 3:
                    walk(relation["modId"])
                elif relation["relationType"] == 5:
                    blocked.add(number(relation["modId"]))

        for pid in pins:
            walk(pid)
        known = {
            m["source"].get("project")
            for m in mods.entries.values()
            if m["enabled"] and m["source"].get("provider") == "curseforge"
        }
        for pid in blocked:
            if (
                pid in chosen
                or pid in known
                or any(
                    installed(f) in mods.enabled
                    for f in self.files(pid, "mod", inst.mc, inst.loader)
                )
            ):
                raise ValueError(
                    f"CurseForge 声明不兼容的项目 · {pid}，请先停用冲突模组"
                )
        return list(chosen.values())
