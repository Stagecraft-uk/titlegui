# Legacy feature inventory and migration status

The pre-Qt application in `titlegui.py` (20,081 lines, 232 methods on `TitleGuiApp` plus 91 top-level helpers) is the source inventory. This table tracks migration into the modular `titler` package. Nothing is silently dropped: unported UI functionality remains in the legacy reference until its replacement is verified.

| Capability | Legacy location/content | New modular status |
| --- | --- | --- |
| Versioned project save/load | `.titlegui` v5 JSON, `save_template`, `load_template`, sanitizers | New `.titler` v1 project model + explicit migration in `titler/core/project.py`; tests pass |
| Image title cards / video overlay workspaces | `mode`, `_capture_mode_project`, `_apply_mode_project` | `Project` has independent `title_card` and `video_overlay` workspaces; Qt inspector basic |
| Text/layer ordering, undo/redo | `_history_snapshot`, `_record_history`, text/image layer methods | `HistoryManager`; `LayerSpec`/`RenderDocument`; Qt add/select/edit text layer; full parity pending |
| Curved/rotated text | `_draw_curved_text`, `draw_text_layer` | `curved_text_points()` and curved text compositor extracted/tested; full font/outline options pending |
| Image layers, crop, masks, tint, shadows | `draw_image_layer`, `_apply_image_tint`, `_composite_with_shadow` | `LayerSpec` + Pillow compositor image/alpha/shadow/transition; crop/mask/tint UI parity pending |
| Transitions | `transition_settings_from`, `layer_transition_state`, `apply_transition_to_tile` | Transition opacity/easing in compositor; fade/slide/wipe full parity pending |
| Subtitle track/editor/karaoke | `_add_subtitle_cues`, `_refresh_subtitle_editor`, `draw_subtitle_cue` | `SubtitleCue`/`WordTiming`, SRT/VTT/ASS parsers/serialisers/karaoke; Qt table + import/export; editing UI parity pending |
| Whisper transcription / alignment | `_transcribe_audio`, whisper.cpp, `align_subtitle_cues` | Planned under `titler/ai` providers and `titler/subtitles`; optional dependencies only |
| Background removal / model manager | `remove_background_onnx`, model download manager | Planned under `titler/ai`; optional dependencies |
| Continuous playback + audio | `_start_playback_stream`, `_start_playback_audio`, `_playback_tick` | Replaced by unified `LibMpvBackend`/`PlaybackEngine` with real frame rendering; tested |
| Persistent proxy cache | Old code had no persistent proxy system | New `ProxyManager` + `CacheStore` with invalidation, progress, cancellation, frame map; tested |
| Thumbnail strip / frame index | `_submit_thumb_work`, `_visible_thumb_range` | Planned cache namespace `thumbnails` and Qt timeline/strip; not yet ported |
| Timeline track editor | `_draw_timeline`, scrub handlers | Typed `Timeline` model implemented/tested; Qt `TimelineWidget` shows ruler/cues/layers/playhead; full editing UI pending |
| Export PNG / video / stream copy | `export_png`, `export_video`, `_run_ffmpeg_video_export` | `titler/export/encoder.py` builds/runs original-source FFmpeg exports and rejects proxies; PNG export pending Qt |
| DnD | `_parse_drop_paths`, `_on_drop_files` | Qt local-file DnD + remote-drop explanation implemented |
| Fullscreen/detach preview | `open_fullscreen_preview`, `detach_preview` | Qt fullscreen preview implemented; detached dock preview via dockable preview pending |
| Fontconfig/font discovery | `configure_bundled_fontconfig`, `_build_font_catalog` | `titler/text/fonts.py` cross-platform font discovery + bundled Noto; Arch system packages documented |
| Settings/bookmarks/model storage | `_load_user_settings`, `_config_dir`, `app_data_directory` | `Settings` JSON under `titler` platform paths; legacy paths require explicit migration |
| CLI | none (Tk app only) | New `titler` CLI: `gui`, `info`, `capabilities`, `proxy`, `migrate`, `cache`, `project-info` |
| AI provider/MCP | none | Provider/command/MCP abstractions and tests implemented; live providers/model downloads are intentionally not speculative |

## Regression test map

- `tests/test_project.py`: profile-independent project round-trip and legacy v5 migration preservation.
- `tests/test_core_runtime.py`: event bus and undo/redo/gestures.
- `tests/test_config_platform.py`: `TITLER_*`-only environment, settings, runtime capabilities.
- `tests/test_cache.py`: memory LRU bounds, disk namespaces and protected eviction.
- `tests/test_media_proxy.py`: aspect-ratio dimensions, probing, persistent cache, source invalidation, cancellation, original selection.
- `tests/test_playback.py`: real libmpv unified A/V rendering, frame change, proxy/source time mapping, restart-safe cache reuse.
- `tests/test_timeline_render_subtitles.py`: timeline edits, subtitle formats/karaoke, compositing/transitions/curved text.
- `tests/test_export_ai_cli.py`: original-only export, real FFmpeg export, optional AI providers/credentials/commands/MCP, CLI.
- `tests/test_ui_qt.py`: offscreen Qt 6 dockable panels, background media open, actual rendered frame, text overlay.
