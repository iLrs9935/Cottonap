"""Stable GitHub releases. Only offer portable ZIPs; never execute an update."""

import hashlib
import json
import re
import threading
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests

from . import VERSION
from .resources import directory

REPO = "iLrs9935/Cottonap"
HOME = "https://github.com/" + REPO
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
MIRROR = "https://gh-proxy.com/"
LIMIT = 128 * 1024 * 1024


def semver(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"v?\d{1,6}\.\d{1,6}\.\d{1,6}", value
    ):
        raise ValueError("无效的发布版本")
    return tuple(map(int, value.removeprefix("v").split(".")))


def release(data):
    tag = data["tag_name"]
    ver = semver(tag)
    if data.get("draft") or data.get("prerelease"):
        raise ValueError("请使用稳定版")
    filename = "Cottonap-" + tag.removeprefix("v") + "-win64.zip"
    url = HOME + "/releases/download/" + tag + "/" + filename
    result = {
        "latest": tag,
        "newer": ver > semver(VERSION),
        "page": HOME + "/releases/tag/" + tag,
    }
    for item in data.get("assets", []):
        digest = item.get("digest") or ""
        if (
            item.get("name") == filename
            and item.get("browser_download_url") == url
            and re.fullmatch("sha256:[0-9a-fA-F]{64}", digest)
            and 0 < item.get("size", 0) <= LIMIT
        ):
            result.update(
                asset=url, sha=digest[7:].lower(), size=item["size"], file=filename
            )
            break
    return result


def origins(mode):
    if mode == "official":
        return ("",)
    return (MIRROR, "") if mode == "mirror" else ("", MIRROR)


def fetch(prefix):
    with requests.get(
        prefix + API,
        headers={"User-Agent": "Cottonap/" + VERSION},
        timeout=(4, 9),
        stream=True,
        allow_redirects=False,
    ) as r:
        if r.status_code != 200:
            raise ValueError("未能读取稳定版本")
        data = bytearray()
        for chunk in r.iter_content(65536):
            data.extend(chunk)
            if len(data) > 2 * 1024 * 1024:
                raise ValueError("版本响应过大")
        result = release(json.loads(data))
        return {**result, "via": "mirror" if prefix else "official"}


class Updater:
    def __init__(self):
        self.lock = threading.Lock()
        self.view = {"status": "idle"}
        self.next_check = 0
        self.mode = None

    def check(self, mode, manual=False):
        now = time.time()
        with self.lock:
            if self.view["status"] == "checking" or (
                not manual and self.mode == mode and now < self.next_check
            ):
                return self.view.copy()
            self.mode = mode
            self.view = {**self.view, "status": "checking"}
            threading.Thread(target=self._check, args=(mode,), daemon=True).start()
            return self.view.copy()

    def _check(self, mode):
        result = {"status": "failed"}
        for prefix in origins(mode):
            try:
                result = {**fetch(prefix), "status": "ready"}
                break
            except (
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ):
                continue
        now = time.time()
        with self.lock:
            self.next_check = now + (3600 if result["status"] == "failed" else 86400)
            self.view = {**result, "checked": time.strftime("%Y-%m-%d %H:%M")}

    def download(self, root, mode, job):
        selected = self.view.copy()
        if (
            not selected.get("newer")
            or not selected.get("asset")
            or selected["status"] != "ready"
        ):
            raise ValueError("没有可下载的更新")
        if selected["via"] == "mirror":
            # A third party must not supply both an executable archive and its only checksum.
            try:
                direct = fetch("")
            except (
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ):
                raise ValueError("暂时无法向 GitHub 验证版本，请稍后重试") from None
            if any(
                direct.get(k) != selected[k] for k in ("latest", "sha", "asset", "size")
            ):
                raise ValueError("镜像版本与官方不一致，请重新检查")
        dest = directory(root, "updates")
        dest.mkdir(exist_ok=True)
        output = dest / selected["file"]
        if output.exists() or output.is_symlink():
            raise ValueError("同名资源已存在，未覆盖")
        for prefix in origins(mode):
            with NamedTemporaryFile(dir=dest, suffix=".part", delete=False) as f:
                stage = Path(f.name)
            try:
                sha = hashlib.sha256()
                with (
                    requests.get(
                        prefix + selected["asset"], stream=True, timeout=(6, 22)
                    ) as r,
                    stage.open("wb") as out,
                ):
                    r.raise_for_status()
                    if not r.url.startswith("https://"):
                        raise ValueError("无效下载源")
                    for chunk in r.iter_content(128 * 1024):
                        job.check()
                        if out.tell() + len(chunk) > selected["size"]:
                            raise ValueError("更新包校验失败")
                        sha.update(chunk)
                        out.write(chunk)
                        job.progress("下载棉眠更新", out.tell(), selected["size"])
                if (
                    stage.stat().st_size != selected["size"]
                    or sha.hexdigest() != selected["sha"]
                ):
                    raise ValueError("更新包校验失败")
                job.check()
                stage.rename(output)
                return "下载完成，已校验 SHA-256 · " + output.name
            except (requests.RequestException, ValueError):
                continue
            finally:
                stage.unlink(missing_ok=True)
        raise ValueError("更新下载或校验失败，请前往发布页")
