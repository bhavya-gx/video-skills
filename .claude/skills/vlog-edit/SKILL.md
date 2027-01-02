---
name: vlog-edit
description: Edit multi-clip weekly YouTube vlogs with source-anchored revisions, contextual reactions, readable screen demos, consistent sound, and a saved editorial profile. Use for long-form vlog assembly and revisions, not the portrait reel template renderer.
---

Use the repository root and its virtual environment. Read `docs/feedback-learning.md`, the project's saved editorial profile, and its latest version manifest before editing. Use [project records](references/project-records.md) to retain source/output anchors. The optional [personal vlog preset](references/personal-vlog-preset.md) reproduces the included playful pink/yellow style when the user chooses it; it is not a universal style requirement.

An installed personal copy may include `assets/local-reference.json` pointing to its owner's local profile and checked projects. Use those files for that owner's edits when relevant, preserving the distinction between current project instructions and standing preferences. Local paths and personal reference media are not part of the public package.

This is an agent-guided editing workflow. Assemble with available FFmpeg tools or another explicitly configured compositor and save the actual render commands/project. The existing `reelkit` browser editor remains a portrait template editor: do not pass an arbitrary vlog timeline to it or claim it has multi-track vlog controls.

## Start from a saved template

```sh
python SKILL_DIR/scripts/create_project.py --out /path/to/new-vlog \
  --preset playful --sources /path/to/first.mov /path/to/second.mov
```

Alternatively select `--profile /path/to/editorial-profile.md` instead of `--preset playful`. The standard-library initializer creates a local source inventory, separate uncut plan, selected profile, versioned timeline/effect/audio/request records and a pending delivery checklist. The playful preset's measured settings come from [assets/playful-style.json](assets/playful-style.json). Custom profiles do not inherit those settings. Existing project folders are never overwritten.

These records still need inspected source ranges, real word/action anchors and compositor commands. No footage is copied and no `LATEST.json` or passing validation is manufactured. Follow the current request when deciding whether to apply effects or propose options first; do not turn a previous vlog's temporary approval process into a universal rule.

## Establish the current edit

- Inspect real duration, orientation, resolution, frame rate, colour and audio streams; names and thumbnails are not enough. Inventory supplied clips and detected duplicates without deleting originals.
- Keep original media and previous exports. When requested, keep a separate uncut assembly in supplied order at 1x with original audio; an edited draft must not replace it.
- Use the named review cut as a fixed clock for the whole revision. Anchor every note to its source frame and spoken or visible cue before making any cuts. Map those anchors to the final timeline once.
- Read any current “wait,” “brainstorm first,” “no other changes,” draft-only or final-export instruction literally. A short selection answer applies to the active option set; missing assets stay explicitly pending and cancelled choices are removed.

## Cut for meaning

Use transcript, waveform, and actual playback together. Trim authorized empty pauses, false starts, filler and duplicate takes; retain complete words and deliberate expressions. A broad ASR can hide repeated syllables or misplace a boundary. Check a narrow phrase on both sides of uncertain joins. Prefer preserving a few frames to cutting an initial consonant or the end of a punchline.

Keep natural speed unless the user requests a change. Apply speed and warmth to anchored source ranges. Record the actual mix/strength once; “30% warmer” is not permission to compound the same grade on each revision. Noise cleanup must preserve voice character and account for processing latency.

## Make effects contextual

Show each date as the day begins, with its approved style and entrance sound. When moving a date, move the title and sound together once and check that neither remains at the old cue. A buffer belongs to an actual comic thinking pause and ends when speech resumes. A pink reaction frame or punch-in follows a visible mistake, aside or realization. Ordinary breaths and sincere explanations need neither.

For memes, inspect the animation and any baked-in text, match the actual setup, and respect the user's bank and approval process. If they request three options first, supply three text options for each cue and wait for selection. For standalone reactions, finish the setup, pause the vlog picture and speech, show the chosen reaction (normally no more than three seconds), then resume the retained words. A user-requested full-frame overlay during speech is a different operation. Silent GIFs do not contain dialogue; document any added sound. Record asset provenance and do not promise that third-party memes are claim-free.

Keep text wording, font, scale, colour, placement, backing and entrance sound consistent with the saved profile. Keep a screenshot correction local unless the user asks for a global change. For a global shadow removal, disable shadows on every caption and check each stage of the closing text animation. Preserve the approved colours, size, line breaks, position and timing. Do not introduce unsolicited jokes or change fundamental editing rules.

## Compose and mix

- Fill the requested canvas with meaningful picture. Follow the user's fit preference explicitly: crop-to-fill, extend/stretch, or an approved alternate composition. Never add blurred fill as an automatic fallback. If an essential face or built-in caption would be lost, inspect an alternative rather than silently crop it out.
- In every reaction zoom, check the face throughout entrance, hold and exit. Track its position when a fixed crop drifts; preserve headroom, chin and the relevant action.
- Supporting B-roll follows the spoken cue and keeps the speaker's face clear. Screen recordings need enough area to read: when requested, allocate at least one-third of the frame, move the speaker aside, and crop empty margins rather than interface controls. Preserve demo playback continuity through cuts.
- Keep dialogue intelligible, useful native reactions audible and music coherent across picture cuts. Duck the bed under speech, use brief intentional music-only sections, and blend intro/body music without fading the voice unnecessarily. Verify the licence for a selected music asset and store its source; royalty-free is not automatically public domain.
- When extending existing music, continue from the next sample at the same tempo and keep muted camera audio silent. Listen across the join for a skipped or repeated beat.
- Trigger one sound per continuous caption/effect, even if its footage crosses a picture cut. Avoid stacking the old sound during revisions.

## Apply selections from a review reel

- Label each note with its reference file. Map reel in/out points through every clip boundary to the original frames. A selection that spans two takes keeps both fragments. Replace the designated main sequence once, in the requested order, and recalculate later cues from their original anchors. Leave unrelated footage in place.
- For a replacement vocal, listen for repeated phrases in the approved source. Match the performance to visible mouth movement and a shared beat or consonant. Mute the displaced camera track only for the selected range. Check both joins and confirm that the next selection uses its own sound. Describe any lead-in where the original camera changed musical position.
- When restoring camera sound, rebuild the mix from the corresponding source samples. Listen for remaining score, doubled voices and missing effects across every camera change.
- Check requested colours and location markers on the actual frames. Keep graphics above footage-only grading and fades. Record the frame where a fade begins and the frame that must first be fully black, then inspect both.
- Recalculate interactive card positions after changing the running time. Preview each link at its spoken cue. Identify local previews separately from cards saved on the platform.

## Finish the combined cut

- Join the approved standalone intro once to the clean body. Check for an intro already present and for body footage included in a preview. Keep the intro’s embedded mix intact, with no second music layer. Inspect the last intro frame, first body frame and first complete spoken line.
- Keep approved message overlays silent. Crop unrelated messages and identifiers from every visible frame, check readability and compare the underlying dialogue and music with the approved mix.
- Save the highest-quality requested local master before a private review upload. Use the original mix for a lossless PCM master when available. Keep compressed playback copies separate and disclose any source limits.
- Decode the saved file end to end with FFmpeg and the target system’s native player or decoder where available. Record each result separately. Compare frame and sample counts, timestamps and sync at the join and end. If one decoder fails, check the container and codec configuration, repair the affected delivery and retest.

## Prepare a private review

- Rebuild chapter and card times from their original anchors. For a straight prepend, add the actual intro frame count once to body-relative cues. Leave cues already on the combined clock alone. Check the opening chapter, ordering, spacing, duplicate destinations and actual spoken references before saving. Keep end screens clear of closing text.
- When three title and thumbnail pairs are requested, keep the approved pairings and order. Preserve private visibility. Keep the alternatives ready locally and leave public experiments off. Publication or test activation requires separate authorization.
- Check the existing upload before retrying. If Studio hides or rejects a feature, retain its exact settings in the local plan, explain the constraint and report what remains pending. Verify saved settings by reopening the video. Keep the review private even when a feature is unavailable.

## Review and deliver

Maintain a checklist linking each user request to its source anchor, implementation, output time and verification. Check moving crops, full words at joins, cue timing, text readability, known pending placeholders, selected music and source audio. Use full-decode/format checks plus editorial inspection; a valid MP4 alone is not proof that the requested edit is right. When available, `python -m reelkit check` can flag technical issues, but its short-reel pause thresholds are review signals, not authority to delete a vlog's meaningful quiet moment.

Render to a candidate, verify picture/audio duration and sync, then save the requested version name. Preview before a high-quality final unless the user already requests final; use source-appropriate resolution and codec settings and disclose any source limitations. Deliver the playable video, editable project/render recipe, version/source mapping, request checklist and concise notes on unresolved assets. Replace a previous final only when authorized, retaining a recoverable prior export.

When asked for a prompt or text in chat, include the complete copy in the reply. For a caption list, use playback order, include the closing lines and preserve punctuation, symbols and line breaks.

Persist approved standing preferences using `docs/feedback-learning.md`. Keep project choices local. Nothing here runs in the background or learns from chats it cannot access; future runs reuse the saved files when loaded.
