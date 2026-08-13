# Build the 32-bit Windows application (one-folder):
#     dist\x86\ChatGPT Computer Use x86\
#
# WARNING: PySide6 does NOT publish 32-bit (win32) wheels, so `pip install
# PySide6` fails under 32-bit Python and this build cannot succeed with the
# stock dependencies. A 32-bit build would require building PySide6/Qt from
# source for win32, which is impractical. This script is kept for completeness;
# the shipped CI only builds the 64-bit Windows app.
#
# Run this from a 32-bit Python 3.11+ installation. The app name is passed to
# the spec via CCU_APP_NAME; do not pass makespec CLI options with a .spec file.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Spec = Join-Path $Root "packaging\chatgpt_computer_use.spec"
$AppName = "ChatGPT Computer Use x86"

Write-Host "==> Building $AppName (Windows x86 / 32-bit)"

python -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8==32 else 1)"
if ($LASTEXITCODE -ne 0) { throw "This script must run under 32-bit Python." }

python -m pip install --quiet pyinstaller -r (Join-Path $Root "requirements.txt")

$env:CCU_APP_NAME = $AppName
python -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $Root "dist\x86") `
    --workpath (Join-Path $Root "build\x86") `
    $Spec

Write-Host "==> Done: dist\x86\$AppName"
