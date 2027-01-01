# Building Cottonap on Windows

[中文首页](../README.md) · [English home](../README.en.md) · [Credits](credits.md)

## Requirements

Use Windows x64, PowerShell 7, Python 3.12, Node.js 22, and JDK 21 or newer. Put `javac` on the path. The desktop UI uses Microsoft Edge WebView2. The UI tests use Microsoft Edge.

## 本地构建

在仓库根目录运行。首次构建会安装 Python 和前端依赖，并下载、校验编译显存组件所需的 Java 依赖。构建本身无需本地游戏文件。

```powershell
.\build.ps1 -Setup
```

The build writes a portable folder to `dist/Cottonap`. Copy the whole folder outside `dist` before using it for regular play. Rebuilding replaces the output. Use `.\build.ps1` for subsequent builds. Run the source version after the first build with the following command.

```powershell
.\.venv\Scripts\python.exe main.py
```

## 测试与打包

Run the unit tests and the same UI checks as the [Windows workflow](../.github/workflows/windows.yml). UI checks use temporary test instances. Keep personal data out of the build tree.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm test --prefix ui -- --memory
Push-Location ui
try {
    node feature-smoke.mjs
    node optimize-smoke.mjs
    node cf-smoke.mjs --fixtures
} finally {
    Pop-Location
}
.\.venv\Scripts\python.exe release.py
```

`release.py --source-only` 只打包源码清单中的文件。完整打包还需要干净的 Windows 构建输出。稳定版标签格式为 `vX.Y.Z`，更新检查按 `Cottonap-X.Y.Z-win64.zip` 识别便携包。

## Optional integration checks

联网检查会访问第三方资源平台。实际游戏测试还需要相应的本地游戏依赖和 Java 环境。请在独立测试目录中运行。显存组件检查需要兼容的 Sodium 和 OpenGL 环境，参数见下方帮助。

```powershell
npm test --prefix ui -- --dictionary
.\.venv\Scripts\python.exe -m tests.gpu_live --help
```

When reporting results, distinguish fixture tests from live game sessions. Remove personal paths, account details and credentials from any shared logs.
