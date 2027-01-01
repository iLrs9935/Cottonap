"""Create shareable archives from an explicit source manifest and a fresh Windows distribution."""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from grove import VERSION

BASE = Path(__file__).resolve().parent
MANIFEST = [
    ".github/workflows/windows.yml",
    ".gitignore",
    ".gitattributes",
    "README.md",
    "docs/home.png",
    "docs/appearance.png",
    "build.ps1",
    "main.py",
    "release.py",
    "notices.py",
    "requirements.txt",
    "murmurhash2-LICENSE.txt",
    "grove/__init__.py",
    "grove/catalog.py",
    "grove/catalog_sync.py",
    "tests/test_catalog.py",
    "grove/cfkey.py",
    "grove/cfpack.py",
    "grove/curseforge.py",
    "grove/gpu.py",
    "grove/library.py",
    "grove/market.py",
    "grove/optimize.py",
    "grove/network.py",
    "grove/zh.py",
    "tests/test_discovery.py",
    "tests/test_optimize.py",
    "ui/optimize-smoke.mjs",
    "ui/cottage.webp",
    "ui/cat.webp",
    "ui/scenery.md",
    "grove/runtime.py",
    "grove/service.py",
    "grove/appearance.py",
    "grove/resources.py",
    "grove/updates.py",
    "ui/locale.js",
    "ui/feature-smoke.mjs",
    "tests/test_cottonap.py",
    "grove/screenshots.py",
    "tests/test_screenshots.py",
    "grove/shader_memory.py",
    "grove/tuning.py",
    "grove/vram.py",
    "ui/app.jsx",
    "ui/art.py",
    "ui/build.mjs",
    "ui/cf-smoke.mjs",
    "ui/package-lock.json",
    "ui/package.json",
    "ui/smoke.mjs",
    "ui/theme.css",
    "vram/Bridge.java",
    "vram/FabricClient.java",
    "vram/NeoClient.java",
    "vram/Pool.java",
    "vram/build.py",
    "tests/__init__.py",
    "tests/bridge.py",
    "tests/cf_fixture.py",
    "tests/gpu_live.py",
    "tests/GpuProbe.java",
    "tests/live.py",
    "tests/neo.py",
    "tests/shader_live.py",
    "tests/start_game.py",
    "tests/test_curseforge.py",
    "tests/test_launcher.py",
    "tests/test_shader_memory.py",
    "tests/test_tuning.py",
    "tests/test_vram.py",
]


def archive(kind, root, prefix, files):
    output = BASE / f"Cottonap-{VERSION}-{kind}.zip"
    tmp = output.with_suffix(".zip.partial")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
        for name in sorted(files):
            path = root / name
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
                raise ValueError(name)
            z.write(path, prefix + "/" + name)
    with ZipFile(tmp) as z:
        if z.testzip() is not None:
            raise ValueError("Archive damaged")
    tmp.replace(output)
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    archive("source", BASE, "CottonapLauncher", MANIFEST)
    if args.source_only:
        return
    root = BASE / "dist/Cottonap"
    runtime = "_cottonap_" + VERSION.replace(".", "")
    if {p.name for p in root.iterdir()} != {"Cottonap.exe", "README.md", "ThirdPartyNotices.txt", runtime}:
        raise ValueError("Package only a fresh dist/Cottonap folder")
    paths = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    for name in paths:
        token = name.lower()
        if any(
            x in token
            for x in (
                "grovedata",
                "cottonapdata",
                "glassaildata",
                "/screenshots/",
                "settings.json",
                "curseforge.dpapi",
                ".minecraft",
                "/mods/",
                "/shaderpacks/",
                "/saves/",
                "/tests/",
            )
        ):
            raise ValueError("Unexpected local data in dist")
        if token.endswith(".jar") and not token.endswith(("/pywebview-android.jar", "/grovevram-1.0.0.jar")):
            raise ValueError("Unexpected Java library in dist")
    if sum(p.endswith("/grovevram-1.0.0.jar") for p in paths) != 2:
        raise ValueError("Missing graphics components")
    archive("win64", root, "Cottonap", paths)


if __name__ == "__main__":
    main()
