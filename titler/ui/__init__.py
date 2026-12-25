# SPDX-License-Identifier: GPL-3.0-or-later
"""Qt 6 user interface. Importing this package does not import PySide6."""

from __future__ import annotations


def run_gui(argv: list[str] | None = None, initial_media: str | None = None) -> int:
    from .app import run_gui as _run_gui

    return _run_gui(argv, initial_media)


__all__ = ["run_gui"]
