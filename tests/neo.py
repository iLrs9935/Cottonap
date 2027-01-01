import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from cottonap import runtime
from cottonap.library import Library
from tests.live import Job

base = Path(__file__).resolve().parents[1]
lib = Library(base / ".test-local", base.parent / ".minecraft")
inst = next((i for i in lib.instances.values() if i.name == "NeoTest" and not i.local), None)
if not inst:
    with TemporaryDirectory(dir=lib.data) as tmp:
        stage = Path(tmp) / "stage"
        (stage / "game").mkdir(parents=True)
        key = lib.publish(stage, "NeoTest", "1.21.1", "neoforge", "21.1.269")
        inst = lib.instances[key]
runtime.prepare(lib, inst, Job())
cmd = runtime.command(lib, inst, runtime.find_java(lib, inst))
res = subprocess.run([cmd[0], "--dry-run"] + cmd[1:], cwd=inst.game, check=False, capture_output=True)
print(inst.info(), res.returncode, res.stderr[-500:])
assert res.returncode == 0
