# Build the 32-bit Windows executable:
#     dist\ChatGPT Computer Use x86.exe (as a one-folder app)
#
# Run this from a 32-bit Python 3.11+ installation. PyInstaller builds for the
# architecture of the Python interpreter running it, so use a 32-bit Python here.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Spec = Join-Path $Root "packaging\chatgpt_computer_use.spec"
$AppName = "ChatGPT Computer Use x86"

Write-Host "==> Building $AppName (Windows x86 / 32-bit)"

python -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8==32 else 1)"
if ($LASTEXITCODE -ne 0) { throw "This script must run under 32-bit Python." }

python -m pip install --quiet pyinstaller -r (Join-Path $Root "requirements.txt")

python -m PyInstaller --noconfirm `
    --distpath (Join-Path $Root "dist\x86") `
    --workpath (Join-Path $Root "build\x86") `
    --name "$AppName" `
    $Spec

Write-Host "==> Done: dist\x86\$AppName"
