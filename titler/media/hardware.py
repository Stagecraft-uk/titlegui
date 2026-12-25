# SPDX-License-Identifier: GPL-3.0-or-later
"""Hardware acceleration discovery for media processing and playback."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from ..platform.capabilities import HardwareBackend, discover_capabilities


@dataclass(frozen=True)
class AccelerationSelection:
    mode: str
    backend: HardwareBackend
    candidates: tuple[str, ...]


def select_hardware_backend(
    mode: str = "auto",
    *,
    backends: Iterable[HardwareBackend] | None = None,
) -> AccelerationSelection:
    """Select a decoder backend at runtime without assuming a GPU vendor."""
    normalized = (mode or "auto").strip().lower()
    if backends is None:
        backends = discover_capabilities().backends
    items = tuple(backends)
    by_name = {item.name: item for item in items}
    software = by_name.get("software") or HardwareBackend(
        "software", True, detail="Software decoding (mandatory baseline)"
    )
    if normalized in {"software", "off", "none"}:
        return AccelerationSelection("software", software, ("software",))
    available = tuple(
        item.name for item in items if item.available and item.default_enabled and item.name != "software"
    )
    if normalized == "hardware":
        if not available:
            return AccelerationSelection("hardware", software, ("software",))
        return AccelerationSelection(
            "hardware", by_name[available[0]], available + ("software",)
        )
    if normalized not in {"auto", ""}:
        if normalized in by_name and by_name[normalized].available:
            return AccelerationSelection(
                normalized, by_name[normalized], (normalized, "software")
            )
        return AccelerationSelection("auto", software, ("software",))
    if available:
        return AccelerationSelection("auto", by_name[available[0]], available + ("software",))
    return AccelerationSelection("auto", software, ("software",))
