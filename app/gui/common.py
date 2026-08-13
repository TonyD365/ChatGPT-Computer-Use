"""Shared GUI widget helpers."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


def card(title: str = "") -> QFrame:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    if title:
        label = QLabel(title)
        label.setObjectName("H2")
        layout.addWidget(label)
    return frame


def h1(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("H1")
    return label


def muted(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Muted")
    return label


def status_row(label_text: str, dot: QLabel, value: QLabel) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    name = QLabel(label_text)
    name.setObjectName("Muted")
    name.setFixedWidth(140)
    layout.addWidget(name)
    layout.addWidget(dot)
    layout.addWidget(value)
    layout.addStretch()
    return row


def dot(color: str = "#8a8d92") -> QLabel:
    d = QLabel("●")
    d.setStyleSheet(f"color: {color}; font-size: 14px;")
    return d


def human_bytes(n: int) -> str:
    value = float(n)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} TB"
