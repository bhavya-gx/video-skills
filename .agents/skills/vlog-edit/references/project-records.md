# Local project records

Keep the following under an ignored project folder such as `.local/vlog-03/`. These are editable records, not a new executable `reelkit` schema. Save the actual compositor configuration and commands separately.

- `sources.json`: stable source ID, local path, checksum, actual media properties, supplied day/date, duplicate relationship if any.
- `editorial-profile.md`: selected enduring style, framing, caption/sound/pacing rules and approved changes. Link to local licensed assets without publishing them.
- `versions/v1/timeline.json`: source ID and native in/out frames, playback rate, output start/frame count, picture/audio operations and assets. Use one declared output frame rate. Preserve fractional native positions or sample anchors when a rate change requires them.
- `versions/v1/requests.json`: exact requested change, referenced version and timestamp, source cue, chosen boundary, new output time, status (`applied`, `pending`, `cancelled`) and evidence path. Never mark a note applied just because it appears in a plan.
- `versions/v1/render-command.json` or the actual editor project: enough to reproduce the render without hidden session state.
- `versions/v1/validation.json`: real probe, full decode, duration/sync/audio checks and editorial review evidence. Record limits of the inspection.
- `LATEST.json`: current checked version, playable video, timeline, review page if available, validation, unresolved assets and prior version. Update only after the candidate passes the intended checks.

For a revision, map the user's old output timestamp to its source interval, choose the complete spoken/action boundary, then conform through inserts/removals. Preserve the source mapping after changing speed. The user should be able to say “in v1 at 1:12” after v2 exists without the request moving to unrelated footage.

An uncut assembly and a draft are different deliverables. Clearly label review resolution and final export resolution; don't call an upscaled low-resolution GIF native 4K. At delivery give the current version's duration and links, relevant changed cue timestamps, and a short list of anything still needed.
