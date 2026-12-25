# SPDX-License-Identifier: GPL-3.0-or-later
"""Validated Titler command definitions exposed through MCP and AI providers."""

from __future__ import annotations

import uuid
from typing import Any

from ..ai.provider import CommandContext, CommandRegistry, CommandSpec
from ..core.project import WorkspaceProject
from ..core.session import TitlerSession
from ..export.encoder import ExportSettings, build_export_command
from ..media.models import MediaRef, MediaRole
from ..media.probe import probe_media
from ..subtitles.formats import to_ass, to_srt, to_webvtt
from ..subtitles.models import SubtitleCue


def _session(ctx: CommandContext, fallback: TitlerSession) -> TitlerSession:
    session = ctx.extras.get("session")
    return session if isinstance(session, TitlerSession) else fallback


def register_titler_commands(registry: CommandRegistry, session: TitlerSession) -> CommandRegistry:
    def project_inspect(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        return {
            "project": active.project.to_dict(),
            "assets": active.asset_paths(),
            "timeline": active.timeline.to_dict(),
            "can_undo": active.history.can_undo,
            "can_redo": active.history.can_redo,
        }

    def media_inspect(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        requested = str(args.get("path", "") or "")
        if requested:
            allowed = set(active.asset_paths())
            if requested not in allowed:
                raise PermissionError("Media inspection is restricted to project media")
            path = requested
        else:
            path = active.workspace().media_path
            if not path:
                raise ValueError("Project has no active media path")
        return probe_media(path).to_dict()

    def timeline_inspect(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        return {
            "timeline": active.timeline.to_dict(),
            "duration": active.timeline.duration,
            "frame_rate": active.timeline.frame_rate,
        }

    def layer_list(args: dict[str, Any], ctx: CommandContext) -> list[dict[str, Any]]:
        return list(_session(ctx, session).layers())

    def layer_add(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        workspace = active.workspace()
        kind = str(args.get("kind", "text"))
        if kind not in {"text", "image"}:
            raise ValueError("Layer kind must be text or image")
        if kind == "image" and not str(args.get("source_path", "") or ""):
            raise ValueError("Image layers require source_path")
        layer = {
            "id": f"{kind}_{uuid.uuid4().hex[:8]}",
            "kind": kind,
            "text": str(args.get("text", "") or ""),
            "path": str(args.get("source_path", "") or ""),
            "x": float(args.get("x", 0.0)),
            "y": float(args.get("y", 0.0)),
            "w": float(args.get("width", 400.0)),
            "h": float(args.get("height", 120.0)),
            "font_size": int(args.get("font_size", 72)),
            "color": str(args.get("color", "#FFFFFF")),
            "rotation": float(args.get("rotation", 0.0)),
            "opacity": float(args.get("opacity", 1.0)),
        }
        target = workspace.text_layers if kind == "text" else workspace.image_layers
        target.append(layer)
        if layer["id"] not in workspace.layer_order:
            workspace.layer_order.append(layer["id"])
        return layer

    def _find_layer(active: TitlerSession, layer_id: str) -> tuple[WorkspaceProject, list[dict[str, Any]], int]:
        workspace = active.workspace()
        for collection in (workspace.text_layers, workspace.image_layers):
            for index, layer in enumerate(collection):
                if layer.get("id") == layer_id:
                    return workspace, collection, index
        raise KeyError(f"Layer not found: {layer_id}")

    def layer_update(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        workspace, collection, index = _find_layer(active, str(args["id"]))
        changes = dict(args.get("changes", {}) or {})
        if "kind" in changes and changes["kind"] != collection[index].get("kind"):
            raise ValueError("Changing layer kind is not supported; delete and add instead")
        collection[index].update(changes)
        return collection[index]

    def layer_remove(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        workspace, collection, index = _find_layer(active, str(args["id"]))
        removed = collection.pop(index)
        workspace.layer_order = [item for item in workspace.layer_order if item != removed.get("id")]
        return removed

    def subtitle_list(args: dict[str, Any], ctx: CommandContext) -> list[dict[str, Any]]:
        return [dict(item) for item in _session(ctx, session).workspace().subtitle_cues]

    def subtitle_add(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        cue = SubtitleCue(
            start=float(args.get("start", 0.0)),
            end=float(args.get("end", 1.0)),
            text=str(args.get("text", "")),
        ).to_dict()
        active.workspace().subtitle_cues.append(cue)
        return cue

    def _find_subtitle(active: TitlerSession, cue_id: str) -> tuple[list[dict[str, Any]], int]:
        cues = active.workspace().subtitle_cues
        for index, cue in enumerate(cues):
            if str(cue.get("id", "")) == cue_id:
                return cues, index
        raise KeyError(f"Subtitle not found: {cue_id}")

    def subtitle_update(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        cues, index = _find_subtitle(active, str(args["id"]))
        changes = dict(args.get("changes", {}) or {})
        cues[index].update(changes)
        return cues[index]

    def subtitle_remove(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        cues, index = _find_subtitle(active, str(args["id"]))
        return cues.pop(index)

    def subtitle_export(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        cues = [SubtitleCue.from_dict(item) for item in active.workspace().subtitle_cues]
        fmt = str(args.get("format", "srt")).lower()
        content = to_ass(cues) if fmt == "ass" else (to_webvtt(cues) if fmt == "vtt" else to_srt(cues))
        return {"format": fmt, "content": content, "count": len(cues)}

    def export_configure(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        settings = ExportSettings.from_dict(args.get("settings", args))
        if settings.burn_in_subtitles and not settings.subtitle_path:
            raise ValueError("Subtitle burn-in requires subtitle_path")
        active.export_settings = settings
        return settings.to_dict()

    def export_inspect(args: dict[str, Any], ctx: CommandContext) -> dict[str, Any]:
        active = _session(ctx, session)
        workspace = active.workspace()
        result = {"settings": active.export_settings.to_dict(), "media_path": workspace.media_path}
        if workspace.media_path:
            try:
                info = probe_media(workspace.media_path)
                result["command_preview"] = build_export_command(
                    MediaRef(workspace.media_path, MediaRole.ORIGINAL),
                    active.export_settings,
                    "output.mp4",
                    source_width=info.width,
                    source_height=info.height,
                    source_fps=info.fps,
                )
            except Exception as exc:
                result["command_preview_error"] = str(exc)
        return result

    def history_undo(args: dict[str, Any], ctx: CommandContext) -> bool:
        active = _session(ctx, session)
        snapshot = active.history.undo(active.snapshot())
        if snapshot is None:
            return False
        active.restore(snapshot)
        return True

    def history_redo(args: dict[str, Any], ctx: CommandContext) -> bool:
        active = _session(ctx, session)
        snapshot = active.history.redo(active.snapshot())
        if snapshot is None:
            return False
        active.restore(snapshot)
        return True

    commands = [
        CommandSpec("project.inspect", "Inspect the active project, assets and history", {"type": "object", "properties": {}}, project_inspect, record_history=False),
        CommandSpec("media.inspect", "Probe project media metadata", {"type": "object", "properties": {"path": {"type": "string"}}}, media_inspect, record_history=False),
        CommandSpec("timeline.inspect", "Inspect timeline tracks, clips and duration", {"type": "object", "properties": {}}, timeline_inspect, record_history=False),
        CommandSpec("layer.list", "List editable layers", {"type": "object", "properties": {}}, layer_list, record_history=False),
        CommandSpec(
            "layer.add",
            "Add a text or image layer",
            {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["text", "image"]},
                    "text": {"type": "string"},
                    "source_path": {"type": "string"},
                    "x": {"type": "number"},
                    "y": {"type": "number"},
                    "width": {"type": "number"},
                    "height": {"type": "number"},
                    "font_size": {"type": "integer"},
                    "color": {"type": "string"},
                    "rotation": {"type": "number"},
                    "opacity": {"type": "number"},
                },
                "additionalProperties": False,
            },
            layer_add,
        ),
        CommandSpec(
            "layer.update",
            "Update properties of a layer",
            {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}, "changes": {"type": "object"}}},
            layer_update,
        ),
        CommandSpec(
            "layer.remove",
            "Remove a layer",
            {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}},
            layer_remove,
            destructive=True,
        ),
        CommandSpec("subtitle.list", "List subtitle cues", {"type": "object", "properties": {}}, subtitle_list, record_history=False),
        CommandSpec(
            "subtitle.add",
            "Add a subtitle cue",
            {
                "type": "object",
                "required": ["start", "end", "text"],
                "properties": {
                    "start": {"type": "number"},
                    "end": {"type": "number"},
                    "text": {"type": "string"},
                },
            },
            subtitle_add,
        ),
        CommandSpec(
            "subtitle.update",
            "Update a subtitle cue",
            {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}, "changes": {"type": "object"}}},
            subtitle_update,
        ),
        CommandSpec(
            "subtitle.remove",
            "Remove a subtitle cue",
            {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}},
            subtitle_remove,
            destructive=True,
        ),
        CommandSpec(
            "subtitle.export",
            "Render subtitle cues to SRT, VTT or ASS",
            {"type": "object", "properties": {"format": {"type": "string", "enum": ["srt", "vtt", "ass"]}}},
            subtitle_export,
            record_history=False,
        ),
        CommandSpec("export.configure", "Configure export settings", {"type": "object", "properties": {}}, export_configure),
        CommandSpec("export.inspect", "Inspect export settings and original-source command preview", {"type": "object", "properties": {}}, export_inspect, record_history=False),
        CommandSpec("history.undo", "Undo the last command", {"type": "object", "properties": {}}, history_undo, record_history=False),
        CommandSpec("history.redo", "Redo the last undone command", {"type": "object", "properties": {}}, history_redo, record_history=False),
    ]
    for spec in commands:
        registry.register(spec)
    return registry
