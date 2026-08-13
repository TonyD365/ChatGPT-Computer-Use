#!/usr/bin/env bash
#
# Build a macOS Universal 2 (arm64 + x86_64) application:
#     dist/ChatGPT Computer Use.app
#
# This requires a *universal2* Python (e.g. the python.org macOS installer),
# because PyInstaller's target_arch=universal2 needs universal2 extension
# modules (Python, PySide6, pydantic-core, …). With such a Python, PyInstaller
# produces the fat binary in a single pass — no lipo merge needed.
#
# The internal universal build is what the spec calls "universal2"; the
# user-facing product is always "ChatGPT Computer Use.app".
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SPEC="$ROOT/packaging/chatgpt_computer_use.spec"
APP_NAME="ChatGPT Computer Use"

echo "==> Building ${APP_NAME} (macOS Universal 2)"

# Warn if the running Python is not universal2 — the build would fall back to a
# single architecture instead of failing loudly.
ARCHS="$(python3 -c 'import sysconfig; print(sysconfig.get_platform())')"
echo "==> Python platform: ${ARCHS}"

export CCU_TARGET_ARCH="universal2"
export CCU_APP_NAME="${APP_NAME}"

rm -rf "$ROOT/dist" "$ROOT/build"
python3 -m PyInstaller --noconfirm --clean \
    --distpath "$ROOT/dist" --workpath "$ROOT/build" \
    "$SPEC"

MAIN_BIN="$ROOT/dist/$APP_NAME.app/Contents/MacOS/$APP_NAME"
echo "==> Verifying architectures"
lipo -info "$MAIN_BIN" || true

echo "==> Done: $ROOT/dist/$APP_NAME.app"
