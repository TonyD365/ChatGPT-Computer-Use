"""Frozen-app entry point.

PyInstaller runs the entry script as ``__main__`` with no parent package, so the
script itself must not use relative imports. This launcher imports the real
``app`` package absolutely and calls its ``main()``.
"""
import sys

from app.main import main

if __name__ == "__main__":
    sys.exit(main())
