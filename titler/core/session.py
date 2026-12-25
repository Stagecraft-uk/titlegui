# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable application session shared by GUI, CLI, AI and MCP command surfaces."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from ..export.encoder import ExportSettings
from ..timeline.models import Timeline
from .history import HistoryManager
from .project import Project, WorkspaceProject


@dataclass
class TitlerSession:
    project: Project = field(default_factory=Project)
    timeline: Timeline = field(default_factory=Timeline)
    history: HistoryManager = field(default_factory=HistoryManager)
    export_settings: ExportSettings = field(default_factory=ExportSettings)

    def workspace(self) -> WorkspaceProject:
        return self.project.workspaces[self.project.active_workspace]

    def layers(self) -> list[dict[str, Any]]:
        workspace = self.workspace()
        return workspace.text_layers + workspace.image_layers

    def snapshot(self) -> dict[str, Any]:
        return {
            "project": self.project.to_dict(),
            "timeline": self.timeline.to_dict(),
            "export_settings": self.export_settings.to_dict(),
        }

    def restore(self, snapshot: dict[str, Any]) -> None:
        self.project = Project.from_dict(snapshot["project"])
        self.timeline = Timeline.from_dict(snapshot["timeline"])
        self.export_settings = ExportSettings.from_dict(snapshot["export_settings"])

    def context(self, *, confirmed: bool = False):
        from ..ai.provider import CommandContext

        return CommandContext(
            project=self,
            history=self.history,
            confirmed=confirmed,
            extras={"session": self},
            snapshot_factory=self.snapshot,
            restore=self.restore,
        )

    def asset_paths(self) -> list[str]:
        return self.project.asset_references()
