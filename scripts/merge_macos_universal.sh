#!/usr/bin/env bash
#
# Merge two single-architecture macOS .app bundles (arm64 + x86_64) into one
# Universal 2 bundle by lipo-combining every matching Mach-O binary.
#
# Usage: merge_macos_universal.sh <arm64.app> <x86_64.app> <output.app>
#
# This is the robust way to produce Universal 2 with PySide6 and other packages
# whose wheels are single-architecture: build each slice natively (native wheels
# are guaranteed to exist), then merge. No universal2 Python required.
#
set -euo pipefail

ARM_APP="$1"
X64_APP="$2"
OUT_APP="$3"

if [[ ! -d "$ARM_APP" || ! -d "$X64_APP" ]]; then
    echo "error: both input .app bundles must exist" >&2
    exit 1
fi

echo "==> Merging into Universal 2: $OUT_APP"
rm -rf "$OUT_APP"
cp -R "$ARM_APP" "$OUT_APP"

merged=0
copied=0
while IFS= read -r -d '' arm_bin; do
    rel="${arm_bin#"$ARM_APP"/}"
    x64_bin="$X64_APP/$rel"
    out_bin="$OUT_APP/$rel"
    # Only Mach-O files need merging.
    if ! file -b "$arm_bin" | grep -q "Mach-O"; then
        continue
    fi
    if [[ -f "$x64_bin" ]] && file -b "$x64_bin" | grep -q "Mach-O"; then
        if lipo -create "$arm_bin" "$x64_bin" -output "$out_bin" 2>/dev/null; then
            merged=$((merged + 1))
        else
            # Same slice on both sides (already fat, or identical) — keep arm copy.
            copied=$((copied + 1))
        fi
    fi
done < <(find "$ARM_APP" -type f -print0)

echo "==> lipo-merged $merged binaries ($copied left as-is)"

# Verify the main executable is now a fat binary.
APP_NAME="$(basename "$OUT_APP" .app)"
MAIN_BIN="$OUT_APP/Contents/MacOS/$APP_NAME"
if [[ -f "$MAIN_BIN" ]]; then
    echo "==> Main binary architectures:"
    lipo -info "$MAIN_BIN" || true
fi
echo "==> Done: $OUT_APP"
