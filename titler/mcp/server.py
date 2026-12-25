# SPDX-License-Identifier: GPL-3.0-or-later
"""Model Context Protocol tool surface for future AI agent integration."""

from __future__ import annotations

import json
from typing import Any

from ..ai.provider import CommandContext, CommandRegistry


class MCPToolServer:
    def __init__(self, commands: CommandRegistry) -> None:
        self.commands = commands

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": item["name"],
                "description": item["description"],
                "inputSchema": item["inputSchema"],
                "annotations": {
                    "destructiveHint": bool(item["destructive"]),
                    "requiresConfirmation": bool(item["requires_confirmation"]),
                },
            }
            for item in self.commands.schemas()
        ]

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        context: CommandContext | None = None,
    ) -> dict[str, Any]:
        try:
            result = self.commands.execute(name, arguments or {}, context)
            payload = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {"name": result.name, "result": result.result}, ensure_ascii=False
                        ),
                    }
                ],
                "isError": False,
            }
        except Exception as exc:
            payload = {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                "isError": True,
            }
        return payload
