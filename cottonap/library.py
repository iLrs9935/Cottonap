"""Local installations, mod metadata, and reversible changes to mod sets."""

import base64
import hashlib
import json
import logging
import re
import time
import tomllib
import zlib
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from PIL import Image

from . import network, zh

ARCHIVE_ERRORS = (
    OSError,
    BadZipFile,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    AttributeError,
    RuntimeError,
    EOFError,
    zlib.error,
    Image.DecompressionBombError,
)
logger = logging.getLogger(__name__)
SUFFIXES = (".jar", ".jar.ban", ".jar.disabled", ".jar.off")
LOADERS = {"neoforge": "NeoForge", "forge": "Forge", "fabric": "Fabric", "quilt": "Quilt"}
BUILTIN = {
    "minecraft",
    "neoforge",
    "forge",
    "java",
    "fabricloader",
    "quilt_loader",
    "fabric-loader",
    "javafml",
    "fml",
    "lowcodefml",
}
GROUPS = [
    ("前置库", r"lib(rary)?\b|api\b|framework|architectury|balm\b|cloth.config|kotlin|connector|core\b|前置"),
    ("性能优化", r"sodium|lithium|ferrite|embeddium|optim|culling|modernfix|memory.leak|fps|优化|性能"),
    ("食物", r"farmers?.?delight|cooking|kitchen|food|农夫|烹饪"),
    ("视觉音效", r"iris|shader|sound|visual|particle|animat|skin|zoom|oculus|ambient|光影|音效|动态"),
    ("科技机械", r"create|mekanism|applied.energistics|industrial|immersive.engineering|tech|机械|科技"),
    ("世界生成", r"terra|biome|world.gen|dimension|village|dungeon|structure|群系|地形|地牢"),
    ("建筑装饰", r"furniture|decor|building|chipped|macaw|carpent|建筑|装饰|家具|quark"),
    ("实用工具", r"hud|inventory|map|jade|jei|items|mouse|backpack|tweak|tool|地图|背包|整理"),
]


def read(path, fallback=None):
    if not path.is_file():
        return fallback
    return json.loads(path.read_text("utf-8-sig"))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def label(text):
    text = str(text).strip()
    if not text or len(text) > 56 or any(ord(c) < 32 for c in text):
        raise ValueError("名称需要 1 到 56 个字符")
    return text


def safe_name(s):
    if (
        not isinstance(s, str)
        or not s
        or s[-1] in " ."
        or len(s) > 230
        or re.search(r'[\\/:*?"<>|\x00-\x1f]', s)
        or Path(s).is_reserved()
    ):
        raise ValueError(f"不安全的文件名 {str(s)[:100]}")
    return s


def folder(root, relative):
    parts = relative.split("/")
    dest = root.joinpath(*(safe_name(x) for x in parts))
    if not dest.resolve().is_relative_to(root.resolve()):
        raise ValueError("文件路径超出实例目录")
    return dest


def require_loader(loader):
    if loader not in LOADERS:
        raise ValueError("请选择模组加载器，棉眠不提供纯原版下载")


def version_token(s):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,79}", s):
        raise ValueError("无效版本号")
    return s


@dataclass
class Instance:
    key: str
    name: str
    game: Path
    root: Path
    version: str
    mc: str
    loader: str
    build: str
    java: int
    local: bool

    @property
    def mods(self):
        return folder(self.game, "mods")

    def files(self):
        if not self.mods.exists():
            return []
        return sorted(
            (
                f
                for f in self.mods.iterdir()
                if f.is_file() and not f.is_symlink() and f.name.lower().endswith(SUFFIXES)
            ),
            key=lambda p: p.name.lower(),
        )

    def info(self):
        files = self.files()
        return {
            "key": self.key,
            "name": self.name,
            "path": str(self.game),
            "version": self.version,
            "mc": self.mc,
            "loader": self.loader,
            "build": self.build,
            "java": self.java,
            "local": self.local,
            "count": len(files),
            "enabled": sum(f.suffix.lower() == ".jar" for f in files),
        }


def external(root):
    for d in sorted((root / "versions").glob("*"), key=lambda d: d.name.lower()):
        if not d.is_dir():
            continue
        try:
            data = read(d / (d.name + ".json"))
            if not data or not data.get("mainClass"):
                continue
            args = data.get("arguments", {}).get("game", [])

            def flag(key, fallback="", args=args):
                return str(args[args.index(key) + 1]) if key in args else fallback

            loader, build = "vanilla", ""
            for token, kind in [("--fml.neoForgeVersion", "neoforge"), ("--fml.forgeVersion", "forge")]:
                if flag(token):
                    loader, build = kind, flag(token)
                    break
            else:
                for lib in data.get("libraries", []):
                    match = re.match(
                        r"(?:net\.fabricmc:fabric-loader|org\.quiltmc:quilt-loader|net\.minecraftforge:forge|net\.neoforged:neoforge):([^:]+)",
                        lib["name"],
                    )
                    if match:
                        loader = next(k for k in ("neoforge", "fabric", "quilt", "forge") if k in lib["name"])
                        build = match[1]
                        break
            mc = flag("--fml.mcVersion") or data.get("clientVersion") or data.get("inheritsFrom") or d.name
            if not re.fullmatch(r"\d+\.\d+(\.\d+)?", mc):
                match = re.search(r"\d+\.\d+(?:\.\d+)?", mc)
                if match:
                    mc = match[0]
            key = "ext-" + hashlib.sha256(str(d.resolve()).lower().encode()).hexdigest()[:20]
            yield Instance(
                key,
                d.name,
                d,
                root,
                d.name,
                mc,
                loader,
                build,
                data.get("javaVersion", {}).get("majorVersion", java_for(mc)),
                True,
            )
        except (KeyError, IndexError, ValueError, OSError, TypeError):
            continue


def java_for(mc):
    numbers = [int(x) for x in re.findall(r"\d+", mc)[:3]]
    return (
        25
        if numbers >= [26]
        else 21
        if numbers >= [1, 20, 5]
        else 17
        if numbers >= [1, 18]
        else 16
        if numbers >= [1, 17]
        else 8
    )


def limited(z, name, size=1024 * 1024):
    if z.getinfo(name).file_size > size:
        raise ValueError("元数据过大")
    return z.read(name)


def icon(z, file):
    try:
        if isinstance(file, dict):
            file = min(file.values(), key=len)
        with Image.open(BytesIO(limited(z, file.lstrip("/"), 2**21)), formats=["PNG", "JPEG", "WEBP"]) as img:
            if max(img.size) > 2048:
                return ""
            img.thumbnail((56, 56))
            buf = BytesIO()
            img.convert("RGBA").save(buf, format="PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except ARCHIVE_ERRORS:
        return ""


def metadata(file):
    base = re.sub(r"\.jar(?:\.(?:ban|disabled|off))?$", "", file.name, flags=re.IGNORECASE)
    out = {"name": base, "version": "", "ids": [], "requires": [], "icon": "", "provided": [], "valid": False}
    try:
        with ZipFile(file) as z:
            out["valid"] = True
            names = set(z.namelist())
            toml = next((n for n in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml") if n in names), "")
            if toml:
                data = tomllib.loads(limited(z, toml).decode("utf-8-sig", "replace"))
                mods = data["mods"]
                m = mods[0]
                out["ids"] = [i["modId"] for i in mods]
                out["name"] = m.get("displayName") or m["modId"]
                out["version"] = str(m.get("version", ""))
                if "$" in out["version"]:
                    manifest = (
                        limited(z, "META-INF/MANIFEST.MF").decode(errors="replace")
                        if "META-INF/MANIFEST.MF" in names
                        else ""
                    )
                    val = re.search(r"(?im)^Implementation-Version:\s*([^\r\n]+)", manifest)
                    out["version"] = val[1] if val else ""
                out["icon"] = icon(z, m.get("logoFile", data.get("logoFile", "")))
                out["requires"] = [
                    i["modId"]
                    for rows in data.get("dependencies", {}).values()
                    for i in rows
                    if i.get("mandatory", True)
                    and i.get("type", "required") == "required"
                    and i.get("side") != "SERVER"
                ]
            elif "fabric.mod.json" in names or "quilt.mod.json" in names:
                quilt = "quilt.mod.json" in names
                m = json.loads(limited(z, "quilt.mod.json" if quilt else "fabric.mod.json"))
                if quilt:
                    m = m["quilt_loader"]
                meta = m.get("metadata", m)
                out.update(
                    ids=[m["id"]],
                    name=meta.get("name") or m["id"],
                    version=str(m.get("version", "")),
                    icon=icon(z, meta.get("icon", "")),
                    provided=[s for s in m.get("provides", []) if isinstance(s, str)],
                )
                out["requires"] = [
                    s if isinstance(s, str) else s.get("id", "")
                    for s in m.get("depends", [])
                    if isinstance(s, (str, dict))
                ]
                for nested in m.get("jars", [])[:100]:
                    try:
                        with ZipFile(BytesIO(limited(z, nested["file"], 4 * 1024**2))) as inner:
                            out["provided"].append(json.loads(limited(inner, "fabric.mod.json"))["id"])
                    except ARCHIVE_ERRORS:
                        logger.debug("Could not inspect nested library in %s", base, exc_info=True)
            for mid in out["ids"][:8]:
                if not isinstance(mid, str):
                    continue
                lang = f"assets/{mid}/lang/zh_cn.json"
                if lang not in names:
                    continue
                try:
                    strings = json.loads(limited(z, lang, 2 * 1024**2))
                    for name in (
                        f"modmenu.nameTranslation.{mid}",
                        f"modmenu.name.{mid}",
                        f"mod.{mid}.name",
                        f"modname.{mid}",
                    ):
                        value = strings.get(name)
                        if isinstance(value, str) and 0 < len(value) < 80 and zh.HAN.search(value):
                            out["localized"] = value
                            break
                except ARCHIVE_ERRORS:
                    continue
                if out.get("localized"):
                    break
            if "META-INF/jarjar/metadata.json" in names:
                budget = 64 * 1024**2
                for j in json.loads(limited(z, "META-INF/jarjar/metadata.json")).get("jars", [])[:150]:
                    out["provided"].append(j["identifier"]["artifact"])
                    try:
                        path = j["path"]
                        budget -= z.getinfo(path).file_size
                        if budget < 0:
                            break
                        with ZipFile(BytesIO(limited(z, path, 16 * 1024**2))) as inner:
                            for desc in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                                if desc in inner.namelist():
                                    data = tomllib.loads(limited(inner, desc).decode("utf-8-sig"))
                                    out["provided"].extend(m["modId"] for m in data["mods"])
                                    break
                    except ARCHIVE_ERRORS:
                        logger.debug("Could not inspect nested library in %s", base, exc_info=True)
    except ARCHIVE_ERRORS:
        logger.debug("Could not parse metadata for %s", base, exc_info=True)
    for field in ("ids", "provided", "requires"):
        out[field] = [x for x in out[field] if isinstance(x, str)]
    out["name"] = str(out["name"])[:256]
    out["requires"] = sorted(set(out["requires"]) - BUILTIN - set(out["ids"]) - {""})
    title = (str(out["name"]) + " " + base).lower()
    out["category"] = next((cat for cat, pattern in GROUPS if re.search(pattern, title)), "其他")
    return out


class Library:
    def __init__(self, data, default_root):
        self.data = data
        data.mkdir(exist_ok=True, parents=True)
        self.config_file = data / "settings.json"
        self.config = {
            **network.DEFAULTS,
            "root": str(default_root),
            "player": "Player",
            "ram": 6144,
            "ramAuto": True,
            "shaderCleanup": True,
            "vramCleanup": True,
            "java": "",
            "client": "",
            "active": "",
        }
        self.config.update(read(self.config_file, {}))
        self.cache = {}
        self.scan()

    def scan(self):
        self.instances = {i.key: i for i in external(Path(self.config["root"]))}
        for path in sorted((self.data / "instances").glob("*/instance.json")):
            meta = read(path)
            obj = Instance(
                path.parent.name, game=path.parent / "game", root=self.data / "runtime", local=False, **meta
            )
            self.instances[obj.key] = obj
        if self.config["active"] not in self.instances:
            self.config["active"] = next(iter(self.instances), "")

    def choose(self, key):
        if key not in self.instances:
            raise ValueError("找不到实例，请刷新")
        self.config["active"] = key
        save(self.config_file, self.config)

    def publish(self, stage, name, mc, loader, build=""):
        require_loader(loader)
        meta = {
            "name": label(name),
            "mc": version_token(mc),
            "loader": loader,
            "version": "",
            "build": version_token(build) if build else "",
            "java": java_for(mc),
        }
        save(stage / "instance.json", meta)
        key = uuid4().hex
        final = self.data / "instances" / key
        final.parent.mkdir(exist_ok=True)
        # Windows may still be scanning files immediately after a large pack extraction.
        for attempt in range(5):
            try:
                stage.rename(final)
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) not in (5, 32) or attempt == 4 or final.exists():
                    raise
                time.sleep(0.08 * (2**attempt))
        self.scan()
        self.choose(key)
        return key

    def mods(self, inst):
        return Mods(inst, self.data / "presets" / (inst.key + ".json"), self.cache)


class Mods:
    def __init__(self, inst, settings, cache):
        self.inst, self.settings = inst, settings
        self.state = read(
            settings, {"active": "默认预设", "sets": {"默认预设": []}, "categories": {}, "sources": {}}
        )
        if not inst.local and not settings.exists():
            self.state["sources"] = read(inst.game.parent / "curseforge-sources.json", {})
        self.entries = {}
        self.files = {}
        for f in inst.files():
            key = re.sub(r"\.(ban|disabled|off)$", "", f.name, flags=re.IGNORECASE)
            if key in self.files:
                raise ValueError(f"发现同名模组的多个副本，请先整理 {key}")
            self.files[key] = f
            st = f.stat()
            fingerprint = (str(f.parent / key), st.st_mtime_ns, st.st_size)
            if fingerprint not in cache:
                cache[fingerprint] = metadata(f)
            item = dict(cache[fingerprint], file=key, enabled=f.suffix.lower() == ".jar", size=st.st_size)
            item["source"] = self.state["sources"].get(key, {})
            item["zh"], item["aliases"] = zh.local_names(item)
            item["category"] = self.state["categories"].get(key, item["category"])
            self.entries[key] = item
        self.enabled = {k for k, item in self.entries.items() if item["enabled"]}
        self.state["sets"][self.state["active"]] = sorted(self.enabled)
        self.provided = {
            mid for k in self.enabled for mid in self.entries[k]["ids"] + self.entries[k]["provided"]
        }
        loader_version = re.match(r"^(\d+)\.(\d+)", inst.build)
        if inst.loader == "fabric" and loader_version and tuple(map(int, loader_version.groups())) >= (0, 15):
            self.provided.add("mixinextras")
        for item in self.entries.values():
            item["missing"] = sorted(set(item["requires"]) - self.provided)

    def view(self):
        return {
            "items": list(self.entries.values()),
            "active": self.state["active"],
            "presets": [
                {"name": k, "count": len(set(v) & self.files.keys())} for k, v in self.state["sets"].items()
            ],
        }

    def apply(self, files):
        desired = set(files)
        moves = []
        try:
            for k in sorted((desired ^ self.enabled) & self.files.keys()):
                old = self.files[k]
                dest = old.with_name(k if k in desired else k + (".ban" if self.inst.local else ".disabled"))
                if dest.exists():
                    raise ValueError(f"目标文件已存在 {dest.name}")
                old.rename(dest)
                moves.append((dest, old))
            self.state["sets"][self.state["active"]] = sorted(desired)
            save(self.settings, self.state)
        except ARCHIVE_ERRORS:
            for new, old in reversed(moves):
                new.rename(old)
            raise

    def edit(self, action, name="", files=None, enabled=False):
        files = files or []
        if not set(files) <= self.files.keys():
            raise ValueError("模组列表已变化，请刷新")
        sets = self.state["sets"]
        current = self.state["active"]
        wanted = self.enabled
        if action == "toggle":
            wanted = wanted.union(files) if enabled else wanted.difference(files)
            if enabled:
                for key in files:
                    ids = set(self.entries[key]["ids"])
                    duplicate = next(
                        (k for k in wanted if k != key and ids.intersection(self.entries[k]["ids"])), None
                    )
                    if duplicate:
                        raise ValueError(f"存在相同模组 ID，请先停用另一个版本 · {duplicate}")
        elif action == "category":
            for f in files:
                if name:
                    self.state["categories"][f] = label(name)
                else:
                    self.state["categories"].pop(f, None)
        elif action in ("copy", "empty", "rename"):
            name = label(name)
            if name in sets:
                raise ValueError("预设名称已存在")
            if action == "rename":
                del sets[current]
            if action == "empty":
                wanted = set()
            self.state["active"] = name
        elif action == "switch":
            if name not in sets:
                raise ValueError("预设不存在")
            wanted = set(sets[name]) & self.files.keys()
            self.state["active"] = name
        elif action == "delete":
            if name == current or name not in sets:
                raise ValueError("请先切换到其他预设")
            del sets[name]
        elif action == "remove":
            if len(files) != 1:
                raise ValueError("请选择一个模组")
            key = files[0]
            old = self.files[key]
            target = folder(self.inst.game, "Cottonap-Removed/" + uuid4().hex + "/" + old.name)
            target.parent.mkdir(parents=True)
            old.rename(target)
            try:
                for values in sets.values():
                    if key in values:
                        values.remove(key)
                self.state["sources"].pop(key, None)
                self.state["categories"].pop(key, None)
                save(self.settings, self.state)
            except ARCHIVE_ERRORS:
                target.rename(old)
                raise
            return
        else:
            raise ValueError("未知操作")
        self.apply(wanted)

    def install(self, downloads, previous=()):
        """Commit staged jars together. Replace an enabled version by disabling it."""
        desired = self.enabled.difference(previous)
        added = []
        ids = set()
        self.inst.mods.mkdir(exist_ok=True)
        try:
            for file, source in downloads:
                name = safe_name(file.name)
                if not name.lower().endswith(".jar"):
                    raise ValueError("只能安装 JAR 文件")
                meta = metadata(file)
                if not meta["valid"]:
                    raise ValueError(f"文件不是有效的 JAR · {name}")
                if ids.intersection(meta["ids"]):
                    raise ValueError("下载列表包含同一模组的多个版本")
                ids.update(meta["ids"])
                for key, old in self.entries.items():
                    if set(old["ids"]).intersection(meta["ids"]) or (
                        source.get("project") and old["source"].get("project") == source["project"]
                    ):
                        desired.discard(key)
                if name in self.files:
                    if digest(self.files[name]) != digest(file):
                        raise ValueError(f"已有同名文件且内容不同 · {name}")
                else:
                    target = folder(self.inst.mods, name)
                    if target.exists():
                        raise ValueError(f"已有同名文件 · {name}")
                    file.rename(target)
                    added.append(target)
                desired.add(name)
                if source:
                    self.state["sources"][name] = source
                    if source.get("category") and name not in self.state["categories"]:
                        self.state["categories"][name] = source["category"]
            self.apply(desired)
        except ARCHIVE_ERRORS:
            for f in added:
                f.unlink(missing_ok=True)
            raise


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()
