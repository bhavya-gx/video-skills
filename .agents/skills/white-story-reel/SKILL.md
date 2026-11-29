---
name: white-story-reel
description: Reuse the saved portrait story-reel style with static white type behind the speaker, selective full-screen personal B-roll, gently paced dialogue, rounded pops and magic sparkles. Use when this named template or its white behind-the-head style is requested.
---

# White Story Reel

Make a personal story reel that alternates clean talking-head footage with relevant full-screen B-roll. This is a **1080×1920, 30 fps** preset, with **540×960** previews. It is separate from the repository's browser-editor templates and landscape vlog styles. Current user instructions override this preset.

## Keep the saved look

- One licensed local **Helvetica Neue Bold** face, only **68 px** and **160 px** at the design resolution. All added lettering is opaque **white**, with **2 px ink-to-ink line gaps**. No shadow, outline, backing plate or visible border. The public package does not bundle Helvetica.
- Keep each phrase static throughout its cue: no drift, tracking, wobble, automatic position cycling or pulsing. Place phrases near the head inside an invisible safe area. Default small base captions finish at **y=595**; use deliberate shot-specific placements when a subject moves or the background changes.
- Every large word belongs **behind the actual person for the whole cue**, including hair and hands. Use an aligned subject matte; a foreground title positioned near the head is not equivalent. Preserve essential readable letters around the silhouette.
- Show each phrase once. When mixing large and small type, split its words into ordered, non-overlapping parts; do not repeat a large keyword in a second subtitle. Legitimate repeated words in the spoken phrase remain legitimate.
- B-roll fills the portrait canvas, with natural framing and muted camera audio. No cards, frames, decorative borders or blurred fill. A horizontal shot with white space above/below is available only as an explicit per-shot choice. B-roll captions use the small/front treatment; the prepared renderer rejects large/behind text over B-roll without its own subject matte.
- Natural colour. Apply only technical rotation, aspect and HDR-to-SDR conversion unless the user requests a grade. Never compound a previous look.

Measured settings are in [assets/style.json](assets/style.json). They are defaults for this named preset, not universal rules for other videos.

## Prepare the story and sources

Read an installed `assets/local-reference.json` when present. It points to the user's retained reference export and editable project; keep that file and its personal media local. Reusing the saved project means preserving its current source selections and complete ending, rather than restarting from an old draft. A retained project can use an older private schema: read its recorded render instructions, and translate its source/output map into the prepared format below before using this public renderer. Renaming an old JSON file is not a format conversion.

For new footage, inspect actual media, transcribe the recorded speech, and select the intended complete takes. Remove abandoned repetitions and dead stretches while preserving quiet syllables, real breaths and complete thoughts. Keep the raw compilation and previous exports. Place B-roll on the matching spoken idea, with stretches of uninterrupted talking head; do not add a cutaway for every word or impose a fixed 50/50 quota.

This preset uses **1.01× nominal speech speed** unless changed. Apply the target once. Keep picture, matte, captions, B-roll and sound anchors aligned through cuts and speed changes. Record both source ranges and current output frames. Do not reuse timestamps or selected clips from a different story.

The renderer takes a **prepared** base video, matched subject matte, trimmed B-roll, frame-timed captions and premixed audio. It does not transcribe, choose shots or generate a matte. Prepare those with available local tools; do not substitute an unrelated portrait or a rectangular mask. Follow [references/project-format.md](references/project-format.md), including its readiness checks and explicit font-substitution setting.

## Build the sound

Use a clean voice stem plus an isolated effects stem. Rounded pops punctuate selected picture/text reveals; short airy swishes support a few cuts; magic bell cascades mark aspiration, a milestone or the closing thought. Keep sincere low moments clear. Event density follows the content and the user's request for more or fewer effects; the saved reel's exact counts are not a quota.

Use [references/audio-and-timing.md](references/audio-and-timing.md) for the sound and speed helpers. They generate original sounds locally, record every cue, and retain separate voice/FX/mix files. Effects remain below the voice, with full sparkle tails. No recurring ticking bed, automatic sound on every caption, or old mixed soundtrack under the new mix. An extracted reference “music” stem can retain effects and speech; do not treat it as clean music.

When reference analysis is uncertain, distinguish observed sounds from inferred sound families. Recreation is not an exact library match. A waveform or decode test does not replace listening.

## Render and review

Use Python 3.10+, Pillow, imageio-ffmpeg and NumPy; in the repository, install `requirements.txt` and `requirements-portrait.txt` into the project environment. Scripts also work from an installed personal skill. Paths in a project are relative to its folder unless absolute.

```sh
python SKILL_DIR/scripts/render.py --project /path/to/project --check
python SKILL_DIR/scripts/render.py --project /path/to/project \
  --width 540 --output /path/to/preview.mp4
python SKILL_DIR/scripts/render.py --project /path/to/project \
  --width 1080 --output /path/to/master.mp4
```

For composition checks use `--stills-only --still-frames 0 30 60`. Review the actual matte across the full title cue, phrase partitions, white type near the head, crops, cut entries and the last frame. Inspect source orientation and technical colour conversion before the composition stage. Listen for clipped syllables, ticks, harsh effects and masked words; state when perceptual review was unavailable.

The renderer validates timing and prepared-media coverage, rejects overwrites, fully decodes its candidate and promotes only a valid export. Check mixed loudness separately: approximately **−17 LUFS**, with true peak at or below **−1 dBTP**. Deliver a playable versioned MP4, project/source map, cue manifest and validation. Save the verified file before updating the project's latest pointer.

Keep private footage, transcripts, review images, model weights, proprietary fonts and machine paths out of public packages. The public skill contains reusable geometry, instructions and code. Invoking it does not itself authorize publishing a video or changing a GitHub repository.
