# Build the 64-bit Windows application (one-folder):
#     dist\x64\ChatGPT Computer Use x64\
#
# Run this from a 64-bit Python 3.11+ installation. PyInstaller builds for the
# architecture of the Python interpreter running it, so use a 64-bit Python here.
# The app name is passed to the spec via the CCU_APP_NAME environment variable;
# makespec CLI options (like --name) must NOT be passed when using a .spec file.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Spec = Join-Path $Root "packaging\chatgpt_computer_use.spec"
$AppName = "ChatGPT Computer Use x64"

Write-Host "==> Building $AppName (Windows x64)"

python -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8==64 else 1)"
if ($LASTEXITCODE -ne 0) { throw "This script must run under 64-bit Python." }

python -m pip install --quiet pyinstaller -r (Join-Path $Root "requirements.txt")

$env:CCU_APP_NAME = $AppName
python -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $Root "dist\x64") `
    --workpath (Join-Path $Root "build\x64") `
    $Spec

Write-Host "==> Done: dist\x64\$AppName"
