"""Read an instance's local screenshot album. The webview never receives a file URL."""

import base64
import stat
import time
from functools import lru_cache
from io import BytesIO
from threading import BoundedSemaphore

from PIL import Image, ImageOps

from .library import folder, safe_name

SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
DECODERS = BoundedSemaphore(2)
MAX_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 40_000_000


def directory(inst):
    path = folder(inst.game, "screenshots")
    if path.is_symlink() or path.is_junction() or (path.exists() and not path.is_dir()):
        raise ValueError("无法访问该实例的截图目录")
    return path


def _stat(path):
    if path.suffix.lower() not in SUFFIXES:
        raise ValueError("不支持的截图格式")
    safe_name(path.name)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or path.is_symlink() or path.is_junction():
        raise ValueError("请使用截图目录中的普通图片文件")
    return info


def _stamp(info):
    return f"{info.st_mtime_ns}:{info.st_size}:{info.st_ino}"


def listing(inst):
    root = directory(inst)
    if not root.exists():
        return []
    items = []
    for path in root.iterdir():
        try:
            info = _stat(path)
            when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(info.st_mtime))
        except (ValueError, OSError, OverflowError):
            continue
        items.append(
            (
                info.st_mtime_ns,
                {
                    "name": path.name,
                    "date": when,
                    "bytes": info.st_size,
                    "stamp": _stamp(info),
                },
            )
        )
    items.sort(key=lambda item: (-item[0], item[1]["name"].casefold()))
    return [row for _, row in items]


def _decode(path, bounds):
    with DECODERS:
        try:
            with Image.open(path, formats=("PNG", "JPEG", "WEBP")) as frame:
                w, h = frame.size
                if w * h > MAX_PIXELS or max(w, h) > 32768:
                    raise ValueError("截图分辨率过高，请在文件夹中查看原图")
                frame.thumbnail(bounds, Image.Resampling.LANCZOS, reducing_gap=2)
                ImageOps.exif_transpose(frame, in_place=True)
                buf = BytesIO()
                if frame.has_transparency_data:
                    mime = "webp"
                    frame.save(buf, "WEBP", quality=87)
                else:
                    mime = "jpeg"
                    frame.convert("RGB").save(buf, "JPEG", quality=87)
        except (Image.DecompressionBombError, OSError, SyntaxError, EOFError) as exc:
            raise ValueError("暂时无法预览，图片可能损坏或尚未保存完成") from exc
    return {
        "url": f"data:image/{mime};base64,"
        + base64.b64encode(buf.getvalue()).decode("ascii"),
        "width": w,
        "height": h,
    }


@lru_cache(maxsize=36)
def _thumbnail(path, stamp):
    return _decode(path, (540, 350))


def preview(inst, name, stamp, *, large=False):
    path = directory(inst) / safe_name(name)
    try:
        info = _stat(path)
    except FileNotFoundError as exc:
        raise ValueError("截图已移走，请刷新") from exc
    if _stamp(info) != stamp:
        raise ValueError("截图已变化，请刷新")
    if info.st_size > MAX_BYTES:
        raise ValueError("截图超过 64 MiB，请在文件夹中查看原图")
    return _decode(path, (1920, 1200)) if large else _thumbnail(path, stamp)
