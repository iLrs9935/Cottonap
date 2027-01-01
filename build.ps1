param([switch]$Setup)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if ($Setup) {
    if (-not (Test-Path $py)) {
        if (Get-Command python -ErrorAction SilentlyContinue) {
            python -c "import sys; raise SystemExit(sys.version_info[:2] != (3,12))"
            if ($LASTEXITCODE -eq 0) { python -m venv .venv } else { py -3.12 -m venv .venv }
        } else { py -3.12 -m venv .venv }
        if ($LASTEXITCODE) { throw "Python 3.12 required" }
    }
    & $py -m pip install -r requirements.txt
    if ($LASTEXITCODE) { throw "Python dependency installation failed" }
    npm ci --prefix ui
    if ($LASTEXITCODE) { throw "npm ci failed" }
}
& $py vram\build.py
if ($LASTEXITCODE) { throw "GPU client build failed" }
& $py ui\art.py
if ($LASTEXITCODE) { throw "Asset generation failed" }
Push-Location ui
try {
    node build.mjs
    if ($LASTEXITCODE) { throw "UI build failed" }
} finally {
    Pop-Location
}
if ((Test-Path -LiteralPath 'dist\Cottonap\CottonapData') -or (Test-Path -LiteralPath 'dist\Cottonap\GlassailData') -or (Test-Path -LiteralPath 'dist\Cottonap\GroveData')) { throw "Move your playable copy with CottonapData outside dist before rebuilding." }
& $py -m PyInstaller --noconfirm --clean --windowed --onedir --name Cottonap --contents-directory _cottonap_080 --icon ui\cottonap.ico --add-data "build/gpu;gpu" --add-data "ui/index.html;ui" --add-data "ui/mianmian.png;ui" --add-data "ui/cottonap.ico;ui" --copy-metadata minecraft-launcher-lib --collect-submodules minecraft_launcher_lib --exclude-module tkinter --exclude-module pytest --exclude-module IPython main.py
if ($LASTEXITCODE) { throw "PyInstaller failed" }
& $py notices.py
if ($LASTEXITCODE) { throw "Notices missing" }
if (Test-Path README.md) {
    $guide = (Get-Content -LiteralPath 'README.md' -Raw -Encoding utf8).Replace('](docs/', '](https://raw.githubusercontent.com/iLrs9935/Cottonap/main/docs/')
    Set-Content -LiteralPath 'dist\Cottonap\README.md' -Value $guide -Encoding utf8 -NoNewline
}
