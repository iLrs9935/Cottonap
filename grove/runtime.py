"""Launch JVMs and prepare independent game runtimes."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

import minecraft_launcher_lib as mc
import requests
from minecraft_launcher_lib._helper import get_library_path, parse_rule_list

from . import VERSION, network, shader_memory, tuning, vram
from .library import digest, folder, read, require_loader, save, version_token
from .market import download, pool, response

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def java_paths(data):
    appdata = Path(os.getenv("APPDATA", str(Path.home())))
    paths = []
    for location in [
        data / "runtime/runtime",
        appdata / ".hmcl/java",
        appdata / ".minecraft/runtime",
        Path(os.getenv("PROGRAMFILES", "C:/Program Files")) / "Java",
        Path(os.getenv("PROGRAMFILES", "C:/Program Files")) / "Eclipse Adoptium",
        Path.home() / ".jdks",
    ]:
        if location.is_dir():
            paths.extend(location.glob("**/bin/java.exe"))
    if os.environ.get("JAVA_HOME"):
        paths.append(Path(os.environ["JAVA_HOME"]) / "bin/java.exe")
    if shutil.which("java"):
        paths.append(Path(shutil.which("java")))
    result = {}
    for item in paths:
        path = item.resolve()
        release = path.parent.parent / "release"
        if not release.is_file() or not path.is_file():
            continue
        m = re.search(r'(?m)^JAVA_VERSION="(?:1\.)?(\d+)', release.read_text(errors="replace"))
        if m:
            result[str(path)] = int(m[1])
    return result


def find_java(lib, inst):
    java = lib.config.get("java", "").strip().strip('"')
    if java:
        if not Path(java).is_file() or Path(java).name.lower() not in ("java.exe", "javaw.exe"):
            raise ValueError("请在设置中选择 Java 可执行文件")
        return java
    return next((p for p, major in java_paths(lib.data).items() if major == inst.java), None)


def callback(job):
    status = ["准备游戏文件", 0]

    def update(text):
        status[0] = text.replace("Download ", "下载 ").replace("Running installer", "正在运行加载器安装程序")
        job.progress(status[0])

    def maximum(n):
        status[1] = n

    return {
        "setStatus": update,
        "setMax": maximum,
        "setProgress": lambda n: job.progress(status[0], n, max(status[1], n)),
    }


def get_json(url):
    with response(url) as r:
        return r.json()


def releases():
    urls = network.sources("versionSource", "https://piston-meta.mojang.com", network.BMCL)
    for index, origin in enumerate(urls):
        try:
            raw = get_json(origin + "/mc/game/version_manifest_v2.json")
            rows = [v for v in raw["versions"] if v["type"] == "release"]
            if not rows:
                raise ValueError("版本列表为空")
            return rows
        except (requests.RequestException, ValueError, KeyError, TypeError):
            if index + 1 == len(urls):
                raise


def prepare_base(lib, inst, job):
    """Copy verified local assets to Cottonap's own cache, download the rest from Mojang."""
    require_loader(inst.loader)
    root, ver = inst.root, inst.mc
    original = Path(lib.config["root"])
    job.progress("读取 Minecraft 版本清单")
    entry = next((v for v in releases() if v["id"] == ver), None)
    if not entry:
        raise ValueError(f"找不到 Minecraft 正式版 {ver}")
    queued = {}

    def obtain(info, relative, seed=None, immediate=False):
        path = folder(root, relative)
        if path in queued:
            return
        if path.is_file():
            if digest(path) == info["sha1"]:
                return
            path.unlink()
        candidate = seed if seed else original / relative
        if candidate.is_file() and digest(candidate) == info["sha1"]:
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(candidate, path)
        elif immediate:
            download(info, path, job.check)
        else:
            queued[path] = info

    vpath = f"versions/{ver}/{ver}"
    obtain(
        {"url": entry["url"], "hashes": {"sha1": entry["sha1"]}, "sha1": entry["sha1"]},
        vpath + ".json",
        immediate=True,
    )
    data = read(root / (vpath + ".json"))

    def spec(item):
        return dict(item, hashes={"sha1": item["sha1"]})

    source = next(
        (x.game / (x.version + ".jar") for x in lib.instances.values() if x.local and x.mc == ver), None
    )
    obtain(spec(data["downloads"]["client"]), vpath + ".jar", source)
    index = "assets/indexes/" + data["assets"] + ".json"
    obtain(spec(data["assetIndex"]), index, immediate=True)
    assets = {v["hash"]: v["size"] for v in read(root / index)["objects"].values()}
    for n, (h, size) in enumerate(assets.items()):
        if n % 25 == 0:
            job.progress("核对本地资源", n, len(assets))
        key = h[:2] + "/" + h
        obtain(
            spec({"url": "https://resources.download.minecraft.net/" + key, "sha1": h, "size": size}),
            "assets/objects/" + key,
        )
    for item in data["libraries"]:
        if "rules" in item and not parse_rule_list(item["rules"], {}):
            continue
        artifact = item.get("downloads", {}).get("artifact")
        if artifact:
            obtain(spec(artifact), "libraries/" + artifact["path"])
    pool([(v, k) for k, v in queued.items()], job, "下载游戏文件")
    if any("natives" in lib for lib in data["libraries"]):
        mc.install.install_libraries(ver, data["libraries"], str(root), callback(job))
    return data


def fabric(inst, job):
    url = f"https://meta.fabricmc.net/v2/versions/loader/{inst.mc}/{inst.build}/profile/json"
    profile = get_json(url)
    ver = version_token(profile["id"])
    for n, lib in enumerate(profile["libraries"]):
        job.progress("安装 Fabric · " + lib["name"], n, len(profile["libraries"]))
        jar = Path(get_library_path(lib["name"], inst.root))
        rel = jar.relative_to(inst.root / "libraries").as_posix()
        jar = folder(inst.root / "libraries", rel)
        link = lib["url"].rstrip("/") + "/" + rel
        checksum = lib.get("sha1")
        if not checksum:
            with response(link + ".sha1") as r:
                checksum = r.text.strip().split()[0]
        if not jar.is_file() or digest(jar) != checksum:
            jar.unlink(missing_ok=True)
            download({"url": link, "hashes": {"sha1": checksum}}, jar, job.check)
    profile["jar"] = inst.mc
    save(inst.root / "versions" / ver / (ver + ".json"), profile)
    return ver


def neoforge(lib, inst, java, base, job):
    """Seed the official installer's inputs without relying on JVM proxy discovery."""
    build = version_token(inst.build)
    url = (
        f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{build}/neoforge-{build}-installer.jar"
    )
    if not (inst.root / "launcher_profiles.json").is_file():
        mc.vanilla_launcher.create_empty_vanilla_launcher_profiles_file(str(inst.root))
    with tempfile.TemporaryDirectory(dir=lib.data, prefix=".neo-") as work:
        installer = Path(work) / "installer.jar"
        job.progress("下载 NeoForge 安装程序")
        with response(url + ".sha1") as r:
            checksum = r.text.strip().split()[0]
        download({"url": url, "hashes": {"sha1": checksum}}, installer, job.check)
        with ZipFile(installer) as z:
            profile = json.loads(z.read("install_profile.json"))
            version = json.loads(z.read("version.json"))
        if profile["minecraft"] != inst.mc:
            raise ValueError("NeoForge 版本与 Minecraft 版本不匹配")
        pending = {}

        def obtain(relative, info):
            dest = folder(inst.root / "libraries", relative)
            if dest in pending or dest.is_file() and digest(dest) == info["sha1"]:
                return
            source = folder(Path(lib.config["root"]) / "libraries", relative)
            if source.is_file() and digest(source) == info["sha1"]:
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(source, dest)
            else:
                dest.unlink(missing_ok=True)
                pending[dest] = dict(info, hashes={"sha1": info["sha1"]})

        for row in profile["libraries"] + version["libraries"]:
            job.check()
            artifact = row["downloads"]["artifact"]
            if artifact.get("url") and artifact.get("sha1"):
                obtain(artifact["path"], artifact)
        mappings = profile.get("data", {}).get("MOJMAPS", {}).get("client", "")
        if mappings.startswith("[") and "client_mappings" in base["downloads"]:
            path = Path(get_library_path(mappings[1:-1], inst.root))
            obtain(path.relative_to(inst.root / "libraries").as_posix(), base["downloads"]["client_mappings"])
        pool([(v, k) for k, v in pending.items()], job, "准备 NeoForge 运行库")
        args = [
            java,
            "-Dsun.net.client.defaultConnectTimeout=15000",
            "-Dsun.net.client.defaultReadTimeout=45000",
        ]
        proxy = urlparse(requests.utils.get_environ_proxies(url).get("https", ""))
        if proxy.scheme == "http" and proxy.hostname and proxy.port and not proxy.username:
            args.extend([f"-Dhttps.proxyHost={proxy.hostname}", f"-Dhttps.proxyPort={proxy.port}"])
        args.extend(["-jar", str(installer), "--install-client", str(inst.root)])
        log = lib.data / "logs/neoforge-install.log"
        log.parent.mkdir(exist_ok=True)
        job.progress("运行 NeoForge 官方安装程序")
        with log.open("wb") as out:
            proc = subprocess.Popen(
                args, cwd=work, stdout=out, stderr=subprocess.STDOUT, creationflags=NO_WINDOW
            )
            started = time.monotonic()
            try:
                while proc.poll() is None:
                    job.check()
                    time.sleep(0.4)
                    if time.monotonic() - started > 900:
                        raise ValueError(
                            "NeoForge 安装超时，请查看 启动器数据目录下的 logs/neoforge-install.log"
                        )
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=12)
        vid = version_token(version["id"])
        if proc.returncode or not (inst.root / "versions" / vid / (vid + ".json")).is_file():
            raise ValueError("NeoForge 安装失败，请查看 启动器数据目录下的 logs/neoforge-install.log")
        return vid


def ensure_java(lib, inst, job, base=None):
    java = find_java(lib, inst)
    if java:
        return java
    if not base:
        base = read(inst.root / "versions" / inst.version / (inst.version + ".json"))
    component = base.get("javaVersion", {}).get("component")
    if not component:
        raise ValueError(f"未找到 Java {inst.java}，请在设置中选择路径")
    job.progress(f"安装 Java {inst.java}")
    target = lib.data / "runtime"
    mc.runtime.install_jvm_runtime(component, target, callback=callback(job))
    java = mc.runtime.get_executable_path(component, target)
    if not java:
        raise ValueError("无法准备 Java，请手动指定 Java 路径")
    return java


def prepare(lib, inst, job):
    if inst.local:
        raise ValueError("已有的外部版本由原启动器维护")
    require_loader(inst.loader)
    inst.root.mkdir(exist_ok=True, parents=True)
    base = prepare_base(lib, inst, job)
    inst.java = base.get("javaVersion", {}).get("majorVersion", inst.java)
    java = ensure_java(lib, inst, job, base)
    job.progress("准备模组加载器")
    loader = inst.loader
    modloader = mc.mod_loader.get_mod_loader(loader)
    if not inst.build:
        inst.build = version_token(modloader.get_latest_loader_version(inst.mc))
    if loader == "fabric":
        vid = fabric(inst, job)
    elif loader == "neoforge":
        vid = neoforge(lib, inst, java, base, job)
    else:
        vid = modloader.install(
            inst.mc, inst.root, loader_version=inst.build, callback=callback(job), java=java
        )
    job.check()
    inst.version = vid
    manifest = inst.game.parent / "instance.json"
    save(manifest, dict(read(manifest), version=vid, build=inst.build, java=inst.java))
    return "游戏文件已就绪"


def command(lib, inst, java, account=None, game=None, heap=None):
    config = lib.config
    heap = heap or tuning.profile(inst, config)
    name = config["player"]
    offline_uuid = uuid.UUID(bytes=hashlib.md5(("OfflinePlayer:" + name).encode()).digest(), version=3)
    directory = game or inst.game
    natives = inst.root / "versions" / inst.version / "natives"
    if inst.local:
        existing = inst.game / (inst.version + "-natives")
        if existing.is_dir():
            natives = existing
    if not natives.is_dir():
        natives = lib.data / "natives" / inst.key
        natives.mkdir(parents=True, exist_ok=True)
    opts = {
        "username": account["name"] if account else name,
        "uuid": account["id"] if account else offline_uuid.hex,
        "token": account["access_token"] if account else "0",
        "executablePath": java,
        "launcherName": "Cottonap",
        "launcherVersion": VERSION,
        "gameDirectory": str(directory),
        "nativesDirectory": str(natives),
        "jvmArguments": [f"-Xms{heap['initial']}M", f"-Xmx{heap['maximum']}M", "-Dfile.encoding=UTF-8"],
    }
    args = mc.command.get_minecraft_command(inst.version, inst.root, opts)
    # A version JSON can add its own heap flags after the launcher's JVM arguments.
    args = (
        args[:1]
        + opts["jvmArguments"][:2]
        + [arg for arg in args[1:] if not re.fullmatch(r"-Xm[sx]\d+[kKmMgGtT]?", arg)]
    )
    if (
        config.get("shaderCleanup", True)
        and shader_memory.CONCURRENT not in args
        and shader_memory.eligible(inst, java, args, directory)
    ):
        args.insert(3, shader_memory.CONCURRENT)
    client = config["client"] or "00000000-0000-0000-0000-000000000000"
    args = [
        a.replace("$" + "{clientid}", client)
        .replace("$" + "{auth_xuid}", "0")
        .replace("$" + "{primary_jar_name}", inst.version + ".jar")
        for a in args
    ]
    if not account and "--userType" in args:
        args[args.index("--userType") + 1] = "legacy"
    if "-cp" in args:
        index = args.index("-cp") + 1
        libs = list(
            dict.fromkeys(
                p
                for p in args[index].split(os.pathsep)
                if p and not re.search(r"-natives-windows-(?:x86|arm64)\.jar$", p)
            )
        )
        if not Path(libs[-1]).is_file():
            parent = inst.root / "versions" / inst.mc / (inst.mc + ".jar")
            if parent.is_file():
                libs[-1] = str(parent)
                args = [
                    arg.replace(inst.version + ".jar", parent.name)
                    if arg.startswith("-DignoreList=")
                    else arg
                    for arg in args
                ]
        missing = [Path(p).name for p in libs if not Path(p).is_file()]
        if missing:
            raise ValueError("缺少运行库，请修复游戏文件 · " + "、".join(missing[:3]))
        args[index] = os.pathsep.join(libs)
    if any("$" + "{" in a for a in args):
        raise ValueError("版本文件含不支持的启动参数")
    return args


def launch(lib, inst, job, account):
    if not inst.version:
        prepare(lib, inst, job)
    java = ensure_java(lib, inst, job)
    job.progress("启动 Java")
    heap = tuning.profile(inst, lib.config)
    job.view["heap"] = heap
    args = command(lib, inst, java, account, heap=heap)
    logs = lib.data / "logs"
    logs.mkdir(exist_ok=True)
    gpu_session = None
    if lib.config.get("vramCleanup", True):
        enriched = args.copy()
        try:
            gpu_session = vram.Session(enriched, inst, logs, lib.config, job)
            args = enriched
        except (OSError, ValueError, RuntimeError):
            job.view["vram"] = {"state": "显存组件不可用，已跳过"}
    job.check()
    with (logs / (inst.key + ".log")).open("wb") as log:
        proc = subprocess.Popen(
            args,
            cwd=inst.game,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL if account else log,
            stderr=subprocess.STDOUT,
            creationflags=NO_WINDOW,
        )
    if gpu_session:
        gpu_session.start(proc)
    return proc


def login(client, job):
    auth = mc.microsoft_account
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", client):
        raise ValueError("请先保存已获 Minecraft 授权的 Microsoft 应用客户端 ID")
    pending = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            try:
                pending.append(auth.parse_auth_code_url(redirect + self.path, state))
                message = b"You may return to Cottonap now."
                self.send_response(200)
            except (KeyError, ValueError, AssertionError, IndexError):
                message = b"Invalid or expired sign-in request."
                self.send_response(400)
            self.end_headers()
            self.wfile.write(message)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 0.5
        redirect = f"http://localhost:{server.server_port}"
        url, state, verifier = auth.get_secure_login_data(client, redirect)
        job.progress("等待系统浏览器完成 Microsoft 登录")
        webbrowser.open(url)
        end = time.monotonic() + 180
        while not pending and time.monotonic() < end:
            job.check()
            server.handle_request()
    if not pending:
        raise ValueError("登录超时")
    job.progress("验证 Minecraft 账号")
    try:
        return auth.complete_login(client, None, redirect, pending[0], verifier)
    except Exception as exc:  # noqa: BLE001 - Never return authentication details to the view
        raise ValueError("Microsoft 登录失败，请确认游戏所有权和应用权限 · " + type(exc).__name__) from None
