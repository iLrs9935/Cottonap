"""Background updates for public name data, independent of downloads and game startup."""

import csv
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from uuid import uuid4

import requests

from . import VERSION, catalog

TABLES = "HMCL-dev/HMCL/main/HMCL/src/main/resources/assets/addon/"
PATHS = {
    "wiki": "Meloong-Git/PCL/main/PCLCS/Resource/WikiEntries.txt",
    "mod": TABLES + "mod.csv",
    "modpack": TABLES + "modpack.csv",
}
LABELS = {"wiki": "PCL 模组", "mod": "HMCL 模组", "modpack": "HMCL 整合包"}
MAX_BYTES = 8 * 1024 * 1024
DAY = 24 * 3600
RETRY = 3600
ERRORS = (ValueError, OSError, csv.Error, requests.RequestException)


def origins(kind, mode):
    path = PATHS[kind]
    direct = "https://raw.githubusercontent.com/" + path
    cdn = "https://cdn.jsdelivr.net/gh/" + path.replace("/main/", "@main/")
    if mode == "official":
        return (direct,)
    return (cdn, direct) if mode == "mirror" else (direct, cdn)


def etag(value):
    return (
        value
        if isinstance(value, str) and re.fullmatch(r'(?:W/)?"[!-~]{1,180}"', value)
        else ""
    )


@dataclass(frozen=True, slots=True)
class Snapshot:
    rows: tuple
    digest: str
    checked: int
    url: str
    tag: str


def load(path, kind):
    if path.stat().st_size > MAX_BYTES + 1024:
        raise ValueError("缓存过大")
    with path.open("rb") as stream:
        header = json.loads(stream.readline(1024))
        raw = stream.read(MAX_BYTES + 1)
    sha = hashlib.sha256(raw).hexdigest()
    if not isinstance(header, dict) or header.get("sha") != sha or len(raw) > MAX_BYTES:
        raise ValueError("缓存校验失败")
    stamp = header.get("checked")
    if type(stamp) is not int or stamp > time.time() or stamp < 0:
        stamp = 0
    return Snapshot(
        catalog.parse(kind, raw),
        sha,
        stamp,
        header.get("url"),
        etag(header.get("etag")),
    )


def save(path, snapshot, raw):
    meta = {
        "sha": snapshot.digest,
        "checked": snapshot.checked,
        "url": snapshot.url,
        "etag": snapshot.tag,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name("names-" + uuid4().hex + ".tmp")
    try:
        with staging.open("xb") as tmp:
            tmp.write(json.dumps(meta, separators=(",", ":")).encode() + b"\n")
            tmp.write(raw)
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def download(url, kind, old):
    headers = {"User-Agent": f"CottonapLauncher/{VERSION} (Chinese name index)"}
    if old and old.url == url and old.tag:
        headers["If-None-Match"] = old.tag
    # Send no game identifiers, queries, account tokens or platform credentials.
    with requests.get(
        url, headers=headers, stream=True, allow_redirects=False, timeout=(4, 9)
    ) as r:
        if r.status_code == 304 and "If-None-Match" in headers:
            return None, old.rows, old.digest, old.tag
        if r.status_code != 200 or int(r.headers.get("Content-Length", 0)) > MAX_BYTES:
            raise ValueError("词库响应异常")
        raw = bytearray()
        for chunk in r.iter_content(65536):
            if len(raw) + len(chunk) > MAX_BYTES:
                raise ValueError("数据过大")
            raw.extend(chunk)
        digest = hashlib.sha256(raw).hexdigest()
        if old and digest == old.digest:
            rows = old.rows
        else:
            rows = catalog.parse(kind, raw)
            if old and len(rows) < len(old.rows) * 0.9:
                raise ValueError("有效词条异常减少")
        return raw, rows, digest, etag(r.headers.get("ETag"))


class Dictionary:
    def __init__(self, data):
        self.root = data / "cache" / "mcmod"
        self._lock = threading.Lock()
        self._saved = {}
        self._retry = {}
        self._failed = []
        self._running = False
        self.revision = 0
        for kind in PATHS:
            try:
                self._saved[kind] = load(self.path(kind), kind)
            except ERRORS:
                continue
        self.index = self._build(self._saved)
        self.next_check = self._next()

    def path(self, kind):
        return self.root / (kind + ".cache")

    @staticmethod
    def _build(saved):
        return catalog.Index({k: snap.rows for k, snap in saved.items()})

    def _due(self, kind):
        old = self._saved.get(kind)
        return self._retry.get(kind, (old.checked + DAY if old else 0))

    def _next(self):
        return min(self._due(k) for k in PATHS)

    def status(self):
        with self._lock:
            latest = max((s.checked for s in self._saved.values()), default=0)
            return {
                "counts": self.index.counts,
                "revision": self.revision,
                "running": self._running,
                "checked": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(latest))
                if latest
                else "",
                "failed": list(self._failed),
                "sources": [LABELS[k] for k in self._saved],
            }

    def start(self, mode, *, manual=False):
        with self._lock:
            if self._running:
                return False
            now = time.time()
            pending = [k for k in PATHS if manual or now >= self._due(k)]
            if not pending:
                return False
            self._running = True
            self._failed = []
        threading.Thread(
            target=self._sync, args=(pending, mode), daemon=True, name="ChineseNames"
        ).start()
        return True

    def _fetch(self, kind, mode):
        old = self._saved.get(kind)
        path = self.path(kind)
        for url in origins(kind, mode):
            try:
                raw, rows, digest, tag = download(url, kind, old)
                if raw is None:
                    # Only reuse the already validated file for a conditional response.
                    with path.open("rb") as stream:
                        stream.readline(1024)
                        raw = stream.read(MAX_BYTES + 1)
                    if hashlib.sha256(raw).hexdigest() != digest:
                        raise ValueError("缓存已改变")
                snap = Snapshot(rows, digest, int(time.time()), url, tag)
                save(path, snap, raw)
                return snap
            except ERRORS:
                continue
        return None

    def _sync(self, pending, mode):
        saved = self._saved.copy()
        failed = []
        changed = False
        try:
            with ThreadPoolExecutor(max_workers=3) as workers:
                futures = {k: workers.submit(self._fetch, k, mode) for k in pending}
                for k, future in futures.items():
                    result = future.result()
                    if result is None:
                        failed.append(k)
                        continue
                    if k not in saved or result.digest != saved[k].digest:
                        changed = True
                    saved[k] = result
            index = self._build(saved) if changed else self.index
        except Exception:  # noqa: BLE001 - keep the last working snapshot if a source changes unexpectedly.
            failed, saved, index, changed = pending, self._saved, self.index, False
        with self._lock:
            self._saved = saved
            self.index = index
            self.revision += int(changed)
            self._retry = {k: t for k, t in self._retry.items() if k not in pending}
            self._retry.update({k: time.time() + RETRY for k in failed})
            self._failed = [LABELS[k] for k in self._retry]
            self._running = False
            self.next_check = self._next()
