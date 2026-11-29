# Prepared project

The compositor consumes `project.json` in a local project folder. Paths resolve against that folder. Prepare the media after cleaning takes and choosing a target speed. The renderer is not a transcription, background-removal or automatic B-roll system.

```json
{
  "version": 1,
  "fps": 30,
  "frames": 180,
  "nominal_speed": 1.01,
  "base": "media/base.mp4",
  "matte": "media/matte.mkv",
  "audio": "audio/mix.wav",
  "font": {"path": "fonts/licensed-font.ttc", "index": 1},
  "broll": [
    {"id": "work", "start_frame": 60, "end_frame": 90,
     "clip": "media/work.mp4", "focal_x": 0.5, "layout": "full"}
  ],
  "captions": [
    {"start_frame": 0, "end_frame": 60, "text": "a new chapter",
     "parts": [
       {"text": "a new", "size": 68, "x": 540, "y": 500,
        "anchor": "center", "layer": "front"},
       {"text": "chapter", "size": 160, "x": 540, "y": 560,
        "anchor": "center", "layer": "behind"}
     ]},
    {"start_frame": 60, "end_frame": 90, "text": "building every day"},
    {"start_frame": 90, "end_frame": 180, "text": "one step at a time"}
  ],
  "effects": [{"frame": 60, "kind": "round-pop", "peak_dbfs": -24}],
  "source_map": [
    {"id": "take-1", "source": "input/talking.mov",
     "source_in": 2.0, "source_out": 8.06,
     "output_start_frame": 0, "output_end_frame": 180}
  ]
}
```

The example is fictional. Replace its timing with the actual complete recorded phrase and current picture selects. `source_map` describes editorial provenance; the compositor reads the prepared base rather than reapplying source cuts or speed.

## Media and time

- All picture is prepared at 30 fps, correctly oriented and SDR/Rec.709. The base is portrait 9:16. The base and grayscale matte cover the entire requested timeline with matching aspect, framing and frame counts. A white matte pixel retains the person in front of text; black reveals the text/background.
- Base speech, camera picture and matte share exactly the same cut map and time transform. Do not repeatedly clean or speed already prepared media.
- B-roll clips are already trimmed, framed and retimed; each starts at its file frame zero and must contain exactly its declared output frame count. `start_frame` is inclusive, `end_frame` exclusive. B-roll spans do not overlap.
- `full` fills the portrait frame proportionally, using `focal_x` as a normalized source focal point. `white-letterbox` preserves a wider shot with white space above and below, only when explicitly requested. Inspect faces and action rather than treating the center as universally correct.
- Audio is a prepared 48 kHz stereo mix covering the timeline. Source camera sound is not taken from base or B-roll by the compositor.
- `frames` is authoritative. Preserve the complete final source frame and spoken phrase. A small final-frame rounding pad is acceptable; a freeze invented to cover a short source is not.

## Text and fonts

`font.path` must resolve to a licensed local font. `index` selects a face in a TTC collection. Default is Helvetica Neue Bold; do not silently use a different typeface. An explicitly chosen substitute can set `font.allow_substitution: true`; validation reports the actual identity. This is a declared design variation, not an exact font match. Synthetic tests use an OFL font with this flag.

No `parts` means a small centered caption with its bottom at design y=595. For custom parts, x and y use the 1080×1920 design canvas; y is the top of the ink. `anchor` is horizontal left/center/right. Only sizes 68/160, opaque white and 2 px ink leading are supported. `max_width` may set a wrapping width in design pixels.

The ordered part texts, with whitespace normalized, must reproduce the full caption text. Captions do not overlap. Positions remain fixed throughout a cue. Large 160 px parts always use `layer: behind`; any behind part requires a real aligned matte. Because this prepared format has no per-B-roll matte, captions intersecting B-roll must be small and front-layered. Split a cue at the shot boundary if its treatment changes. Keep large words near the crown with useful letter shapes visible around it, not buried completely behind the face.

## Preparation and revisions

For fresh 1× media, apply the selected 1.01× tempo exactly once to speech, picture and matte; recompute frame anchors from actual retained source durations. If the prior project already ran at 1.02× and the user asks for 1.01×, the picture-time factor is 102/101 and pitch-preserving audio tempo is 101/102. Applying atempo 1.01 to the existing mix would speed it up further.

Use `scripts/timing.py` for a revision map and read its media-readiness result. Rebuild or retime base, matte and B-roll to the new map before rendering. The helper sets `media_ready: false` and `retime.requires_media_regeneration: true`; the renderer rejects these until the actual streams are regenerated and both flags are explicitly cleared (`media_ready: true`, regeneration false). Existing sound effects should be remixed at their new cue frames with their original pitch and duration; do not stretch a finished effects/music mixture. Recompute the target end globally so individual rounding errors do not accumulate.

Render new versioned candidates. The verified export, source map, SRT/caption data, sound manifest and validation belong together. Update the latest pointer only after the new file passes checks; keep older versions intact.
