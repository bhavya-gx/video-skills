# Claude Code entry point

This repository is Video Skills: a reel-editing skill plus three talking-head templates and a local Python/FFmpeg renderer. The skill is at `.claude/skills/reel-edit/SKILL.md` (identical to `.agents/skills/reel-edit/SKILL.md`, which Codex reads). Read README.md for setup and `docs/project-format.md` for the executable project format.

When the user pastes `prompts/first-edit.md` or asks to edit a clip, follow the skill. When they share a reference reel and ask for their version of it, follow `.claude/skills/reference-script/SKILL.md` and write only from their `voice/` facts file. Use the repository virtual environment (`.venv/bin/python` or `.venv\Scripts\python.exe`); run `python3 bootstrap.py --check` first if it does not exist. When the user has review notes (a `.review.json` beside a draft), follow the "Work through my review notes" prompt in `prompts/revisions.md`. Keep raw footage unchanged, keep working files in `.local/`, and never publish footage or renders anywhere without being told to.

For weekly YouTube vlogs, use `.claude/skills/vlog-edit/SKILL.md`; it is an agent-guided multi-clip workflow, separate from the portrait browser editor. When asked to retain editorial feedback, follow `docs/feedback-learning.md` and save the user profile locally.

For the named portrait White Story Reel preset, use `.claude/skills/white-story-reel/SKILL.md`; its static white behind-subject typography and 1.01× speed apply to that preset, not all edits.
