"""Opt-in OpenGL smoke test. Supply a compatible Sodium jar and an existing Minecraft libraries folder."""

import argparse
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from cottonap.gpu import Monitor


def run(libs, sodium, java):
    base = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with ZipFile(sodium) as z:
            nested = next((s for s in z.namelist() if "sodium" in s and s.endswith("-mod.jar")), None)
            if nested:
                sodium = root / "sodium.jar"
                sodium.write_bytes(z.read(nested))
        dep = next((base / "build/cottonap-gpu/neoforge").rglob("*.jar"))
        libraries = [root, dep, sodium, *libs.glob("net/minecraft/client/*/*-srg.jar")]
        for group in (
            "org/lwjgl/lwjgl",
            "org/lwjgl/lwjgl-opengl",
            "org/lwjgl/lwjgl-glfw",
            "it/unimi/dsi/fastutil",
            "org/slf4j/slf4j-api",
        ):
            libraries.extend(
                p
                for p in sorted((libs / group).glob("*/*.jar"), reverse=True)
                if "natives" not in p.name or "natives-windows.jar" in p.name
            )
        cp = os.pathsep.join(str(p.resolve()) for p in libraries)
        subprocess.run(
            [
                "javac",
                "-proc:none",
                "--release",
                "21",
                "-cp",
                cp,
                "-d",
                tmp,
                str(base / "tests/GpuProbe.java"),
            ],
            cwd=tmp,
            check=True,
        )
        marker = root / "probe"
        with subprocess.Popen(
            [java, f"-Dcottonap.vram={marker}", "-cp", cp, "org.cottonap.vram.GpuProbe"],
            cwd=tmp,
            stdout=subprocess.PIPE,
            text=True,
        ) as proc:
            monitor = Monitor(proc.pid)
            try:
                first = proc.stdout.readline()
                print(first.strip(), flush=True)
                if first.strip() == "ready ready":
                    monitor.read()
                    time.sleep(1.5)
                    print("GPU before", monitor.read(), flush=True)
                    (root / "probe.request").write_text("1")
                last = proc.stdout.readline()
                print(last.strip(), "GPU after", monitor.read(), flush=True)
                assert proc.wait(timeout=25) == 0 and last.strip() == "verified 1 3 50331648"
            finally:
                monitor.close()
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=8)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--libraries", required=True, type=Path)
    parser.add_argument("--sodium", required=True, type=Path)
    parser.add_argument("--java", default="java")
    args = parser.parse_args()
    run(args.libraries, args.sodium, args.java)
