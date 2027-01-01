"""Find portable profiles without accepting arbitrary third-party data directories."""

from hashlib import sha256
from pathlib import Path

# SHA-256 of the two private build prefixes, newest first. Compare local
# names to an allowlist; never adopt a directory just because it ends in Data.
_PREVIEWS = (
    "91cfdd7d547a4f8d22b86486719038e67fcd133809f0b81595dadc47037aab77",
    "8a0e7f923a4d3e55bf8e1db51a54602fb8a3e4f458b7c19f34c360b4525def1f",
)


def preview_index(name):
    if not name.isascii() or not name.isalpha():
        return None
    digest = sha256(name.lower().encode("ascii")).hexdigest()
    return _PREVIEWS.index(digest) if digest in _PREVIEWS else None


def _folders(base, suffix):
    matches = {}
    try:
        for path in base.iterdir():
            if not path.name.lower().endswith(suffix.lower()):
                continue
            idx = preview_index(path.name[:len(path.name) - len(suffix)])
            if idx is not None and path.is_dir():
                matches[idx] = path
    except OSError:
        pass
    return matches


def portable_profile(base: Path):
    """Return the data path and any additional mutex shared with preview builds."""
    current = base / "CottonapData"
    local = _folders(base, "Data")
    siblings = _folders(base.parent, "")
    candidates = [local]
    for index in sorted(siblings):
        nested = _folders(siblings[index], "Data")
        candidates.append({k: path for k, path in nested.items() if k >= index})

    # Old portable builds used the first preview's prefix for their shared lock.
    prefix = siblings[1].name if 1 in siblings else ""
    for paths in candidates:
        if 1 in paths:
            prefix = paths[1].name[:-4]
            break
    mutex = "Local\\" + prefix.capitalize() + "LauncherDesktop" if prefix else None
    if not current.is_dir():
        for paths in candidates:
            for index in sorted(paths):
                path = paths[index]
                if ((path / "settings.json").is_file() or (path / "instances").is_dir()
                        or (path / "presets").is_dir()):
                    return path, mutex
    return current, mutex


def data_root(base: Path):
    return portable_profile(base)[0]
