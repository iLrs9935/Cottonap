"""JVM heap estimates in MiB. Re-evaluate after preparation, just before launching."""

import psutil

from .library import read


def physical():
    vm = psutil.virtual_memory()
    return vm.total // 1048576, vm.available // 1048576


def estimate(java, loader, enabled, total, available, pack=0, manual=None):
    base = 3072 if java >= 17 else 2048
    base += {"forge": 1024, "neoforge": 1024, "fabric": 512, "quilt": 512}.get(loader, 0)
    # Estimate for enabled jars only. Large packs have many small library mods.
    extra = min(enabled, 100) * 20 + max(0, enabled - 100) * 16
    target = min(16384, ((max(pack, base + extra) + 511) // 512) * 512)
    # Leave room for the OS and for Java native memory, rendering and other programs.
    reserve = max(1024, min(3072, total // 8))
    budget = min(total * 3 // 4, available - reserve, available * 4 // 5)
    recommended = min(target, max(1024, (budget // 256) * 256))
    maximum = recommended if manual is None else manual
    initial = max(512, min(2048, (maximum // 4 // 256) * 256, (available // 4 // 256) * 256))
    return {
        "target": target,
        "recommended": recommended,
        "initial": initial,
        "maximum": maximum,
        "available": available,
        "pack": pack,
        "limited": budget < target,
        "warning": maximum > budget,
    }


def profile(inst, config, enabled=None, memory=None):
    if enabled is None:
        enabled = sum(f.suffix.lower() == ".jar" for f in inst.files())
    # Keep optional hints outside instance.json for backwards compatibility.
    hint = 0 if inst.local else read(inst.game.parent / "recommended-memory.json", 0)
    if type(hint) is not int or not 1024 <= hint <= 32768:
        hint = 0
    return estimate(
        inst.java,
        inst.loader,
        enabled,
        *(memory or physical()),
        pack=hint,
        manual=None if config.get("ramAuto", True) else config["ram"],
    )
