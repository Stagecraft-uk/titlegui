# Titler project format

Titler projects are UTF-8 JSON files with the extension `.titler`.

```json
{
  "format": "titler-project",
  "version": 1,
  "project_id": "32-hex id",
  "name": "My production",
  "active_workspace": "video_overlay",
  "workspaces": {
    "title_card": { "workspace": "title_card", "canvas": {"width": 1920, "height": 1080, "format": "landscape"},
      "media_path": "", "state": {}, "text_layers": [], "image_layers": [], "subtitle_cues": [], "subtitle_style": {}, "layer_order": [] },
    "video_overlay": { "workspace": "video_overlay", "canvas": {"width": 3840, "height": 2160, "format": "4k"},
      "media_path": "/path/source.mp4", "state": {}, "text_layers": [], "image_layers": [], "subtitle_cues": [], "subtitle_style": {}, "layer_order": [] }
  },
  "migration": {}
}
```

## Migration from legacy `.titlegui` templates

Migration is explicit and non-destructive:

- CLI: `python3 -m titler migrate old.titlegui --output new.titler`
- GUI: **File -> Migrate Legacy Project…**
- API: `titler.core.project.migrate_legacy_project()` or `migrate_legacy_file()`

The legacy `state`, `text_layers`, `image_layers`, `subtitle_layers`, `layer_order`, `subtitle_style`, canvas dimensions and format are copied into the migrated `video_overlay` workspace. Image paths (including processed background-removal paths) are preserved verbatim; assets are never deleted or rewritten. Migration metadata records the source path, version and timestamp. Legacy files are never read implicitly by the new application.

Validation rejects unknown format markers and unsupported versions with `ProjectFormatError` / `LegacyProjectError`.
