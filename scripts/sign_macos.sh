#!/usr/bin/env bash
#
# Optionally code-sign and notarize the macOS .app.
#
# This script is a no-op (exits 0) when the signing secrets are not provided, so
# the build still produces an unsigned/ad-hoc app. When the secrets ARE present
# it imports the Developer ID certificate into a temporary keychain, signs the
# bundle with the hardened runtime, and — if notarization credentials are also
# present — submits it to Apple's notary service and staples the ticket.
#
# Expected environment (all optional; missing -> skip):
#   MACOS_CERTIFICATE        base64-encoded Developer ID Application .p12
#   MACOS_CERTIFICATE_PWD    password for that .p12
#   MACOS_SIGN_IDENTITY      e.g. "Developer ID Application: Your Name (TEAMID)"
#   MACOS_KEYCHAIN_PWD       any temporary keychain password (optional)
# Notarization (optional; all three required to notarize):
#   MACOS_NOTARY_APPLE_ID    Apple ID email
#   MACOS_NOTARY_PASSWORD    app-specific password
#   MACOS_NOTARY_TEAM_ID     10-char team id
#
# Usage: sign_macos.sh <path-to.app>
#
set -euo pipefail

APP="$1"

if [[ -z "${MACOS_CERTIFICATE:-}" || -z "${MACOS_SIGN_IDENTITY:-}" ]]; then
    # No Developer certificate provided. Apply an AD-HOC signature (identity "-").
    # This needs no certificate at all, and is REQUIRED for the app to launch on
    # Apple Silicon: lipo-merging invalidates the per-binary signatures, and
    # unsigned arm64 binaries are killed by the OS. Ad-hoc signing is not trusted
    # by Gatekeeper (users still right-click → Open the first time), but the app
    # actually opens instead of crashing.
    echo "==> No Developer cert — applying an ad-hoc signature so the app can launch."
    codesign --force --deep --sign - "$APP"
    codesign --verify --deep --strict --verbose=2 "$APP" || true
    echo "==> Ad-hoc signed."
    exit 0
fi

echo "==> Code-signing $APP"
KEYCHAIN="$RUNNER_TEMP/ccu-signing.keychain-db"
KEYCHAIN_PWD="${MACOS_KEYCHAIN_PWD:-ccu-temp-$RANDOM}"
CERT_P12="$RUNNER_TEMP/ccu-cert.p12"

echo "$MACOS_CERTIFICATE" | base64 --decode > "$CERT_P12"

security create-keychain -p "$KEYCHAIN_PWD" "$KEYCHAIN"
security set-keychain-settings -lut 21600 "$KEYCHAIN"
security unlock-keychain -p "$KEYCHAIN_PWD" "$KEYCHAIN"
security import "$CERT_P12" -k "$KEYCHAIN" -P "${MACOS_CERTIFICATE_PWD:-}" \
    -T /usr/bin/codesign
security set-key-partition-list -S apple-tool:,apple:,codesign: \
    -s -k "$KEYCHAIN_PWD" "$KEYCHAIN" >/dev/null
# Make the temp keychain searchable alongside the defaults.
security list-keychains -d user -s "$KEYCHAIN" $(security list-keychains -d user | tr -d '"')

codesign --force --deep --options runtime --timestamp \
    --sign "$MACOS_SIGN_IDENTITY" "$APP"
codesign --verify --deep --strict --verbose=2 "$APP"
echo "==> Signed successfully."

# Clean up the cert material early.
rm -f "$CERT_P12"

if [[ -n "${MACOS_NOTARY_APPLE_ID:-}" && -n "${MACOS_NOTARY_PASSWORD:-}" \
      && -n "${MACOS_NOTARY_TEAM_ID:-}" ]]; then
    echo "==> Notarizing (this can take a few minutes)"
    NOTARY_ZIP="$RUNNER_TEMP/ccu-notarize.zip"
    ditto -c -k --keepParent "$APP" "$NOTARY_ZIP"
    xcrun notarytool submit "$NOTARY_ZIP" \
        --apple-id "$MACOS_NOTARY_APPLE_ID" \
        --password "$MACOS_NOTARY_PASSWORD" \
        --team-id "$MACOS_NOTARY_TEAM_ID" \
        --wait
    echo "==> Stapling ticket"
    xcrun stapler staple "$APP"
    xcrun stapler validate "$APP"
    rm -f "$NOTARY_ZIP"
    echo "==> Notarized and stapled."
else
    echo "==> Notarization credentials not set — signed but NOT notarized."
    echo "    (Gatekeeper may still warn; provide notary secrets to fully clear it.)"
fi
