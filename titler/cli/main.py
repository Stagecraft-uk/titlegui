# SPDX-License-Identifier: GPL-3.0-or-later
"""Command-line access to the same Titler libraries used by the Qt UI."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from .. import __version__
from ..cache.store import CacheStore
from ..core.project import Project, migrate_legacy_file
from ..media.probe import probe_media
from ..media.proxy import ProxyManager
from ..platform.capabilities import discover_capabilities
from ..platform.paths import AppPaths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="titler",
        description="Titler - cross-platform image and video titling studio",
    )
    parser.add_argument("--version", action="store_true", help="show Titler version")
    subparsers = parser.add_subparsers(dest="command")
    gui = subparsers.add_parser("gui", help="launch the Qt 6 desktop interface")
    gui.add_argument("media", nargs="?", help="optional media or project to open")
    info = subparsers.add_parser("info", help="probe a media file with ffprobe")
    info.add_argument("media")
    subparsers.add_parser("capabilities", help="show runtime platform capabilities")
    migrate = subparsers.add_parser(
        "migrate", help="explicitly migrate a legacy .titlegui template to .titler"
    )
    migrate.add_argument("source")
    migrate.add_argument("--output")
    proxy = subparsers.add_parser("proxy", help="create or reuse a persistent preview proxy")
    proxy.add_argument("media")
    proxy.add_argument(
        "--quality",
        default="auto",
        choices=["auto", "original", "360p", "540p", "720p", "1080p"],
    )
    proxy.add_argument("--cache-dir")
    cache = subparsers.add_parser("cache", help="inspect or clear persistent cache")
    cache.add_argument("action", choices=["stats", "clear"], nargs="?", default="stats")
    cache.add_argument("--cache-dir")
    cache.add_argument("--namespace", choices=CacheStore.NAMESPACES)
    project = subparsers.add_parser("project-info", help="show a .titler project summary")
    project.add_argument("project")
    return parser


def _print_json(payload: object) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.version:
        print(f"Titler {__version__}")
        return 0
    command = args.command
    if command is None:
        return _launch_gui(None)
    if command == "gui":
        target = args.media
        if target and str(target).lower().endswith(".titler"):
            project = Project.load(target)
            workspace = project.workspaces[project.active_workspace]
            target = workspace.media_path or None
        return _launch_gui(target)
    if command == "info":
        info = probe_media(args.media)
        _print_json(info.to_dict())
        return 0
    if command == "capabilities":
        caps = discover_capabilities()
        payload = asdict(caps)
        payload["tools"] = {name: asdict(tool) for name, tool in caps.tools.items()}
        payload["backends"] = [asdict(backend) for backend in caps.backends]
        _print_json(payload)
        return 0
    if command == "migrate":
        target = migrate_legacy_file(args.source, args.output)
        _print_json(
            {
                "source": args.source,
                "output": str(target),
                "format": Project.load(target).to_dict()["format"],
            }
        )
        return 0
    if command == "proxy":
        cache_root = Path(args.cache_dir) if args.cache_dir else AppPaths.discover().proxies_dir.parent
        manager = ProxyManager(CacheStore(cache_root))
        result = manager.ensure_proxy(
            args.media,
            args.quality,
            on_progress=lambda event: print(
                f"{event.stage}: {event.percent:.1f}% frame={event.frame}",
                file=sys.stderr,
            ),
        )
        _print_json(
            {
                "path": result.path,
                "cache_hit": result.cache_hit,
                "manifest": result.manifest.to_dict(),
            }
        )
        return 0
    if command == "cache":
        root = Path(args.cache_dir) if args.cache_dir else AppPaths.discover().cache_dir
        store = CacheStore(root).ensure()
        if args.action == "clear":
            store.clear(args.namespace)
        stats = store.stats()
        _print_json(
            {
                "root": str(root),
                "total_bytes": stats.total_bytes,
                "namespaces": stats.namespaces,
                "entries": stats.entries,
            }
        )
        return 0
    if command == "project-info":
        project = Project.load(args.project)
        payload = project.to_dict()
        payload["assets"] = project.asset_references()
        _print_json(payload)
        return 0
    parser.error(f"Unknown command: {command}")
    return 2


def _launch_gui(initial: str | None) -> int:
    try:
        from ..ui.app import run_gui
    except ImportError as exc:
        print(f"Titler Qt interface requires PySide6: {exc}", file=sys.stderr)
        return 2
    return run_gui([], initial_media=initial)


if __name__ == "__main__":
    raise SystemExit(main())
