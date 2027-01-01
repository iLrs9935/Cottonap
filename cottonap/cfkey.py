"""User scoped API-key storage. Never include the secret in launcher state or logs."""

import ctypes
import os
from ctypes import wintypes
from pathlib import Path
from uuid import uuid4

from .portable import preview_index


def key_names():
    yield "COTTONAP_CURSEFORGE_API_KEY"
    suffix = "_CURSEFORGE_API_KEY"
    names = {}
    for name in os.environ.keys() | _inherited.keys():
        if name.endswith(suffix):
            index = preview_index(name[:-len(suffix)])
            if index is not None:
                names[index] = name
    for idx in sorted(names):
        yield names[idx]
    yield "CURSEFORGE_API_KEY"


_inherited = {}


def isolate_credentials():
    """Remove settings intended for Cottonap from the environment inherited by the game and its mods."""
    for name in tuple(key_names()):
        if name in os.environ:
            _inherited[name] = os.environ.pop(name)


class Blob(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("data", ctypes.c_void_p)]


def protect(raw, decrypt=False):
    crypt = ctypes.windll.crypt32
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    buf = ctypes.create_string_buffer(raw)
    source = Blob(len(raw), ctypes.addressof(buf))
    dest = Blob()
    if not operation(
        ctypes.byref(source), None, None, None, None, 1, ctypes.byref(dest)
    ):
        raise ValueError("Windows 无法读取或保护密钥，请在当前 Windows 账号下重新配置")
    try:
        return ctypes.string_at(dest.data, dest.length)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dest.data))


def environment():
    for name in tuple(key_names()):
        value = os.getenv(name, _inherited.get(name, "")).strip()
        if not value and os.name == "nt":
            import winreg

            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, "Environment"
                ) as registry:
                    value = winreg.QueryValueEx(registry, name)[0].strip()
            except OSError:
                pass
        if value:
            return value
    return ""


class KeyStore:
    def __init__(self, data):
        self.path = Path(data) / "curseforge.dpapi"

    def read(self):
        if self.path.exists():
            try:
                return protect(self.path.read_bytes(), decrypt=True).decode("ascii")
            except (ValueError, OSError):
                return ""
        return environment()

    def status(self):
        if self.path.exists():
            return "saved" if self.read() else "invalid"
        return "env" if environment() else "none"

    def write(self, value):
        if not value:
            self.path.unlink(missing_ok=True)
            return
        tmp = self.path.with_suffix("." + uuid4().hex)
        try:
            tmp.write_bytes(protect(value.encode("ascii")))
            tmp.replace(self.path)
        finally:
            tmp.unlink(missing_ok=True)
