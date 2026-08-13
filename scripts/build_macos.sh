#!/usr/bin/env bash
#
# Build a macOS Universal 2 (arm64 + x86_64) application:
#     dist/ChatGPT Computer Use.app
#
# Strategy: PyInstaller cannot cross-compile a fat binary in one pass. We build
# each architecture in its own arch-specific Python environment, then merge the
# two .app bundles into a Universal 2 bundle. The intermediate universal build
# directory may be named "Universe" internally; the user-facing product is
# always "ChatGPT Computer Use.app".
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SPEC="$ROOT/packaging/chatgpt_computer_use.spec"
APP_NAME="ChatGPT Computer Use"
BUILD_UNIVERSE="$ROOT/build/universe"   # internal universal-merge scratch dir

echo "==> Building ${APP_NAME} (macOS Universal 2)"

build_arch() {
    local arch="$1"           # arm64 | x86_64
    local out="$BUILD_UNIVERSE/$arch"
    echo "==> Building slice: $arch"
    rm -rf "$out"
    mkdir -p "$out"
    # Run under the requested architecture. Requires a universal python3.
    arch -"$arch" python3 -m pip install --quiet pyinstaller -r "$ROOT/requirements.txt"
    arch -"$arch" python3 -m PyInstaller --noconfirm \
        --distpath "$out/dist" --workpath "$out/work" \
        --target-arch "$arch" "$SPEC"
}

build_arch arm64
build_arch x86_64

ARM_APP="$BUILD_UNIVERSE/arm64/dist/$APP_NAME.app"
X64_APP="$BUILD_UNIVERSE/x86_64/dist/$APP_NAME.app"
FINAL="$ROOT/dist/$APP_NAME.app"

echo "==> Merging slices into Universal 2"
rm -rf "$ROOT/dist"
mkdir -p "$ROOT/dist"
# Start from the arm64 bundle, then lipo every Mach-O binary with its x86_64 twin.
cp -R "$ARM_APP" "$FINAL"

merge_binaries() {
    local rel
    while IFS= read -r -d '' arm_bin; do
        rel="${arm_bin#$ARM_APP/}"
        local x64_bin="$X64_APP/$rel"
        local final_bin="$FINAL/$rel"
        if [[ -f "$x64_bin" ]] && file "$arm_bin" | grep -q "Mach-O"; then
            lipo -create "$arm_bin" "$x64_bin" -output "$final_bin" 2>/dev/null || true
        fi
    done < <(find "$ARM_APP" -type f -print0)
}
merge_binaries

echo "==> Verifying architectures"
MAIN_BIN="$FINAL/Contents/MacOS/$APP_NAME"
lipo -info "$MAIN_BIN" || true

echo "==> Done: $FINAL"
