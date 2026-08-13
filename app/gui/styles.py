"""Qt stylesheet themes (light / dark) — clean, developer-utility aesthetic."""
from __future__ import annotations

DARK = """
* { font-family: -apple-system, 'Segoe UI', 'Helvetica Neue', sans-serif; }
QMainWindow, QWidget { background: #1e1f22; color: #e6e6e6; }
QLabel { color: #e6e6e6; }
QLabel#H1 { font-size: 20px; font-weight: 600; }
QLabel#H2 { font-size: 15px; font-weight: 600; color: #cfcfcf; }
QLabel#Muted { color: #9aa0a6; }
QLabel#Value { font-size: 14px; font-weight: 500; }
QFrame#Card { background: #2a2c30; border: 1px solid #34363b; border-radius: 10px; }
QListWidget#Nav { background: #17181a; border: none; outline: none; padding: 8px; }
QListWidget#Nav::item { padding: 10px 14px; border-radius: 8px; color: #c0c4c8; }
QListWidget#Nav::item:selected { background: #2f6feb; color: white; }
QPushButton { background: #2f6feb; color: white; border: none; padding: 8px 14px;
              border-radius: 8px; font-weight: 500; }
QPushButton:hover { background: #3b7bf5; }
QPushButton:disabled { background: #3a3d42; color: #7a7d82; }
QPushButton#Ghost { background: transparent; border: 1px solid #4a4d52; color: #d6d6d6; }
QPushButton#Ghost:hover { background: #34363b; }
QPushButton#Danger { background: #d9534f; }
QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit {
    background: #17181a; border: 1px solid #3a3d42; border-radius: 6px;
    padding: 6px; color: #e6e6e6; }
QTableWidget { background: #17181a; gridline-color: #2c2e32; border: 1px solid #34363b;
               border-radius: 8px; }
QHeaderView::section { background: #2a2c30; color: #c0c4c8; border: none; padding: 6px; }
QCheckBox { color: #e6e6e6; }
"""

LIGHT = """
* { font-family: -apple-system, 'Segoe UI', 'Helvetica Neue', sans-serif; }
QMainWindow, QWidget { background: #f6f7f9; color: #1c1e21; }
QLabel { color: #1c1e21; }
QLabel#H1 { font-size: 20px; font-weight: 600; }
QLabel#H2 { font-size: 15px; font-weight: 600; color: #333; }
QLabel#Muted { color: #6b7075; }
QLabel#Value { font-size: 14px; font-weight: 500; }
QFrame#Card { background: white; border: 1px solid #e2e4e8; border-radius: 10px; }
QListWidget#Nav { background: #ececef; border: none; outline: none; padding: 8px; }
QListWidget#Nav::item { padding: 10px 14px; border-radius: 8px; color: #3a3d42; }
QListWidget#Nav::item:selected { background: #2f6feb; color: white; }
QPushButton { background: #2f6feb; color: white; border: none; padding: 8px 14px;
              border-radius: 8px; font-weight: 500; }
QPushButton:hover { background: #3b7bf5; }
QPushButton:disabled { background: #c8ccd2; color: #8a8d92; }
QPushButton#Ghost { background: transparent; border: 1px solid #c8ccd2; color: #33363b; }
QPushButton#Ghost:hover { background: #e8eaed; }
QPushButton#Danger { background: #d9534f; }
QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit {
    background: white; border: 1px solid #d0d3d8; border-radius: 6px;
    padding: 6px; color: #1c1e21; }
QTableWidget { background: white; gridline-color: #e8eaed; border: 1px solid #e2e4e8;
               border-radius: 8px; }
QHeaderView::section { background: #f0f1f4; color: #3a3d42; border: none; padding: 6px; }
QCheckBox { color: #1c1e21; }
"""


def stylesheet(theme: str) -> str:
    if theme == "light":
        return LIGHT
    if theme == "dark":
        return DARK
    # system: fall back to dark for the utility look; PySide picks up native
    # palette but our explicit sheet keeps it consistent.
    return DARK


def status_color(ok: bool) -> str:
    return "#3fb950" if ok else "#8a8d92"
