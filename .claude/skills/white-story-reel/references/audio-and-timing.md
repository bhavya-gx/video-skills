# Pops, magic and aligned speed

Prepare a clean voice stem first. This preset's default nominal speed is 1.01×, with natural pitch and a gentle vocal tone. Preserve complete syllables and breaths; remove only confirmed abandoned takes, repeated words and unhelpful pauses. Short audio splice fades soften cut boundaries. Any de-noising/EQ belongs in a separate recorded preparation step, not repeated every time effects change.

## Effects

The local generator supplies original sounds: `round-pop`, `low-plop`, `light-pop`, `soft-air`, `magic-gentle` and `magic-shimmer`. Rounded attacks avoid sharp ticks. Magic sounds are bell cascades with complete decay, not endlessly repeated glitter music. Generation needs NumPy and the bundled FFmpeg interface; no service, API key or downloaded effect library is required.

Use a JSON list of cues with `frame`, `kind` and `peak_dbfs`, optionally a short `reason`. Timing comes from the new speech and picture, never the reference reel's old timestamps. Use selected shot/title reveals, an activity change, a milestone or an aspirational phrase. Leave emotional passages room. A request for more pops authorizes greater density, not a sound on every word. A magic tail beneath a later soft pop can be deliberate; avoid accidental doubled cue starts.

Start around −27 to −22.5 dBFS peak for pops, −29 to −28 for airy transitions and −27 to −25 for magic. These are starting points under this voice-first mix, not loudness guarantees. Listen in context. Different recordings need different balances; do not normalize the voice merely to make effects audible.

```sh
python SKILL_DIR/scripts/sound.py --voice /path/to/voice.wav \
  --events /path/to/events.json --frames 180 --fps 30 \
  --output /path/to/new-audio-folder
```

The helper writes separate FX and mix files and a cue manifest. It does not alter voice speed or add a music bed. It rejects effects extending beyond the final frame and unsafe clipping rather than dropping tails or silently limiting the voice. Its generated sounds and scratch files are new output; existing output folders are protected from overwrite.

Keep the original clean voice separate from prior final mixes. Rebuilding from an old mix can stack old and new effects. Source-separated “music” can contain clicking, voices or other effects; omitting one SFX track does not remove sounds baked into the music stem. A truly voice-only request means reconnecting only the clean voice.

## Absolute speed changes

```sh
python SKILL_DIR/scripts/timing.py --input /path/to/project.json \
  --output /path/to/retimed-project.json --from-speed 1.02 --to-speed 1.01
```

Use the source/target speeds as absolute nominal values. Map all caption, shot and cue boundaries once with the same rational transform. Preserve original source timestamps and identities. Regenerate every invalidated prepared stream before calling the renderer; a changed JSON timestamp does not retime the actual media.

For an existing 1.02× picture/voice, a 1.01× target has picture-time factor 102/101 and audio atempo 101/102. Re-encode picture/matte using that transform, preserve the complete final frame, and use pitch-preserving tempo on the clean voice only. Remix effects afterwards. A 30 fps frame grid can pad the final end by less than one frame; preserve this in the mapping rather than repeatedly rounding segment durations.

## Review evidence

Measure integrated loudness near −17 LUFS and true peak ≤−1 dBTP on the actual encoded export. Check for clipping, missing tails, doubled cues, voice timing and silence outside the scheduled FX windows. Review matte/text/cut frames alongside each sound anchor. Listen for the intended texture and intelligibility; signal measurements and semantic descriptions do not alone establish perceptual quality. Record limitations rather than claiming an exact sound match from uncertain evidence.
