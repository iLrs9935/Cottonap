"""Build optional client components against public loader APIs. No game or mod files are required."""

import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import requests

SOURCE = Path(__file__).resolve().parent
BASE = SOURCE.parent
DEPS = BASE / "build/gpu-deps"
TARGET = BASE / "build/cottonap-gpu"
API = {
    "net/neoforged/neoforge/21.1.200/neoforge-21.1.200-universal.jar": "bad2e2d951a275f1063600b432223d3fb5c18345f6bfde204517b51cb25720da",
    "net/neoforged/fancymodloader/loader/4.0.42/loader-4.0.42.jar": "182fcee7ed6e2be4c815bd08d2c766d355c58ab1e227b6ffd84ed26a0f71b6d6",
    "net/neoforged/mergetool/2.0.0/mergetool-2.0.0-api.jar": "0260881294d8b218afe3d673f084d3745a55c28b35205d07d5e62d7f22202a00",
    "net/neoforged/bus/8.0.5/bus-8.0.5.jar": "705e24f37752809499a5cd0c7dd31eaabf3d933c5d3b2060168e94e9ef62593a",
    "net/fabricmc/fabric-loader/0.16.14/fabric-loader-0.16.14.jar": "9ed7b7f4197153ad97d71b4b9cd9148989e8f0c600934b035ce45f3ef003efc0",
}


def dependency(path, expected):
    repo = (
        "https://maven.fabricmc.net/"
        if path.startswith("net/fabricmc/")
        else "https://maven.neoforged.net/releases/"
    )
    target = DEPS / Path(path).name
    if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
        result = requests.get(repo + path, timeout=(10, 70))
        result.raise_for_status()
        if hashlib.sha256(result.content).hexdigest() != expected:
            raise ValueError("API checksum mismatch: " + path)
        target.write_bytes(result.content)
    return str(target)


def build():
    DEPS.mkdir(parents=True, exist_ok=True)
    cp = os.pathsep.join(dependency(k, v) for k, v in API.items())
    manifest = "Manifest-Version: 1.0\r\nAutomatic-Module-Name: org.cottonap.vram\r\n\r\n"
    neo = """modLoader="javafml"
loaderVersion="[4,)"
license="All Rights Reserved"
[[mods]]
modId="cottonapvram"
version="1.0.0"
displayName="Cottonap VRAM"
description="Client-side release of idle rendering buffers."
"""
    fabric = json.dumps(
        {
            "schemaVersion": 1,
            "id": "cottonapvram",
            "name": "Cottonap VRAM",
            "version": "1.0.0",
            "environment": "client",
            "entrypoints": {"client": ["org.cottonap.vram.FabricClient"]},
        }
    )
    with TemporaryDirectory(dir=DEPS) as tmp:
        subprocess.run(
            [
                "javac",
                "-proc:none",
                "--release",
                "21",
                "-encoding",
                "UTF-8",
                "-classpath",
                cp,
                "-d",
                tmp,
                *map(str, sorted(SOURCE.glob("*.java"))),
            ],
            check=True,
        )
        for kind, entry, meta, data in [
            ("neoforge", "NeoClient", "META-INF/neoforge.mods.toml", neo),
            ("fabric", "FabricClient", "fabric.mod.json", fabric),
        ]:
            dest = TARGET / kind / "org/cottonap/cottonapvram/1.0.0/cottonapvram-1.0.0.jar"
            dest.parent.mkdir(parents=True, exist_ok=True)
            with ZipFile(dest, "w") as z:
                z.writestr(ZipInfo("META-INF/MANIFEST.MF"), manifest)
                z.writestr(ZipInfo(meta), data)
                for path in sorted(Path(tmp).rglob("*.class")):
                    if path.stem in {"Bridge", "Pool", entry}:
                        z.writestr(
                            ZipInfo(path.relative_to(tmp).as_posix()),
                            path.read_bytes(),
                            compress_type=ZIP_DEFLATED,
                        )
            print(kind, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
