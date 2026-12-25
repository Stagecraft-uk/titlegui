from __future__ import annotations

import json
from pathlib import Path

import pytest

from titler.ai.provider import (
    AIChunk,
    AIProvider,
    AIProviderRegistry,
    AIRequest,
    CommandContext,
    CommandRegistry,
    CommandSpec,
    ConfirmationRequiredError,
    MemoryCredentialStore,
    ModelCapabilities,
)
from titler.cli.main import main as cli_main
from titler.core.history import HistoryManager
from titler.export.encoder import (
    ExportSettings,
    ExportSourceError,
    build_export_command,
    run_export,
)
from titler.mcp.server import MCPToolServer
from titler.media.models import MediaRef, MediaRole
from titler.media.probe import probe_media

from .conftest import make_video


def test_export_command_always_uses_original_and_burn_in_defaults_off(tmp_path: Path) -> None:
    original = MediaRef("/media/original.mp4", MediaRole.ORIGINAL)
    settings = ExportSettings(width=1280, height=720)
    cmd = build_export_command(original, settings, tmp_path / "out.mp4")
    assert "/media/original.mp4" in cmd
    assert "scale=1280:720:flags=lanczos,setsar=1" in cmd
    assert "subtitles=" not in " ".join(cmd)
    assert "-c:a" in cmd and cmd[cmd.index("-c:a") + 1] == "copy"
    proxy = MediaRef("/cache/proxies/abc/proxy.mp4", MediaRole.PROXY)
    with pytest.raises(ExportSourceError):
        build_export_command(proxy, settings, tmp_path / "out.mp4")
    subtitle = tmp_path / "subs.srt"
    subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")
    burn = ExportSettings(burn_in_subtitles=True, subtitle_path=str(subtitle))
    burn_cmd = build_export_command(original, burn, tmp_path / "burn.mp4")
    assert any("subtitles=" in item for item in burn_cmd)
    with pytest.raises(ExportSourceError):
        build_export_command(original, burn.__class__(burn_in_subtitles=True, subtitle_path=""), tmp_path / "x.mp4")


def test_real_export_from_original(tmp_path: Path, sample_video: Path) -> None:
    output = tmp_path / "export.mp4"
    settings = ExportSettings(width=640, height=360, preset="ultrafast", crf=28)
    command = build_export_command(MediaRef(str(sample_video)), settings, output)
    progress = []
    result = run_export(command, duration=2.0, on_progress=progress.append)
    assert result == output and output.is_file() and output.stat().st_size > 1000
    info = probe_media(str(output))
    assert (info.width, info.height) == (640, 360)
    assert any(item.stage == "complete" for item in progress)


class FakeProvider(AIProvider):
    provider_id = "fake"

    def capabilities(self):
        return [ModelCapabilities("fake", "fake-1", "Fake 1", streaming=True, tools=("add_title",))]

    def stream(self, request):
        yield AIChunk(text="hello ")
        yield AIChunk(text="world", done=True)


def test_ai_provider_registry_and_optional_credentials() -> None:
    registry = AIProviderRegistry()
    registry.register(FakeProvider())
    assert registry.providers() == ["fake"]
    provider = registry.get("fake")
    chunks = list(provider.stream(AIRequest(prompt="hi")))
    assert "".join(c.text for c in chunks) == "hello world"
    assert chunks[-1].done
    store = MemoryCredentialStore()
    assert store.get("svc", "acct") is None
    store.set("svc", "acct", "secret")
    assert store.get("svc", "acct") == "secret"
    store.delete("svc", "acct")
    assert store.get("svc", "acct") is None
    assert registry.models()[0].model_id == "fake-1"


def test_ai_commands_validate_confirm_and_record_undo() -> None:
    registry = CommandRegistry()
    received = []

    def add_title(args, ctx):
        received.append(args["text"])
        ctx.project["title"] = args["text"]
        return args["text"]

    registry.register(
        CommandSpec(
            "add_title",
            "Set the title text",
            {
                "type": "object",
                "required": ["text"],
                "properties": {"text": {"type": "string"}},
                "additionalProperties": False,
            },
            add_title,
        )
    )
    registry.register(
        CommandSpec(
            "delete_all",
            "Delete all work",
            {"type": "object", "properties": {}},
            lambda args, ctx: "deleted",
            destructive=True,
        )
    )
    project = {"title": ""}
    history = HistoryManager()
    ctx = CommandContext(
        project=project,
        history=history,
        snapshot_factory=lambda: dict(project),
        restore=lambda snap: project.update(snap),
    )
    result = registry.execute("add_title", {"text": "Hello"}, ctx)
    assert result.result == "Hello" and result.undo_recorded
    assert project["title"] == "Hello" and received == ["Hello"]
    assert history.can_undo
    with pytest.raises(ValueError):
        registry.execute("add_title", {}, ctx)
    with pytest.raises(ValueError):
        registry.execute("add_title", {"text": "x", "extra": 1}, ctx)
    with pytest.raises(ConfirmationRequiredError):
        registry.execute("delete_all", {}, ctx)
    confirmed = CommandContext(project=project, confirmed=True)
    assert registry.execute("delete_all", {}, confirmed).result == "deleted"
    server = MCPToolServer(registry)
    tools = server.list_tools()
    assert {tool["name"] for tool in tools} == {"add_title", "delete_all"}
    call = server.call_tool("add_title", {"text": "Via MCP"}, CommandContext(project=project))
    assert call["isError"] is False
    assert json.loads(call["content"][0]["text"])["result"] == "Via MCP"
    bad = server.call_tool("add_title", {}, CommandContext(project=project))
    assert bad["isError"] is True


def test_cli_info_migrate_capabilities_and_proxy(tmp_path: Path, sample_video: Path, capsys) -> None:
    assert cli_main(["--version"]) == 0
    assert "Titler" in capsys.readouterr().out
    assert cli_main(["info", str(sample_video)]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["kind"] == "video" and info["width"] == 1280
    assert cli_main(["capabilities"]) == 0
    caps = json.loads(capsys.readouterr().out)
    assert caps["system"] in {"Linux", "Darwin", "Windows"}
    legacy = tmp_path / "legacy.titlegui"
    legacy.write_text(
        json.dumps(
            {
                "app": "TitleGUI",
                "version": 5,
                "format": "landscape",
                "canvas_width": 1920,
                "canvas_height": 1080,
                "state": {"title_text": "Hi"},
                "text_layers": [{"id": "t1", "text": "Hi"}],
                "image_layers": [],
                "subtitle_layers": [],
                "layer_order": ["t1"],
            }
        ),
        encoding="utf-8",
    )
    assert cli_main(["migrate", str(legacy)]) == 0
    migrated = json.loads(capsys.readouterr().out)
    assert Path(migrated["output"]).is_file()
    assert migrated["format"] == "titler-project"
    cache_dir = tmp_path / "proxy-cache"
    assert cli_main(["proxy", str(sample_video), "--quality", "360p", "--cache-dir", str(cache_dir)]) == 0
    proxy_out = json.loads(capsys.readouterr().out)
    assert Path(proxy_out["path"]).is_file()
    assert proxy_out["manifest"]["target_width"] == 640
    assert cli_main(["cache", "stats", "--cache-dir", str(cache_dir)]) == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["entries"] >= 1
