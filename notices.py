"""Collect redistributable dependencies' notices for the portable folder."""

import importlib.metadata
from pathlib import Path

chunks = ["""Cottonap · Third-party notices

中文词库和项目映射（运行时获取，不随本包分发）
MC 百科 · mcmod.cn · https://www.mcmod.cn/
龙腾猫跃及 PCL 贡献者 · https://github.com/Meloong-Git/PCL/blob/main/PCLCS/Resource/WikiEntries.txt
PCL 存储库使用指南 · https://github.com/Meloong-Git/PCL/blob/main/LICENCE
HMCL Authors · https://github.com/HMCL-dev/HMCL/tree/main/HMCL/src/main/resources/assets/addon
mcmod.cn and The HMCL Authors retain their rights in the published data.
Cottonap is an independent third-party launcher.
"""]
for name in [
    "minecraft-launcher-lib",
    "murmurhash2",
    "pywebview",
    "psutil",
    "pillow",
    "requests",
    "certifi",
    "idna",
    "charset-normalizer",
    "urllib3",
    "pythonnet",
    "clr_loader",
    "cffi",
    "pycparser",
    "proxy_tools",
    "bottle",
    "typing_extensions",
]:
    dist = importlib.metadata.distribution(name)
    chunks.append(f"\n{name} {dist.version}\n")
    for f in dist.files or []:
        if f.name.lower().startswith(("license", "copying", "notice")) and f.suffix not in (".py", ".pyc"):
            chunks.append(dist.locate_file(f).read_text("utf-8", errors="replace"))
chunks.append(Path("murmurhash2-LICENSE.txt").read_text("utf-8"))
for name in ["react", "react-dom", "scheduler", "lucide-react"]:
    chunks.append("\n" + name + "\n")
    chunks.append((Path("ui/node_modules") / name / "LICENSE").read_text("utf-8"))
Path("dist/Cottonap/ThirdPartyNotices.txt").write_text("\n".join(chunks), encoding="utf-8")
