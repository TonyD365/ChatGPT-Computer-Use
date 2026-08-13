#!/usr/bin/env bash
#
# Build a macOS Universal 2 (arm64 + x86_64) application locally:
#     dist/ChatGPT Computer Use.app
#
# Approach: build each architecture slice natively in its own virtualenv (so pip
# installs that arch's native wheels — this avoids the "not a fat binary" error
# you get when forcing target_arch=universal2 against single-arch wheels like
# pydantic_core), then lipo-merge the two .app bundles.
#
# Requires a universal2 Python (e.g. the python.org installer) so that
# `arch -x86_64 python3` and `arch -arm64 python3` both work on Apple Silicon.
# In CI we instead build each slice on a native runner and merge — see
# .github/workflows/release.yml. The internal universal concept is "universal2";
# the user-facing product is always "ChatGPT Computer Use.app".
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SPEC="$ROOT/packaging/chatgpt_computer_use.spec"
APP_NAME="ChatGPT Computer Use"

build_slice() {
    local arch="$1"        # arm64 | x86_64
    local slice="$ROOT/build/slice-$arch"
    echo "==> Building slice: $arch"
    rm -rf "$slice"
    mkdir -p "$slice"
    arch -"$arch" python3 -m venv "$slice/venv"
    # shellcheck disable=SC1091
    arch -"$arch" "$slice/venv/bin/python" -m pip install --quiet --upgrade pip
    arch -"$arch" "$slice/venv/bin/python" -m pip install --quiet \
        pyinstaller -r "$ROOT/requirements.txt"
    CCU_APP_NAME="$APP_NAME" arch -"$arch" "$slice/venv/bin/python" -m PyInstaller \
        --noconfirm --clean \
        --distpath "$slice/dist" --workpath "$slice/work" "$SPEC"
}

build_slice arm64
build_slice x86_64

rm -rf "$ROOT/dist"
mkdir -p "$ROOT/dist"
bash "$ROOT/scripts/merge_macos_universal.sh" \
    "$ROOT/build/slice-arm64/dist/$APP_NAME.app" \
    "$ROOT/build/slice-x86_64/dist/$APP_NAME.app" \
    "$ROOT/dist/$APP_NAME.app"

# Re-sign after merging — lipo invalidates the per-binary signatures, and an
# unsigned arm64 app will not launch. sign_macos.sh ad-hoc signs by default, or
# does a full Developer sign + notarize when the signing env vars are set.
bash "$ROOT/scripts/sign_macos.sh" "$ROOT/dist/$APP_NAME.app"

echo "==> Done: $ROOT/dist/$APP_NAME.app"
