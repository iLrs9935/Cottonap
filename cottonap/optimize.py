"""Preset-aware discovery and add-only installation of curated client improvements."""

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import dataclass

import requests

from . import market, zh
from .library import metadata


@dataclass(frozen=True)
class Mod:
    name: str
    area: str
    benefit: str
    project: str = ""


# IDs in mods.toml/fabric.mod.json are independent of the mod's distribution site and filename.
# Only entries with a pinned Modrinth project id are candidates for automatic installation.
CATALOG = {
    "sodium": Mod("Sodium", "渲染", "优化区块渲染与帧率", "AANobbMI"),
    "embeddium": Mod("Embeddium", "渲染", "优化区块渲染与帧率", "sk9rgfiA"),
    "ferritecore": Mod("FerriteCore", "内存", "复用方块状态与模型数据，减少堆占用", "uXXizFIs"),
    "modernfix": Mod("ModernFix", "内存", "优化资源加载，修复部分内存泄漏", "nmDcB62a"),
    "lithium": Mod("Lithium", "逻辑", "降低物理运算与生物逻辑开销", "gvQqBUqZ"),
    "immediatelyfast": Mod("ImmediatelyFast", "渲染", "批量处理界面与实体绘制", "5ZwdcRci"),
    "entityculling": Mod("Entity Culling", "渲染", "跳过被遮挡的实体渲染", "NNAgCjsB"),
    "dynamic_fps": Mod("Dynamic FPS", "后台", "窗口失焦时降低帧率与后台负载", "LQ3K71Q1"),
    "gpumemleakfix": Mod("GPU Memory Leak Fix", "显存", "回收遗留的纹理与帧缓冲"),
    "optifine": Mod("OptiFine", "渲染", "替换默认渲染管线"),
    "rubidium": Mod("Rubidium", "渲染", "优化区块渲染"),
    "vulkanmod": Mod("VulkanMod", "渲染", "使用 Vulkan 渲染管线"),
    "moreculling": Mod("More Culling", "渲染", "剔除不可见的面"),
    "badoptimizations": Mod("BadOptimizations", "渲染", "降低客户端的重复计算"),
    "enhancedblockentities": Mod("Enhanced Block Entities", "渲染", "优化方块实体渲染"),
    "memoryleakfix": Mod("Memory Leak Fix", "内存", "修复已知内存泄漏"),
    "saturn": Mod("Saturn", "内存", "减少游戏对象的内存占用"),
    "smoothboot": Mod("Smooth Boot", "后台", "控制启动时的线程开销"),
    "krypton": Mod("Krypton", "网络", "优化网络传输"),
    "clumps": Mod("Clumps", "逻辑", "合并经验球，减少实体数量"),
    "c2me": Mod("C2ME", "区块", "并行处理区块任务"),
    "noisium": Mod("Noisium", "区块", "优化地形生成"),
    "fastload": Mod("Fastload", "区块", "优化世界加载"),
    "starlight": Mod("Starlight", "区块", "加快光照计算"),
    "phosphor": Mod("Phosphor", "区块", "优化光照引擎"),
    "canary": Mod("Canary", "逻辑", "优化游戏刻与物理运算"),
    "radium": Mod("Radium", "逻辑", "优化游戏逻辑"),
    "radon": Mod("Radon", "区块", "优化光照计算"),
    "fastquit": Mod("FastQuit", "后台", "后台完成世界保存"),
    "fpsreducer": Mod("FPS Reducer", "后台", "降低挂机与后台负载"),
    "threadtweak": Mod("ThreadTweak", "后台", "调整工作线程分配"),
    "servercore": Mod("ServerCore", "逻辑", "优化服务端游戏刻"),
    "rrls": Mod("Remove Reloading Screen", "后台", "减少资源重载时的等待"),
}
ALIASES = {
    "dynamicfps": "dynamic_fps",
    "dynamic-fps": "dynamic_fps",
    "radiumreforged": "radium",
    "fpsreducer2": "fpsreducer",
    "vulkanmod_extra": "vulkanmod",
    "smoothboot_reloaded": "smoothboot",
    "chlorine": "rubidium",
    "memory_leak_fix": "memoryleakfix",
    "lithium-fabric": "lithium",
}
RENDERERS = {"sodium", "embeddium", "rubidium", "optifine", "vulkanmod"}
PROJECTS = {m.project: k for k, m in CATALOG.items() if m.project}
FALLBACK = re.compile(
    r"(?<![a-z0-9])("
    + "|".join(map(re.escape, [*CATALOG, *ALIASES]))
    + r")(?=\.jar|[-_.+ ](?:fabric|neo|forge|mc|v?\d|quilt|universal|[A-Z]\d))",
    re.IGNORECASE,
)


def ids(item):
    raw = {v.lower() for v in item["ids"] + item["provided"]}
    keys = {ALIASES.get(v, v) for v in raw}
    source = item["source"]
    if source.get("provider") == "modrinth" and source.get("project") in PROJECTS:
        keys.add(PROJECTS[source["project"]])
    if not item["ids"]:
        match = FALLBACK.search(item["file"])
        if match:
            key = match[1].lower()
            keys.add(ALIASES.get(key, key))
    if "embeddium" in keys:
        keys.discard("rubidium")  # Forge releases declare a second id for compatibility
    if "embeddium" in keys or "rubidium" in keys:
        keys.discard("sodium")
    return keys


def inventory(mods):
    found = []
    for item in mods.entries.values():
        for key in sorted(ids(item) & CATALOG.keys()):
            entry = CATALOG[key]
            found.append(
                {
                    "id": key,
                    "zh": zh.lookup(key, entry.name),
                    "name": entry.name,
                    "area": entry.area,
                    "benefit": entry.benefit,
                    "enabled": item["enabled"],
                    "version": item["version"],
                    "file": item["file"],
                    "inferred": not item["ids"],
                }
            )
    return sorted(found, key=lambda v: (not v["enabled"], v["name"].lower()))


def fingerprint(mods):
    payload = (
        mods.inst.key,
        mods.inst.mc,
        mods.inst.loader,
        mods.state["active"],
        [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in mods.files.values()],
    )
    return hashlib.sha256(repr(payload).encode()).hexdigest()


def candidates(mods):
    if mods.inst.loader == "vanilla":
        return [], ["原版实例不支持安装模组，请新建带加载器的实例。"]
    detected = {k for m in mods.entries.values() for k in ids(m)}
    if "optifine" in mods.inst.version.lower():
        detected.add("optifine")
    choices = [key for key, v in CATALOG.items() if v.project and key not in detected]
    messages = []

    def exclude(keys, reason):
        if any(k in choices for k in keys):
            choices[:] = [k for k in choices if k not in keys]
            if reason:
                messages.append(reason)

    if detected & RENDERERS:
        enabled = {k for m in mods.entries.values() if m["enabled"] for k in ids(m)}
        if len(enabled & RENDERERS) > 1:
            messages.append("检测到多个渲染器，请在模组管理中检查是否重复启用。")
        exclude(RENDERERS, "已有区块渲染器，跳过同类推荐。")
    elif "oculus" in detected or mods.inst.loader == "forge":
        exclude({"sodium"}, "")
    elif "iris" in detected or mods.inst.loader in ("fabric", "quilt"):
        exclude({"embeddium"}, "")
    if detected & {"optifine", "vulkanmod"}:
        exclude({"immediatelyfast", "entityculling", "modernfix"}, "已避开可能与替代渲染管线冲突的项目。")
    if detected & {"canary", "radium"}:
        exclude({"lithium"}, "已存在同类逻辑优化。")
    if "fpsreducer" in detected:
        exclude({"dynamic_fps"}, "已安装后台降帧模组。")
    return choices, messages


def lookup(inst, key):
    entry = CATALOG[key]
    for v in market.versions(entry.project, inst.mc, inst.loader):
        if (
            v["project_id"] == entry.project
            and v["version_type"] == "release"
            and inst.mc in v["game_versions"]
            and inst.loader in v["loaders"]
            and v.get("status", "listed") == "listed"
            and any(f["filename"].lower().endswith(".jar") for f in v["files"])
        ):
            return v


def recommendations(mods):
    keys, notes = candidates(mods)
    options = []
    failed = []
    missing = []

    def check(k):
        try:
            return lookup(mods.inst, k)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            return False

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(copy_context().run, check, key) for key in keys]
        for key, future in zip(keys, futures):
            v = future.result()
            entry = CATALOG[key]
            if v is False:
                failed.append(entry.name)
            elif not v:
                missing.append(entry.name)
            elif key == "embeddium" and any(o["id"] == "sodium" for o in options):
                continue
            else:
                options.append(
                    {
                        "id": key,
                        "zh": zh.lookup(key, entry.name),
                        "name": entry.name,
                        "area": entry.area,
                        "benefit": entry.benefit,
                        "version": v["version_number"],
                        "release": v["id"],
                        "size": market.main_file(v, ".jar")["size"],
                    }
                )
    if failed:
        notes.append("联网检查失败，可重新扫描 · " + "、".join(failed))
    if missing:
        notes.append("没有匹配的正式版 · " + "、".join(missing))
    return {"options": options, "notes": notes, "partial": bool(failed)}


def install(lib, inst, selected, stamp, job, writable):
    def current():
        writable(inst)
        m = lib.mods(inst)
        if inst.key != lib.config["active"] or fingerprint(m) != stamp:
            raise ValueError("实例或预设已经变化，请重新扫描")
        return m

    mods = current()
    keys, _ = candidates(mods)
    if (
        not isinstance(selected, dict)
        or not selected
        or not selected.keys() <= set(keys)
        or len(selected.keys() & RENDERERS) > 1
    ):
        raise ValueError("请选择当前实例缺少的兼容优化模组")
    job.progress("检查正式版与必需前置")
    roots = []
    for key, release in selected.items():
        job.check()
        v = market.api("version/" + market.ident(release))
        if (
            v["id"] != release
            or v["project_id"] != CATALOG[key].project
            or v["version_type"] != "release"
            or v.get("status", "listed") != "listed"
        ):
            raise ValueError("推荐版本已变化，请重新扫描")
        roots.append(v)
    known = {
        CATALOG[k].project: None
        for item in mods.entries.values()
        if item["enabled"]
        for k in ids(item) & CATALOG.keys()
        if CATALOG[k].project
    }
    plan = market.plan(mods, roots=roots, known_projects=known)
    for row in plan:
        if row["previous"] or (row["present"] and not row["enabled"]):
            raise ValueError("需要更换或开启已有版本，请在模组管理中确认 · " + row["title"])
        if row["root"]:
            row["category"] = "性能优化"

    def verify(jars):
        existing = current()
        present = {k for item in existing.entries.values() for k in ids(item)}
        for path, source in jars:
            info = metadata(path)
            expected = PROJECTS.get(source["project"])
            if expected and (not info["ids"] or expected not in ids(dict(info, source={}, file=path.name))):
                raise ValueError("下载内容与推荐项目不符 · " + path.name)
            if (
                not info["valid"]
                or set(info["ids"]) & present
                or path.name in existing.files
                or any(old["source"].get("project") == source["project"] for old in existing.entries.values())
            ):
                raise ValueError("已有相同模组或前置，未改动预设 · " + path.name)
            present.update(ids(dict(info, source={}, file=path.name)))

    market.apply_plan(lib, inst, plan, job, before_commit=verify)
    count = sum(not r["enabled"] and not r["root"] for r in plan)
    return f"已安装 {len(roots)} 个优化模组和 {count} 个必需前置 · {inst.name}"
