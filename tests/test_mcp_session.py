from __future__ import annotations

import json
from pathlib import Path

import pytest

from titler.ai.provider import CommandRegistry, ConfirmationRequiredError
from titler.core.session import TitlerSession
from titler.mcp.commands import register_titler_commands
from titler.mcp.server import MCPToolServer

from .conftest import make_video


def test_mcp_project_layer_subtitle_export_and_undo(tmp_path: Path) -> None:
    video = make_video(tmp_path / "source.mp4", width=640, height=360, seconds=1.0)
    session = TitlerSession()
    session.project.name = "MCP production"
    session.workspace().media_path = str(video)
    session.workspace().canvas.width = 1920
    session.workspace().canvas.height = 1080
    registry = register_titler_commands(CommandRegistry(), session)
    server = MCPToolServer(registry)
    names = {tool["name"] for tool in server.list_tools()}
    assert {
        "project.inspect",
        "media.inspect",
        "timeline.inspect",
        "layer.add",
        "layer.update",
        "layer.remove",
        "subtitle.add",
        "subtitle.update",
        "subtitle.remove",
        "subtitle.export",
        "export.configure",
        "export.inspect",
        "history.undo",
        "history.redo",
    } <= names
    ctx = session.context()

    def call(name, args=None, confirmed=False):
        return server.call_tool(name, args or {}, session.context(confirmed=confirmed))

    result = call("project.inspect")
    assert result["isError"] is False
    assert json.loads(result["content"][0]["text"])["result"]["project"]["name"] == "MCP production"

    media = call("media.inspect")
    assert media["isError"] is False
    media_payload = json.loads(media["content"][0]["text"])["result"]
    assert media_payload["width"] == 640 and media_payload["kind"] == "video"
    forbidden = call("media.inspect", {"path": "/etc/passwd"})
    assert forbidden["isError"] is True
    assert "PermissionError" in forbidden["content"][0]["text"]

    added = call("layer.add", {"kind": "text", "text": "Hello", "x": 100, "y": 200, "width": 500, "height": 100, "font_size": 96})
    assert added["isError"] is False
    layer = json.loads(added["content"][0]["text"])["result"]
    layer_id = layer["id"]
    updated = call("layer.update", {"id": layer_id, "changes": {"text": "Updated", "rotation": 12}})
    assert updated["isError"] is False
    assert json.loads(updated["content"][0]["text"])["result"]["text"] == "Updated"
    invalid = call("layer.add", {"kind": "text", "font_size": "not-an-int"})
    assert invalid["isError"] is True
    assert "ValueError" in invalid["content"][0]["text"]

    cue = json.loads(call("subtitle.add", {"start": 0.2, "end": 0.8, "text": "Line"})["content"][0]["text"])["result"]
    assert cue["text"] == "Line"
    assert json.loads(call("subtitle.export", {"format": "srt"})["content"][0]["text"])["result"]["count"] == 1
    export_ok = call("export.configure", {"settings": {"width": 1280, "height": 720, "video_codec": "libx264", "audio_mode": "aac", "audio_bitrate": "384k"}})
    assert export_ok["isError"] is False
    export_info = json.loads(call("export.inspect")["content"][0]["text"])["result"]
    assert "1280:720" in " ".join(export_info["command_preview"])
    assert str(video) in export_info["command_preview"]

    remove_denied = call("layer.remove", {"id": layer_id})
    assert remove_denied["isError"] is True
    assert "ConfirmationRequiredError" in remove_denied["content"][0]["text"]
    remove_ok = call("layer.remove", {"id": layer_id}, confirmed=True)
    assert remove_ok["isError"] is False
    assert session.layers() == []

    undo = call("history.undo")
    assert json.loads(undo["content"][0]["text"])["result"] is True
    assert len(session.layers()) == 1
    redo = call("history.redo")
    assert json.loads(redo["content"][0]["text"])["result"] is True
    assert session.layers() == []


def test_session_restore_preserves_project_and_history_boundaries(tmp_path: Path) -> None:
    session = TitlerSession()
    session.workspace().text_layers.append({"id": "t1", "kind": "text", "text": "One"})
    history = session.history
    history.record(session.snapshot(), "initial")
    session.workspace().text_layers[0]["text"] = "Two"
    restored = history.undo(session.snapshot())
    assert restored is not None
    session.restore(restored)
    assert session.workspace().text_layers[0]["text"] == "One"
