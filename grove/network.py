"""Per-request source policy. No arbitrary mirror redirects or forwarding authorization."""

import ipaddress
import socket
import threading
import time
from contextvars import ContextVar
from urllib.parse import urlparse

DEFAULTS = {
    "fileSource": "auto",
    "versionSource": "auto",
    "communitySource": "auto",
    "downloadThreads": 6,
    "speedLimit": 0,
    "modNames": "chinese",
    "fileNames": "original",
    "translate": True,
    "autoDictionary": True,
    "language": "zh",
    "autoUpdate": True,
    "githubSource": "auto",
}
MCIM = "https://mod.mcimirror.top"
BMCL = "https://bmclapi2.bangbang93.com"
policy = ContextVar("network_policy", default=None)


def settings(values):
    result = {k: values.get(k, v) for k, v in DEFAULTS.items()}
    for key in ("fileSource", "versionSource", "communitySource", "githubSource"):
        if result[key] not in ("auto", "mirror", "official"):
            raise ValueError("无效下载源")
    for key, lo, hi in [("downloadThreads", 1, 16), ("speedLimit", 0, 100)]:
        if type(result[key]) is not int or not lo <= result[key] <= hi:
            raise ValueError("无效并发数或速度限制")
    if (
        result["modNames"] not in ("chinese", "original", "file")
        or result["fileNames"] not in ("original", "chinese")
        or type(result["translate"]) is not bool
        or type(result["autoDictionary"]) is not bool
        or type(result["autoUpdate"]) is not bool
        or result["language"] not in ("zh", "en")
    ):
        raise ValueError("无效的模组显示设置")
    return result


def pref(key):
    return (policy.get() or {}).get(key, DEFAULTS[key])


def sources(key, official, mirror):
    mode = pref(key)
    if mode == "official" or mirror == official:
        return [official]
    return [mirror, official] if mode == "mirror" else [official, mirror]


def urls(raw, cf_key=None):
    options = []
    for url in raw:
        if not url:
            continue
        parsed = urlparse(url)
        host = parsed.hostname
        path = parsed.path
        mirror = None
        if (
            parsed.scheme == "https"
            and not parsed.username
            and parsed.port in (None, 443)
        ):
            if (
                host in ("cdn.modrinth.com", "cdn-raw.modrinth.com")
                and path.startswith("/data/")
                or host == "edge.forgecdn.net"
                and not cf_key
                and path.startswith("/files/")
            ):
                mirror = MCIM + path
            elif host == "resources.download.minecraft.net":
                mirror = BMCL + "/assets" + path
            elif host in (
                "libraries.minecraft.net",
                "maven.fabricmc.net",
                "maven.neoforged.net",
                "maven.minecraftforge.net",
            ):
                mirror = BMCL + "/maven" + path
            elif host in (
                "piston-data.mojang.com",
                "piston-meta.mojang.com",
                "launchermeta.mojang.com",
            ):
                mirror = BMCL + path
        if host == "mod.mcimirror.top" and pref("fileSource") == "official":
            continue
        options.extend(sources("fileSource", url, mirror) if mirror else [url])
    if not options:
        raise ValueError("没有匹配所选来源的下载地址")
    return list(dict.fromkeys(options))


class Limiter:
    """One transfer budget shared by all workers of this job."""

    def __init__(self, rate):
        self.rate = rate * 1024 * 1024
        self.lock = threading.Lock()
        self.next = 0

    def wait(self, size, check):
        if not self.rate:
            return
        with self.lock:
            self.next = max(time.monotonic(), self.next) + size / self.rate
            target = self.next
        while (left := target - time.monotonic()) > 0:
            check()
            time.sleep(min(left, 0.1))


limit = ContextVar("speed_budget", default=None)


def public_node(host):
    if (
        not host
        or "." not in host
        or host.endswith((".local", ".internal", ".localhost"))
    ):
        return False
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        return bool(addresses) and all(
            ipaddress.ip_address(record[4][0]).is_global for record in addresses
        )
    except (OSError, ValueError):
        return False
