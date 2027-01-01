import ctypes
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

import webview

from cottonap.cfkey import isolate_credentials
from cottonap.portable import portable_profile
from cottonap.service import Service

BUNDLE = Path(__file__).resolve().parent
BASE = (
    Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else BUNDLE
)
TEST = "--self-test" in sys.argv


def game_root():
    candidates = (
        BASE / ".minecraft",
        BASE.parent / ".minecraft",
        Path(os.environ["APPDATA"]) / ".minecraft",
    )
    return next((p for p in candidates if (p / "versions").is_dir()), candidates[-1])


def boot():
    isolate_credentials()
    temp = tempfile.TemporaryDirectory(prefix="cottonap-test-") if TEST else None
    data, extra_lock = (Path(temp.name), None) if temp else portable_profile(BASE)
    if not TEST:
        kernel = ctypes.windll.kernel32
        kernel.CreateMutexW.restype = ctypes.c_void_p
        for mutex in ("Local\\CottonapLauncherDesktop", extra_lock):
            if not mutex:
                continue
            handle = kernel.CreateMutexW(None, False, mutex)
            if handle and kernel.GetLastError() == 183:
                ctypes.windll.user32.MessageBoxW(
                    None,
                    "棉眠正在运行，请先退出已打开的启动器。",
                    "Cottonap · 棉眠",
                    64,
                )
                return
    service = Service(data, game_root(), online_updates=not TEST)

    class Bridge:
        def call(self, method, args):
            return service.call(method, args)

    webview.settings["ALLOW_FILE_URLS"] = False
    webview.settings["DRAG_REGION_DIRECT_TARGET_ONLY"] = True
    webview.settings["SHOW_DEFAULT_MENUS"] = False
    webview.settings["ALLOW_DOWNLOADS"] = False
    win = webview.create_window(
        "Cottonap · 棉眠",
        html=(BUNDLE / "ui/index.html").read_text("utf-8"),
        js_api=Bridge(),
        width=1190,
        height=790,
        min_size=(940, 630),
        frameless=True,
        hidden=TEST,
        easy_drag=False,
        background_color="#faf4e9",
        text_select=True,
    )
    service.window = win

    def closing():
        if service.busy:
            return False

    def verify():
        report = {}
        try:
            for _ in range(45):
                title = win.evaluate_js(
                    "document.querySelector('.welcome')?.textContent || ''"
                )
                if title:
                    break
                time.sleep(0.2)
            report["home"] = title
            report["title"] = win.evaluate_js("document.title")
            report["expected"] = len(service.lib.instances)
            report["ok"] = (
                title == "欢迎回家，棉棉已经等你很久了。"
                and report["title"] == "Cottonap · 棉眠"
            )
            if report["expected"]:
                win.evaluate_js("document.querySelector('.chooseGame')?.click()")
                for _ in range(25):
                    report["rows"] = win.evaluate_js(
                        "document.querySelectorAll('.instance').length"
                    )
                    if report["rows"]:
                        break
                    time.sleep(0.1)
                report["ok"] &= report["rows"] == report["expected"]
        except Exception:  # noqa: BLE001 - Record native test failures
            report["error"] = traceback.format_exc()
        finally:
            (BASE / "self-test.json").write_text(
                json.dumps(report, ensure_ascii=False), "utf-8"
            )
            win.destroy()

    win.events.closing += closing
    webview.start(
        verify if TEST else None,
        gui="edgechromium",
        icon=str(BUNDLE / "ui/cottonap.ico"),
        private_mode=True,
        storage_path=str(data / "WebView"),
    )
    if temp:
        temp.cleanup()


if __name__ == "__main__":
    try:
        boot()
    except Exception:
        (BASE / "startup-error.log").write_text(traceback.format_exc(), "utf-8")
        if not TEST:
            ctypes.windll.user32.MessageBoxW(
                None,
                "启动失败，请查看程序目录中的 startup-error.log",
                "Cottonap · 棉眠",
                16,
            )
        raise
