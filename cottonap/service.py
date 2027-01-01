"""Desktop bridge. Only expose the explicit call dispatcher to the WebView."""

import os
import re
import secrets
import shutil
import subprocess
import threading
import time
import webbrowser
from contextvars import copy_context
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil
import requests

from . import (
    VERSION,
    appearance,
    catalog,
    catalog_sync,
    cfpack,
    curseforge,
    market,
    network,
    optimize,
    resources,
    runtime,
    screenshots,
    shader_memory,
    tuning,
    updates,
    zh,
)
from .cfkey import KeyStore
from .library import Library, read, require_loader, safe_name, save


class Cancelled(Exception):
    pass


def explain(exc):
    if isinstance(exc, requests.RequestException):
        code = getattr(exc.response, "status_code", None)
        return "下载或查询失败，请检查网络后重试" + (
            f" · HTTP {code}" if code else f" · {type(exc).__name__}"
        )
    if isinstance(exc, subprocess.CalledProcessError):
        return f"加载器安装失败，退出码 {exc.returncode}，请检查 Java 和网络"
    if isinstance(exc, PermissionError):
        return "文件被占用或无写入权限，请先退出对应游戏"
    if isinstance(exc, Cancelled):
        return "任务已取消"
    if isinstance(exc, KeyError):
        return f"项目缺少必要信息 · {exc}"
    return str(exc)[:400] or type(exc).__name__


class Job:
    def __init__(self, name):
        self.cancel = threading.Event()
        self.view = {
            "id": secrets.token_hex(8),
            "name": name,
            "status": "running",
            "detail": "正在准备",
            "n": 0,
            "total": 0,
            "time": time.strftime("%H:%M"),
        }

    def check(self):
        if self.cancel.is_set():
            raise Cancelled()

    def progress(self, detail, n=0, total=0):
        self.check()
        self.view.update(detail=detail, n=n, total=total)


class Service:
    def __init__(self, data, root, *, online_updates=False):
        self.lib = Library(data, root)
        self.account = None
        self.plans = {}
        self.pending_skin = None
        self.jobs = []
        self.lock = threading.RLock()
        self.procs = {}
        self.window = None
        self.maximized = False
        self.cfkeys = KeyStore(data)
        self.dictionary = catalog_sync.Dictionary(data)
        self.online_updates = online_updates
        self.updater = updates.Updater()
        self.check_update()
        self.check_dictionary()

    def check_update(self, manual=False):
        cfg = self.lib.config
        if manual or (
            self.online_updates
            and cfg["autoUpdate"]
            and time.time() >= self.updater.next_check
        ):
            return self.updater.check(cfg["githubSource"], manual)
        return self.updater.view.copy()

    def check_dictionary(self, *, manual=False):
        config = self.lib.config
        if manual or (
            self.online_updates
            and config["autoDictionary"]
            and time.time() >= self.dictionary.next_check
        ):
            self.dictionary.start(config["communitySource"], manual=manual)

    def curse(self):
        mode = self.lib.config["communitySource"]
        key = self.cfkeys.read()
        if not key and mode == "official":
            raise ValueError(
                "CurseForge 官方源需要 API 密钥，可在设置切回自动或镜像优先"
            )
        backup = None
        if mode == "mirror" and key:
            return curseforge.Client(
                "", self.lib.data, curseforge.Client(key, self.lib.data)
            )
        if mode == "auto" and key:
            backup = curseforge.Client("", self.lib.data)
        return curseforge.Client(key, self.lib.data, backup)

    @property
    def busy(self):
        return self.jobs and self.jobs[0].view["status"] == "running"

    def writable(self, inst):
        if inst.key in self.procs:
            raise ValueError("请先关闭正在运行的游戏")
        for proc in psutil.process_iter(["name"]):
            try:
                if (proc.info["name"] or "").lower() not in ("java.exe", "javaw.exe"):
                    continue
                cwd = Path(proc.cwd())
                args = proc.cmdline()
                target = cwd
                if "--gameDir" in args and args.index("--gameDir") + 1 < len(args):
                    target = cwd / args[args.index("--gameDir") + 1]
                if inst.game.resolve() in (cwd.resolve(), target.resolve()):
                    raise ValueError("这个实例正在其他启动器中运行")
            except (psutil.Error, OSError, AttributeError):
                continue

    def start(self, name, func):
        if self.busy:
            raise ValueError("请等待当前任务完成")
        job = Job(name)
        self.jobs.insert(0, job)
        del self.jobs[30:]

        def work():
            try:
                result = func(job)
                job.view.update(status="done", detail=result, n=1, total=1)
            except Exception as exc:  # noqa: BLE001 - Convert worker and bridge errors into UI messages
                job.view.update(
                    status="cancelled" if isinstance(exc, Cancelled) else "error",
                    detail=explain(exc),
                )

        context = copy_context()
        context.run(network.limit.set, network.Limiter(network.pref("speedLimit")))
        threading.Thread(target=context.run, args=(work,), daemon=True).start()
        return job.view["id"]

    def state(self):
        lib = self.lib
        instances = []
        memory = tuning.physical()
        for item in lib.instances.values():
            info = item.info()
            info["heap"] = tuning.profile(item, lib.config, info["enabled"], memory)
            config = read(lib.data / "presets" / (item.key + ".json"), {})
            info["preset"] = config.get("active", "默认预设")
            info["sets"] = list(config.get("sets", {"默认预设": []}))
            instances.append(info)
        return {
            "version": VERSION,
            "dictionary": self.dictionary.status(),
            "curseforge": self.cfkeys.status(),
            "instances": instances,
            "config": lib.config,
            "data": str(lib.data),
            "account": self.account["name"] if self.account else "",
            "java": runtime.java_paths(lib.data),
            "memory": memory[0],
        }

    def open_game(self, inst, job):
        signals = (
            shader_memory.Signals(inst.game)
            if self.lib.config["shaderCleanup"]
            else None
        )
        # The launch policy is a snapshot of the active preset, not just installed filenames.
        if signals or self.lib.config["vramCleanup"]:
            try:
                active = [
                    r
                    for r in optimize.inventory(self.lib.mods(inst))
                    if r["enabled"] and not r["inferred"]
                ]
                job.view["optimizers"] = active
            except (OSError, ValueError):
                job.view["optimizers"] = []
        proc = runtime.launch(self.lib, inst, job, self.account)
        self.procs[inst.key] = proc

        def watch():
            if signals:
                try:
                    shader_memory.watch(proc, signals, self.lib.config, job, inst)
                except Exception:  # noqa: BLE001 - keep tracking the game even if the optional monitor fails.
                    job.view["shaderMemory"] = {"state": "监测不可用，游戏仍可正常运行"}
            code = proc.wait()
            with self.lock:
                self.procs.pop(inst.key, None)
                if code and job.view["status"] == "done":
                    job.view.update(
                        status="error",
                        detail=f"游戏意外退出 · 代码 {code}，请查看游戏日志",
                    )

        threading.Thread(target=watch, daemon=True).start()
        time.sleep(1.2)
        if proc.poll() is not None:
            raise ValueError(f"游戏启动失败 · 代码 {proc.returncode}，请查看游戏日志")
        return f"已启动游戏进程 · 内存上限 {job.view['heap']['maximum']} MB"

    def sign_in(self, job):
        self.account = runtime.login(self.lib.config["client"], job)
        return "已登录 · " + self.account["name"]

    def call(self, method, args=None):
        try:
            return {"ok": True, "value": self.dispatch(method, args or {})}
        except Exception as exc:  # noqa: BLE001 - Convert worker and bridge errors into UI messages
            return {"ok": False, "error": explain(exc)}

    def dispatch(self, method, a):
        token = network.policy.set(self.lib.config.copy())
        dictionary_token = catalog.current.set(self.dictionary.index)
        try:
            return self._dispatch(method, a)
        finally:
            network.policy.reset(token)
            catalog.current.reset(dictionary_token)

    def _dispatch(self, method, a):
        lib = self.lib
        if method in ("screenshots", "screenshot"):
            inst = lib.instances.get(a.get("key"))
            if not inst:
                raise ValueError("请先选择游戏实例")
            if method == "screenshots":
                return screenshots.listing(inst)
            return screenshots.preview(
                inst, a.get("name"), a.get("stamp"), large=a.get("large") is True
            )
        if method in ("optimization", "recommend"):
            inst = lib.instances.get(a.get("key"))
            if not inst:
                raise ValueError("请先选择游戏实例")
            mods = lib.mods(inst)
            stamp = optimize.fingerprint(mods)
            if method == "recommend":
                if a.get("stamp") != stamp:
                    raise ValueError("模组或预设已变化，请重新扫描")
                return optimize.recommendations(mods)
            try:
                self.writable(inst)
                running = False
            except ValueError:
                running = True
            return {
                "installed": optimize.inventory(mods),
                "stamp": stamp,
                "running": running,
                "preset": mods.state["active"],
            }
        if method == "heap":
            inst = lib.instances.get(a.get("key"))
            if not inst:
                return None
            return tuning.profile(inst, lib.config)
        if method == "dictionary_update":
            self.check_dictionary(manual=True)
            return self.dictionary.status()
        if method == "check_update":
            return self.check_update(True)
        if method == "release_page":
            return webbrowser.open(updates.HOME + "/releases/latest")
        if method == "poll":
            self.check_dictionary()
            return {
                "dictionary": self.dictionary.status(),
                "jobs": [j.view.copy() for j in self.jobs],
                "running": list(self.procs),
                "updates": self.check_update(),
            }
        if method == "cancel":
            if self.busy:
                self.jobs[0].cancel.set()
            return
        if method == "window":
            if a["action"] == "min":
                self.window.minimize()
            elif a["action"] == "max":
                self.window.restore() if self.maximized else self.window.maximize()
                self.maximized = not self.maximized
            elif a["action"] == "close":
                if self.busy:
                    raise ValueError("请先结束当前任务")
                self.window.destroy()
            return
        if method == "cf_web":
            return webbrowser.open(curseforge.webpage(**a))
        if method == "cf_configure":
            value = a.get("value", "").strip()
            if a.get("clear"):
                self.cfkeys.write("")
            else:
                client = curseforge.Client(value, lib.data)
                client.validate()
                if value:
                    self.cfkeys.write(value)
            with self.lock:
                self.plans.clear()
            return self.state()
        if method == "cf_categories":
            return [
                {
                    **c,
                    "name": zh.category(c["name"])
                    if lib.config["language"] == "zh"
                    else c["name"],
                }
                for c in self.curse().categories(a["kind"])
            ]
        if method in ("search", "versions"):
            params = dict(a)
            source = params.pop("source", "modrinth")
            if params.get("kind") in resources.DIRS:
                if source not in ("modrinth", "curseforge"):
                    raise ValueError("未知下载源")
                provider = self.curse() if source == "curseforge" else market
                if method == "versions":
                    return provider.options(**params)
                return provider.search(**params)
            if source == "curseforge":
                client = self.curse()
                return (
                    zh.discover(client.search, params, source, market.session())
                    if method == "search"
                    else client.options(**params)
                )
            if source != "modrinth":
                raise ValueError("未知下载源")
            return (
                zh.discover(market.search, params, source, market.session())
                if method == "search"
                else market.options(**params)
            )
        if method == "worlds":
            return resources.worlds(lib.instances[a["key"]])
        if method == "releases":
            return [r["id"] for r in runtime.releases()]
        if method == "website":
            return webbrowser.open(
                "https://modrinth.com/"
                + market.ident(a["kind"])
                + "/"
                + market.ident(a["slug"])
            )
        if method == "appearance_link":
            return webbrowser.open(
                {
                    "littleskin": "https://littleskin.cn/user/player",
                    "help": "https://manual.littleskin.cn/newbee/csl",
                    "ysm": "https://yesstevemodel.github.io/wiki/faq/",
                    "vanilla": "https://www.minecraft.net/msaprofile/mygames/editskin",
                }[a["page"]]
            )
        if method == "appearance":
            inst = lib.instances[a["key"]]
            return appearance.inspect(
                lib,
                inst,
                self.account["name"] if self.account else lib.config["player"],
            )
        if method == "sample_skin":
            self.pending_skin = appearance.read_skin(
                Path(__file__).resolve().parents[1] / "ui/mianmian.png"
            )
            return appearance.uri(self.pending_skin)
        if method == "skin_profile":
            if not self.account or self.account["name"] != a.get("player"):
                raise ValueError("请先登录 Microsoft 账号")
            if a["action"] != "preview" and a.get("confirm") is not True:
                raise ValueError("请确认皮肤操作")
            return appearance.profile(
                self.account,
                a["action"],
                a.get("variant", "classic"),
                self.pending_skin,
            )
        if method == "pick":
            import webview

            mode = a["kind"]
            dialog = (
                webview.FileDialog.FOLDER if mode == "root" else webview.FileDialog.OPEN
            )
            selection = self.window.create_file_dialog(
                dialog,
                allow_multiple=mode == "jar",
                file_types=()
                if mode == "root"
                else (
                    {
                        "jar": "Mod (*.jar)",
                        "pack": "Modrinth (*.mrpack)",
                        "skin": "Minecraft skin (*.png)",
                        "ysm": "YSM (*.ysm;*.zip)",
                        "cfpack": "CurseForge (*.zip)",
                        "java": "Java (*.exe)",
                    }[mode],
                ),
            )
            if not selection:
                return
            if mode == "skin":
                self.pending_skin = appearance.read_skin(Path(selection[0]))
                return appearance.uri(self.pending_skin)
            if mode == "ysm":
                with self.lock:
                    if self.busy:
                        raise ValueError("请等待当前任务完成")
                    inst = lib.instances[a["key"]]
                    self.writable(inst)
                    appearance.import_model(inst, Path(selection[0]))
                    return True
            if mode in ("java", "root"):
                return selection[0]
            a = {
                "key": a.get("key"),
                "files": selection,
                "source": "curseforge" if mode == "cfpack" else "modrinth",
            }
            method = "import_pack" if mode in ("pack", "cfpack") else "import_jars"
        elif method in ("import_pack", "import_jars"):
            raise ValueError("请通过文件选择器导入")

        with self.lock:
            if method == "state":
                return self.state()
            if method == "folder":
                inst = lib.instances.get(a.get("key"))
                dirs = {
                    "data": lib.data,
                    "root": Path(lib.config["root"]),
                    "cf_manual": lib.data / "CurseForge",
                }
                if inst:
                    dirs.update(
                        game=inst.game,
                        mods=inst.mods,
                        logs=inst.game / "logs",
                        archive=inst.game / "Cottonap-Removed",
                    )
                if inst and a["type"] == "ysm":
                    dirs["ysm"] = appearance.models(inst)
                if inst and a["type"] == "csl":
                    dirs["csl"] = appearance.child(inst.game, "CustomSkinLoader")
                if inst and a["type"] == "screenshots":
                    dirs["screenshots"] = screenshots.directory(inst)
                if inst and a["type"] in resources.DIRS:
                    dirs[a["type"]] = resources.target(
                        inst, a["type"], a.get("world", "")
                    )
                if a["type"] == "updates":
                    dirs["updates"] = resources.directory(lib.data, "updates")
                dest = dirs[a["type"]]
                if a["type"] == "logs" and not dest.is_dir():
                    dest = lib.data / "logs"
                if a["type"] != "root":
                    dest.mkdir(parents=True, exist_ok=True)
                if not dest.is_dir():
                    raise ValueError("目录不存在")
                os.startfile(str(dest))
                return
            if self.busy:
                raise ValueError("请等待当前任务完成")
            if method == "download_update":
                return self.start(
                    "下载棉眠更新",
                    lambda j: self.updater.download(
                        lib.data, lib.config["githubSource"], j
                    ),
                )
            if method == "refresh":
                lib.scan()
                return self.state()
            if method == "settings":
                player = a["player"].strip()
                if not re.fullmatch(r"[A-Za-z0-9_]{1,16}", player):
                    raise ValueError("离线昵称支持 1 到 16 位英文字母、数字和下划线")
                ram = int(a["ram"])
                auto = a.get("ramAuto", lib.config["ramAuto"])
                cleanup = a.get("shaderCleanup", lib.config["shaderCleanup"])
                vram = a.get("vramCleanup", lib.config["vramCleanup"])
                if not all(isinstance(item, bool) for item in (auto, cleanup, vram)):
                    raise ValueError("无效的内存模式")
                if not auto and not 1024 <= ram <= tuning.physical()[0]:
                    raise ValueError("分配内存需在 1024 MB 和本机物理内存之间")
                root = Path(a["root"].strip())
                if not root.is_absolute() or (
                    str(root) != lib.config["root"] and not (root / "versions").is_dir()
                ):
                    raise ValueError("请选择含有 versions 子目录的 .minecraft 文件夹")
                client = a["client"].strip()
                if client and not re.fullmatch("[a-fA-F0-9-]{36}", client):
                    raise ValueError("请填写正确的客户端 ID，或留空")
                java = a["java"].strip().strip('"')
                if java and (
                    not Path(java).is_file()
                    or Path(java).name.lower() not in ("java.exe", "javaw.exe")
                ):
                    raise ValueError("请指定有效的 java.exe 或 javaw.exe")
                options = network.settings({**lib.config, **a})
                if client != lib.config["client"]:
                    self.account = None
                self.plans.clear()
                lib.config.update(
                    **options,
                    player=player,
                    ram=ram,
                    ramAuto=auto,
                    shaderCleanup=cleanup,
                    vramCleanup=vram,
                    java=java,
                    client=client,
                    root=str(root),
                )
                lib.scan()
                save(lib.config_file, lib.config)
                self.check_dictionary()
                if self.updater.mode != lib.config["githubSource"]:
                    self.updater.next_check = 0
                self.check_update()
                return self.state()
            if method == "choose":
                lib.choose(a["key"])
                return self.state()
            if method == "login":
                return self.start("登录 Microsoft", self.sign_in)
            if method == "logout":
                self.account = None
                return self.state()
            if method == "create":
                with TemporaryDirectory(dir=lib.data) as temp:
                    stage = Path(temp) / "new"
                    (stage / "game/mods").mkdir(parents=True)
                    lib.publish(
                        stage,
                        a["name"],
                        a["mc"],
                        a["loader"],
                        a.get("build", "").strip(),
                    )
                return self.state()
            if method == "install_pack":
                if a.get("source") == "curseforge":
                    client = self.curse()
                    return self.start(
                        "下载 CurseForge 整合包",
                        lambda j: cfpack.install_pack(
                            client, lib, a["project"], a["version"], j
                        ),
                    )
                return self.start(
                    "下载整合包", lambda j: market.install_pack(lib, a["version"], j)
                )
            if method == "import_pack":
                if a.get("source") == "curseforge":
                    client = self.curse()
                    return self.start(
                        "导入 CurseForge 整合包",
                        lambda j: cfpack.import_pack(
                            client, lib, Path(a["files"][0]), j
                        ),
                    )
                return self.start(
                    "导入整合包",
                    lambda j: market.import_pack(lib, Path(a["files"][0]), j),
                )
            inst = lib.instances.get(a.get("key"))
            if not inst:
                raise ValueError("请先选择游戏实例")
            if method == "mods":
                return lib.mods(inst).view()
            self.writable(inst)
            if method == "appearance_apply":
                player = self.account["name"] if self.account else lib.config["player"]
                if player != a.get("player") or inst.key != lib.config["active"]:
                    raise ValueError("请重新选择实例")
                if a["action"] == "ysm":
                    appearance.set_flags(inst, a["flags"])
                elif a["action"] == "priority":
                    appearance.priority(
                        inst,
                        a["source"],
                        player,
                        self.pending_skin if a.get("selected") else None,
                        a.get("model", "auto"),
                    )
                else:
                    raise ValueError("无效的皮肤操作")
                return True
            if method == "install_resource":
                client = self.curse() if a["source"] == "curseforge" else None
                return self.start(
                    "安装游戏资源",
                    lambda job: resources.install(inst, a, job, client, self.writable),
                )
            if method == "edit":
                lib.mods(inst).edit(**a["edit"])
                self.plans.clear()
                return lib.mods(inst).view()
            if method == "import_jars":

                def local(job):
                    with TemporaryDirectory(dir=inst.game) as temp:
                        jars = []
                        for file in a["files"]:
                            f = Path(file)
                            job.progress(f"导入 {f.name}")
                            dest = Path(temp) / safe_name(f.name)
                            if dest.exists():
                                raise ValueError("存在同名文件")
                            shutil.copyfile(f, dest)
                            jars.append((dest, {}))
                        lib.mods(inst).install(jars)
                        return f"已导入 {len(jars)} 个模组"

                return self.start("本地模组", local)
            if method == "prepare" or (method == "launch" and not inst.version):
                require_loader(inst.loader)
            if method == "launch":
                return self.start(
                    "启动 " + inst.name, lambda j: self.open_game(inst, j)
                )
            if method == "prepare":
                return self.start(
                    "准备游戏文件", lambda j: runtime.prepare(lib, inst, j)
                )
            if method == "optimize":
                if inst.key != lib.config["active"]:
                    raise ValueError("请选择当前游戏实例")
                self.plans.clear()
                return self.start(
                    "自动优化 · " + inst.name,
                    lambda j: optimize.install(
                        lib, inst, a["selected"], a["stamp"], j, self.writable
                    ),
                )
            if method == "install":
                if a["token"] not in self.plans:
                    raise ValueError("安装清单已过期，请重新解析")
                key, plan, stamp = self.plans.pop(a["token"])
                if inst.key != key or stamp != self.stamp(inst):
                    raise ValueError("实例内容已变化，请重新解析")
                if plan[0].get("provider") == "curseforge":
                    client = self.curse()

                    def install_cf(job):
                        cfpack.require_available((r["file"] for r in plan), job)
                        return market.apply_plan(lib, inst, plan, job, client.key)

                    return self.start("安装 CurseForge 模组和前置", install_cf)
                return self.start(
                    "安装模组和前置", lambda j: market.apply_plan(lib, inst, plan, j)
                )
            if method != "plan":
                raise ValueError("未知操作")
            mods = lib.mods(inst)
            stamp = self.stamp(inst)
        if a.get("source") == "curseforge":
            rows = self.curse().plan(
                mods, a.get("project"), a.get("version"), a.get("repair")
            )
        else:
            rows = market.plan(mods, a.get("version"), a.get("repair"))
        # Freeze labels for the preview and eventual install, even if the dictionary refreshes.
        for row in rows:
            if (
                row.get("provider", "modrinth") == "modrinth"
                and row["project"] == a.get("project")
                and not a.get("repair")
                and isinstance(a.get("slug"), str)
                and catalog.SLUG.fullmatch(a["slug"])
            ):
                row["slug"] = a["slug"]
            row["target"] = row["present"] or zh.filename(row)
        token = secrets.token_hex(16)
        with self.lock:
            if len(self.plans) >= 20:
                self.plans.pop(next(iter(self.plans)))
            self.plans[token] = (inst.key, rows, stamp)
        return {
            "token": token,
            "items": [
                {
                    "name": row["title"],
                    "file": row["target"],
                    "previous": row["previous"],
                    "enabled": row["enabled"],
                    "present": row["present"],
                    "size": row["file"]["size"],
                    "root": row["root"],
                    "manual": row["file"].get("manual"),
                    "local": bool(row["file"].get("local")),
                }
                for row in rows
            ],
        }

    @staticmethod
    def stamp(inst):
        return [(f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in inst.files()]
