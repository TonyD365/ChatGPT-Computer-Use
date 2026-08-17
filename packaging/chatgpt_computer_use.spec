# -*- mode: python ; coding: utf-8 -*-
"""Shared PyInstaller spec for ChatGPT Computer Use.

Invoked by the platform build scripts. Produces a single windowed application
that bundles the Python runtime, PySide6 and FastAPI dependencies so end users
need not install Python. cloudflared is NOT bundled; it is detected at runtime
(or the user is prompted to install it).
"""
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent

# Read the app version without importing the package (which pulls heavy deps).
APP_VERSION = "1.0.0"
try:
    _vg = {}
    exec((ROOT / "app" / "version.py").read_text(), _vg)
    APP_VERSION = _vg.get("APP_VERSION", APP_VERSION)
except Exception:
    pass

# The spec is the single source of truth. Build scripts pass configuration via
# environment variables (they must NOT pass makespec CLI options like --name or
# --target-arch, which PyInstaller rejects when a .spec file is given).
APP_NAME = os.environ.get("CCU_APP_NAME", "ChatGPT Computer Use")
# On macOS set CCU_TARGET_ARCH=universal2 (requires a universal2 Python).
TARGET_ARCH = os.environ.get("CCU_TARGET_ARCH") or None

datas = [
    (str(ROOT / "config" / "default_config.json"), "config"),
]

hidden = []
hidden += collect_submodules("app")  # GUI pages are imported lazily inside funcs
hidden += collect_submodules("uvicorn")
hidden += collect_submodules("fastapi")
hidden += ["keyring.backends", "keyring.backends.macOS", "keyring.backends.Windows"]

icon = None
if sys.platform == "darwin" and (ROOT / "packaging" / "icon.icns").exists():
    icon = str(ROOT / "packaging" / "icon.icns")
elif sys.platform == "win32" and (ROOT / "packaging" / "icon.ico").exists():
    icon = str(ROOT / "packaging" / "icon.ico")

block_cipher = None

a = Analysis(
    # Use the absolute-import launcher: the frozen entry script runs as
    # __main__ with no parent package, so it must not use relative imports.
    [str(ROOT / "packaging" / "entrypoint.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=icon,
    target_arch=TARGET_ARCH,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name=APP_NAME,
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        icon=icon,
        bundle_identifier="com.chatgptcomputeruse.app",
        info_plist={
            "CFBundleName": APP_NAME,
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": APP_VERSION,
            "CFBundleVersion": APP_VERSION,
            "LSUIElement": False,
            "NSHighResolutionCapable": True,
        },
    )
