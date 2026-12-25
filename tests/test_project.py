from __future__ import annotations

import json
from pathlib import Path

import pytest

from titler.core.project import (
    Canvas,
    LegacyProjectError,
    Project,
    ProjectFormatError,
    migrate_legacy_file,
    migrate_legacy_project,
)

from .conftest import make_video


def legacy_payload() -> dict:
    return {
        "app": "TitleGUI",
        "version": 5,
        "format": "portrait",
        "format_label": "9:16 Portrait",
        "canvas_width": 1080,
        "canvas_height": 1920,
        "state": {"title_enabled": True, "badge_x": 12, "custom_future_key": "keep-me"},
        "text_layers": [
            {"kind": "text", "id": "txt_1", "text": "Curved", "curve": 42, "x": 13, "path": ""}
        ],
        "image_layers": [
            {"kind": "image", "id": "img_1", "path": "/media/logo.png", "processed_path": "/media/processed/logo.png", "mask": "circle"}
        ],
        "subtitle_layers": [
            {"id": "sub_1", "start_time": 0.5, "end_time": 1.5, "text": "Hello", "words": [{"text": "Hello", "start": 0.5, "end": 1.0}]}
        ],
        "layer_order": ["badge", "img_1", "txt_1", "bar"],
        "subtitle_style": {"mode": "word", "font_family": "Noto Sans"},
    }


def test_migration_preserves_legacy_content_and_assets(tmp_path: Path) -> None:
    legacy = tmp_path / "old.titlegui"
    legacy.write_text(json.dumps(legacy_payload()), encoding="utf-8")
    target = migrate_legacy_file(legacy)
    assert target == tmp_path / "old.titler"
    assert legacy.exists()
    project = Project.load(target)
    assert project.name == "old"
    assert project.active_workspace == "video_overlay"
    workspace = project.workspaces["video_overlay"]
    assert workspace.canvas == Canvas(1080, 1920, "portrait")
    assert workspace.text_layers[0]["curve"] == 42
    assert workspace.image_layers[0]["mask"] == "circle"
    assert workspace.subtitle_cues[0]["text"] == "Hello"
    assert workspace.subtitle_style["mode"] == "word"
    assert workspace.layer_order == ["badge", "img_1", "txt_1", "bar"]
    assert workspace.state["custom_future_key"] == "keep-me"
    assert "/media/processed/logo.png" in project.asset_references()
    assert project.migration["source"] == "titlegui-template"
    assert project.migration["source_version"] == 5


def test_new_project_round_trip_and_validation(tmp_path: Path) -> None:
    project = Project(name="Production")
    project.workspaces["title_card"].canvas = Canvas(1920, 1080, "landscape")
    project.workspaces["title_card"].text_layers.append({"id": "t1", "text": "Title"})
    target = project.save(tmp_path / "nested" / "production.titler")
    loaded = Project.load(target)
    assert loaded.name == "Production"
    assert loaded.workspaces["title_card"].text_layers == [{"id": "t1", "text": "Title"}]
    assert loaded.workspaces["video_overlay"].canvas.width == 1920
    with pytest.raises(ProjectFormatError):
        Project.from_dict({"format": "wrong", "version": 1, "workspaces": {}})
    with pytest.raises(ProjectFormatError):
        Project.from_dict({"format": "titler-project", "version": 999, "workspaces": {}})


def test_migration_rejects_unsupported_payloads() -> None:
    with pytest.raises(LegacyProjectError):
        migrate_legacy_project({"state": {}})
    payload = legacy_payload()
    payload["version"] = 99
    with pytest.raises(LegacyProjectError):
        migrate_legacy_project(payload)


def test_project_format_has_documented_version_fields() -> None:
    payload = Project().to_dict()
    assert payload["format"] == "titler-project"
    assert payload["version"] == 1
    assert set(payload["workspaces"]) == {"title_card", "video_overlay"}
