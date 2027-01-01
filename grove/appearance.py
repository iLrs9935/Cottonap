"""Appearance settings stay local unless a player explicitly updates their Java profile."""

import base64
import json
import re
import shutil
import tomllib
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4
from zipfile import ZipFile

import requests
from PIL import Image

from .library import safe_name
from .resources import directory

PROFILE = "https://api.minecraftservices.com/minecraft/profile"
SKIN_SOURCES = {
    "LittleSkin": {"type": "CustomSkinAPI", "root": "https://littleskin.cn/csl/"},
    "Mojang": {"type": "MojangAPI"},
    "LocalSkin": {
        "type": "Legacy",
        "skin": "LocalSkin/skins/{USERNAME}.png",
        "model": "auto",
        "cape": "LocalSkin/capes/{USERNAME}.png",
        "elytra": "LocalSkin/elytras/{USERNAME}.png",
    },
}
FLAGS = {
    "DisableSelfModel",
    "DisableOtherModel",
    "DisableSelfHands",
    "UseCompatibilityRenderer",
    "DisablePlayerRender",
}
MAX_PNG = 1024 * 1024


def child(root, *parts):
    for part in parts:
        root = directory(root, safe_name(part))
    return root


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.is_junction():
        raise ValueError("无效的资源目录")
    if path.exists():
        backup = path.with_name(path.name + "." + uuid4().hex[:12] + ".bak")
        shutil.copyfile(path, backup)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def config(inst):
    return child(inst.game, "CustomSkinLoader", "CustomSkinLoader.json")


def ysm_path(inst):
    for kind in ("client", "common"):
        path = child(inst.game, "config", f"yes_steve_model-{kind}.toml")
        if path.is_file():
            return path
    return None


def models(inst):
    return child(inst.game, "config", "yes_steve_model", "custom")


def skin(raw):
    if len(raw) > MAX_PNG:
        raise ValueError("皮肤文件不能超过 1 MB")
    try:
        with Image.open(BytesIO(raw), formats=["PNG"]) as im:
            if im.size not in ((64, 64), (64, 32)) or getattr(im, "is_animated", False):
                raise ValueError("请使用 64×64 或 64×32 的 PNG 皮肤")
            im.load()
            out = BytesIO()
            im.convert("RGBA").save(out, format="PNG")
            return out.getvalue()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("请使用有效的 PNG 皮肤") from exc


def uri(raw):
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def read_skin(path):
    with path.open("rb") as f:
        return skin(f.read(MAX_PNG + 1))


def local_skin(inst, player):
    return child(inst.game, "CustomSkinLoader", "LocalSkin", "skins", player + ".png")


def sources(inst):
    path = config(inst)
    if not path.is_file():
        return {"loadlist": []}
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("皮肤配置异常")
    data = json.loads(path.read_text("utf-8-sig"))
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("loadlist"), list)
        or not all(isinstance(v, dict) for v in data["loadlist"])
    ):
        raise ValueError("皮肤配置异常")
    return data


def inspect(lib, inst, player):
    entries = lib.mods(inst).entries.values()

    def mod(ids):
        rows = [i for i in entries if set(i["ids"] + i["provided"]) & ids]
        return (
            "enabled"
            if any(i["enabled"] for i in rows)
            else "disabled"
            if rows
            else "missing"
        )

    result = {
        "player": player,
        # The universal 15.x jar advertises the bootstrap ID even on NeoForge.
        "csl": mod(
            {"customskinloader", "custom_skin_loader", "customskinloader-bootstrap"}
        ),
        "ysm": mod({"yes_steve_model", "ysm"}),
        "models": [],
        "flags": {},
        "priority": "",
        "preview": "",
        "errors": [],
    }
    try:
        data = sources(inst)
        if data["loadlist"]:
            result["priority"] = str(data["loadlist"][0].get("name", ""))[:48]
        path = local_skin(inst, player)
        if path.is_file():
            result["preview"] = uri(read_skin(path))
    except (ValueError, OSError):
        result["errors"].append("无法读取本地皮肤或配置")
    try:
        root = models(inst)
        if root.is_dir():

            def walk(base, depth):
                for p in base.iterdir():
                    if p.is_symlink() or p.is_junction():
                        continue
                    if p.is_dir():
                        if (p / "ysm.json").is_file():
                            yield p
                        elif depth < 16:
                            yield from walk(p, depth + 1)
                    elif p.suffix.lower() in (".ysm", ".zip"):
                        yield p

            result["models"] = sorted(
                p.relative_to(root).as_posix() for p in walk(root, 0)
            )
        path = ysm_path(inst)
        if path:
            result["config"] = path.name
            data = tomllib.loads(path.read_text("utf-8-sig"))
            for section in ("general", "extra_player_render"):
                for k, v in data.get(section, {}).items():
                    if k in FLAGS and isinstance(v, bool):
                        result["flags"][k] = v
    except (OSError, ValueError, AttributeError):
        result["errors"].append("无法读取 YSM 配置")
    return result


def priority(inst, source, player, raw=None, model="auto"):
    if source not in SKIN_SOURCES or model not in ("default", "slim", "auto"):
        raise ValueError("皮肤配置异常")
    data = sources(inst)
    active = {"name": source, **SKIN_SOURCES[source]}
    if source == "LocalSkin":
        path = local_skin(inst, player)
        if not raw and not path.is_file():
            raise ValueError("请先选择皮肤")
        active["model"] = model
        if raw:
            replace(path, skin(raw))
    old = data["loadlist"]
    previous = next(
        (e for e in old if str(e.get("name", "")).lower() == source.lower()), {}
    )
    active = {**previous, **active}
    rest = [e for e in old if str(e.get("name", "")).lower() != source.lower()]
    if not old:
        rest = [{"name": n, **v} for n, v in SKIN_SOURCES.items() if n != source]
    data["loadlist"] = [active, *rest]
    replace(
        config(inst), json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    )


def set_flags(inst, values):
    path = ysm_path(inst)
    if not path or not isinstance(values, dict) or not values:
        raise ValueError("请先启动一次游戏以生成 YSM 配置")
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    for k, v in values.items():
        if k not in FLAGS or type(v) != bool:
            raise ValueError("无效的 YSM 选项")
        text, n = re.subn(
            r"(?m)^([ \t]*" + k + r"[ \t]*=[ \t]*)(true|false)(?=[ \t]*(?:#|\r?$))",
            lambda m, flag=v: m[1] + str(flag).lower(),
            text,
        )
        if n != 1:
            raise ValueError("YSM 配置已改变，请刷新")
    parsed = tomllib.loads(text)
    if any(
        parsed.get(
            "extra_player_render" if k == "DisablePlayerRender" else "general", {}
        ).get(k)
        != v
        for k, v in values.items()
    ):
        raise ValueError("YSM 配置已改变，请刷新")
    if raw != path.read_bytes():
        raise ValueError("YSM 配置已改变，请刷新")
    replace(
        path, text.encode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")
    )


def import_model(inst, path):
    if (
        path.suffix.lower() not in {".ysm", ".zip"}
        or not 0 < path.stat().st_size <= 512 * 1024 * 1024
    ):
        raise ValueError("请选择有效的 YSM 或 ZIP 模型")
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as z:
            if (
                len(z.infolist()) > 20000
                or sum(i.file_size for i in z.infolist()) > 1024**3
                or not any(
                    n.split("/")[-1].lower() == "ysm.json" or n.lower().endswith(".ysm")
                    for n in z.namelist()
                )
            ):
                raise ValueError("压缩包中没有 YSM 模型")
            for name in z.namelist():
                for part in name.rstrip("/").split("/"):
                    safe_name(part)
    root = models(inst)
    root.mkdir(parents=True, exist_ok=True)
    dest = child(root, path.name)
    if dest.exists():
        raise ValueError("同名资源已存在，未覆盖")
    with NamedTemporaryFile(dir=root, delete=False) as f:
        stage = Path(f.name)
    try:
        shutil.copyfile(path, stage)
        stage.rename(dest)
    finally:
        stage.unlink(missing_ok=True)


def profile(account, action, variant, raw):
    if not account:
        raise ValueError("请先登录 Microsoft 账号")
    if action not in ("upload", "reset", "preview") or variant not in (
        "classic",
        "slim",
    ):
        raise ValueError("无效的皮肤操作")
    if action == "upload" and not raw:
        raise ValueError("请先选择皮肤")
    options = {
        "headers": {"Authorization": "Bearer " + account["access_token"]},
        "allow_redirects": False,
        "timeout": (5, 18),
    }
    if action == "preview":
        r = requests.get(PROFILE, **options)
        if r.status_code != 200:
            raise ValueError("读取正版皮肤失败，请重新登录")
        row = next(
            (v for v in r.json().get("skins", []) if v.get("state") == "ACTIVE"), {}
        )
        match = re.fullmatch(
            r"https?://textures\.minecraft\.net/texture/([a-fA-F0-9]{32,128})",
            row.get("url", ""),
        )
        if not match:
            raise ValueError("账号当前没有自定义皮肤")
        with requests.get(
            "https://textures.minecraft.net/texture/" + match[1],
            stream=True,
            timeout=(5, 10),
            allow_redirects=False,
        ) as img:
            if img.status_code != 200:
                raise ValueError("读取皮肤图片失败")
            return {
                "preview": uri(skin(img.raw.read(MAX_PNG + 1))),
                "variant": str(row.get("variant", "CLASSIC")).lower(),
            }
    if action == "reset":
        r = requests.delete(PROFILE + "/skins/active", **options)
    else:
        r = requests.post(
            PROFILE + "/skins",
            files={"file": ("skin.png", skin(raw), "image/png")},
            data={"variant": variant},
            **options,
        )
    if r.status_code not in (200, 204):
        raise ValueError("正版皮肤修改失败，请检查授权或稍后再试")
    return True
