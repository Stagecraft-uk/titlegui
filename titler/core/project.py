# SPDX-License-Identifier: GPL-3.0-or-later
"""Versioned Titler project format and explicit legacy project migration.

New projects use the ``titler-project`` JSON format. Legacy ``.titlegui``
templates are converted only when the user explicitly invokes migration;
legacy data is never read implicitly by the new application.
"""

from __future__ import annotations

import copy
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .. import PROJECT_FORMAT, PROJECT_VERSION

WORKSPACES = ("title_card", "video_overlay")


class ProjectFormatError(ValueError):
    """Raised when a file is not a valid Titler project."""


class LegacyProjectError(ProjectFormatError):
    """Raised when a legacy project cannot be migrated explicitly."""


def _clamp_int(value: Any, low: int, high: int, default: int) -> int:
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


@dataclass
class Canvas:
    width: int = 1920
    height: int = 1080
    format_code: str = "landscape"

    def to_dict(self) -> dict[str, Any]:
        return {"width": self.width, "height": self.height, "format": self.format_code}

    @classmethod
    def from_dict(cls, payload: dict[str, Any] | None) -> "Canvas":
        payload = payload or {}
        width = _clamp_int(payload.get("width"), 16, 32768, 1920)
        height = _clamp_int(payload.get("height"), 16, 32768, 1080)
        return cls(width=width, height=height, format_code=str(payload.get("format", "landscape")))


@dataclass
class WorkspaceProject:
    workspace: str
    canvas: Canvas = field(default_factory=Canvas)
    state: dict[str, Any] = field(default_factory=dict)
    text_layers: list[dict[str, Any]] = field(default_factory=list)
    image_layers: list[dict[str, Any]] = field(default_factory=list)
    subtitle_cues: list[dict[str, Any]] = field(default_factory=list)
    subtitle_style: dict[str, Any] = field(default_factory=dict)
    layer_order: list[str] = field(default_factory=list)
    media_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspace": self.workspace,
            "canvas": self.canvas.to_dict(),
            "media_path": self.media_path,
            "state": copy.deepcopy(self.state),
            "text_layers": copy.deepcopy(self.text_layers),
            "image_layers": copy.deepcopy(self.image_layers),
            "subtitle_cues": copy.deepcopy(self.subtitle_cues),
            "subtitle_style": copy.deepcopy(self.subtitle_style),
            "layer_order": list(self.layer_order),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "WorkspaceProject":
        if not isinstance(payload, dict):
            raise ProjectFormatError("Workspace must be an object")
        workspace = str(payload.get("workspace", "video_overlay"))
        if workspace not in WORKSPACES:
            raise ProjectFormatError(f"Unknown workspace: {workspace}")
        return cls(
            workspace=workspace,
            canvas=Canvas.from_dict(payload.get("canvas")),
            state=copy.deepcopy(payload.get("state") or {}),
            text_layers=copy.deepcopy(payload.get("text_layers") or []),
            image_layers=copy.deepcopy(payload.get("image_layers") or []),
            subtitle_cues=copy.deepcopy(payload.get("subtitle_cues") or []),
            subtitle_style=copy.deepcopy(payload.get("subtitle_style") or {}),
            layer_order=[str(item) for item in (payload.get("layer_order") or [])],
            media_path=str(payload.get("media_path", "") or ""),
        )


@dataclass
class Project:
    name: str = "Untitled"
    project_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    active_workspace: str = "video_overlay"
    workspaces: dict[str, WorkspaceProject] = field(default_factory=dict)
    migration: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.active_workspace not in WORKSPACES:
            raise ProjectFormatError(f"Unknown active workspace: {self.active_workspace}")
        for workspace in WORKSPACES:
            self.workspaces.setdefault(workspace, WorkspaceProject(workspace=workspace))

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": PROJECT_FORMAT,
            "version": PROJECT_VERSION,
            "project_id": self.project_id,
            "name": self.name,
            "active_workspace": self.active_workspace,
            "workspaces": {key: value.to_dict() for key, value in self.workspaces.items()},
            "migration": copy.deepcopy(self.migration),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Project":
        if not isinstance(payload, dict):
            raise ProjectFormatError("Project payload must be an object")
        if payload.get("format") != PROJECT_FORMAT:
            raise ProjectFormatError(
                f"Unsupported project format: {payload.get('format')!r}"
            )
        version = int(payload.get("version", 0) or 0)
        if version != PROJECT_VERSION:
            raise ProjectFormatError(f"Unsupported project version: {version}")
        raw_workspaces = payload.get("workspaces")
        if not isinstance(raw_workspaces, dict):
            raise ProjectFormatError("Project workspaces must be an object")
        workspaces = {
            key: WorkspaceProject.from_dict(value)
            for key, value in raw_workspaces.items()
            if key in WORKSPACES
        }
        project = cls(
            name=str(payload.get("name") or "Untitled"),
            project_id=str(payload.get("project_id") or uuid.uuid4().hex),
            active_workspace=str(payload.get("active_workspace", "video_overlay")),
            workspaces=workspaces,
            migration=copy.deepcopy(payload.get("migration") or {}),
        )
        for workspace in WORKSPACES:
            project.workspaces.setdefault(workspace, WorkspaceProject(workspace=workspace))
        return project

    def save(self, path: str | os.PathLike[str]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        tmp.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(tmp, target)
        return target

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> "Project":
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ProjectFormatError(f"Cannot read project: {exc}") from exc
        return cls.from_dict(payload)

    def asset_references(self) -> list[str]:
        refs: list[str] = []
        for workspace in self.workspaces.values():
            if workspace.media_path:
                refs.append(workspace.media_path)
            for layer in workspace.image_layers:
                for key in ("path", "processed_path"):
                    value = str(layer.get(key, "") or "")
                    if value and value not in refs:
                        refs.append(value)
        return refs


def is_legacy_project(payload: Any) -> bool:
    return (
        isinstance(payload, dict)
        and isinstance(payload.get("state"), dict)
        and payload.get("format") != PROJECT_FORMAT
        and any(
            key in payload for key in ("app", "version", "canvas_width", "canvas_height")
        )
    )


def migrate_legacy_project(
    payload: dict[str, Any],
    source_path: str | os.PathLike[str] | None = None,
) -> Project:
    """Explicitly convert a legacy ``.titlegui`` payload into a Titler project.

    All legacy layer dictionaries and style values are preserved verbatim in
    the migrated video workspace. Image/media paths are retained as absolute
    or relative references; assets are never rewritten or deleted.
    """
    if not is_legacy_project(payload):
        raise LegacyProjectError(
            "Legacy migration expects a TitleGUI template payload with a state object"
        )
    source_version = int(payload.get("version", 1) or 1)
    if source_version < 1 or source_version > 5:
        raise LegacyProjectError(f"Unsupported legacy template version: {source_version}")
    source_name = str(payload.get("app", "TitleGUI"))
    if source_name.lower() not in {"titlegui", "titler"}:
        raise LegacyProjectError(f"Unsupported legacy application marker: {source_name}")
    format_code = str(payload.get("format", "landscape") or "landscape")
    canvas = Canvas(
        width=_clamp_int(payload.get("canvas_width"), 16, 32768, 1920),
        height=_clamp_int(payload.get("canvas_height"), 16, 32768, 1080),
        format_code=format_code,
    )
    text_layers = copy.deepcopy(payload.get("text_layers") or [])
    image_layers = copy.deepcopy(payload.get("image_layers") or [])
    subtitle_layers = copy.deepcopy(payload.get("subtitle_layers") or [])
    if not isinstance(text_layers, list) or not isinstance(image_layers, list):
        raise LegacyProjectError("Legacy text_layers and image_layers must be lists")
    if not isinstance(subtitle_layers, list):
        raise LegacyProjectError("Legacy subtitle_layers must be a list")
    order = [str(item) for item in (payload.get("layer_order") or [])]
    name = Path(source_path).stem if source_path else "Migrated project"
    project = Project(
        name=name,
        active_workspace="video_overlay",
        migration={
            "source": "titlegui-template",
            "source_version": source_version,
            "source_app": source_name,
            "source_path": str(source_path) if source_path else "",
            "migrated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "legacy_format": format_code,
            "legacy_format_label": str(payload.get("format_label", "") or ""),
        },
    )
    project.workspaces["video_overlay"] = WorkspaceProject(
        workspace="video_overlay",
        canvas=canvas,
        state=copy.deepcopy(payload.get("state") or {}),
        text_layers=text_layers,
        image_layers=image_layers,
        subtitle_cues=subtitle_layers,
        subtitle_style=copy.deepcopy(payload.get("subtitle_style") or {}),
        layer_order=order,
    )
    return project


def migrate_legacy_file(
    source: str | os.PathLike[str],
    destination: str | os.PathLike[str] | None = None,
) -> Path:
    source_path = Path(source)
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LegacyProjectError(f"Cannot read legacy project: {exc}") from exc
    project = migrate_legacy_project(payload, source_path=source_path)
    target = Path(destination) if destination else source_path.with_suffix(".titler")
    if target.resolve() == source_path.resolve():
        raise LegacyProjectError("Migration destination must differ from the legacy source")
    return project.save(target)
