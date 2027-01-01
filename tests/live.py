"""Opt-in network and JVM smoke test. Uses separate Cottonap data, never the user's gameDir."""

import subprocess
import tempfile
from pathlib import Path

from cottonap import market, runtime
from cottonap.library import Library


class Job:
    def progress(self, message, n=0, total=0):
        if n % 500 == 0 or total < 40:
            print(message, n, total, flush=True)

    def check(self):
        pass


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    data = base / ".test-local"
    lib = Library(data, base.parent / ".minecraft")
    job = Job()
    print(runtime.java_paths(data))
    for i in lib.instances.values():
        if not i.local:
            continue
        with tempfile.TemporaryDirectory(dir=data) as game:
            cmd = runtime.command(lib, i, runtime.find_java(lib, i), game=Path(game))
            run = subprocess.run(
                [cmd[0], "--dry-run"] + cmd[1:], cwd=game, check=False, capture_output=True, timeout=30
            )
            print(i.name, run.returncode, run.stderr[-400:])
            assert run.returncode == 0
    if not any(not x.local and x.loader == "fabric" for x in lib.instances.values()):
        market.install_pack(lib, "91uNAmXo", job)
    inst = next(x for x in lib.instances.values() if not x.local and x.loader == "fabric")
    print(inst.info(), flush=True)
    if not inst.version:
        runtime.prepare(lib, inst, job)
    cmd = runtime.command(lib, inst, runtime.find_java(lib, inst))
    run = subprocess.run(
        [cmd[0], "--dry-run"] + cmd[1:], cwd=inst.game, check=False, capture_output=True, timeout=30
    )
    print(inst.name, run.returncode, run.stderr[-500:])
    assert not run.returncode
