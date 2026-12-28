# Video Skills

**Edit a talking-head reel in one prompt.** This is my reel-editing workflow, packaged as a skill for Codex with GPT-6 Astra and for Claude Code, plus three ready-made reel templates with fill-in scripts and a local editor that does the rendering.

![The three templates](assets/previews/template-gallery.jpg)

## The one prompt

Use this repository as a template (the green **Use this template** button, or [download the latest release](https://github.com/bhavya-gx/video-skills/releases/latest)). Open the folder in Codex with GPT-6 Astra, or in Claude Code, and paste:

```text
Use the reel-edit skill in this repository to edit my talking-head clip.

Source: [MY VIDEO PATH]
Template: [founder-story / product-breakdown / playful-explainer]
Optional style reference: [REFERENCE PATH OR NONE]
```

The full version with the editorial rules is [prompts/first-edit.md](prompts/first-edit.md). The skill lives in `.agents/skills/reel-edit/SKILL.md` (Codex) and `.claude/skills/reel-edit/SKILL.md` (Claude Code). Both copies are identical. The assistant inspects your footage, transcribes it locally, cuts long pauses and false starts, places the cards on the phrases you actually said, grades the colour, renders a preview, and hands you the editable project. Revise with timestamps using [prompts/revisions.md](prompts/revisions.md).

Astra, Codex and Claude Code need your own access. The model is not included and is not open source. Everything else here is.

## Weekly Vlog Edit skill

Both landscape styles now include project starters. Ask the assistant to initialize the relevant template, or run:

| Saved style | Create a fresh local project |
| --- | --- |
| **Choosing Video** — Playfair behind the speaker, pale-yellow subtitles, floating cards | `python .agents/skills/choosing-video/scripts/create_project.py --out .local/my-choosing-edit` |
| **Playful Vlog** — pink reactions, yellow asides, centered dates and contextual memes | `python .agents/skills/vlog-edit/scripts/create_project.py --out .local/my-vlog --preset playful` |

Use `.claude/skills/` instead for the identical Claude package. The starters create editable plans and saved settings, preserve original media and refuse to overwrite a project. An assistant still prepares footage, timing, sound and the actual render. No private music, footage or meme bank is included. [Choosing prompt](prompts/choosing-video.md) · [Vlog prompt](prompts/vlog-edit.md)

Use the repository template or [download the current main branch](https://github.com/bhavya-gx/video-skills/archive/refs/heads/main.zip) for the newest skills; numbered release archives are snapshots of their release date.

Use [vlog-edit](.agents/skills/vlog-edit/SKILL.md) to turn multiple clips into a 16:9 weekly vlog and revise it from named drafts. It carries forward an approved local editing profile, anchors cuts and reactions to complete spoken phrases, checks moving face crops, supports readable app-demo layouts, and records music/audio choices. See the [copyable prompt](prompts/vlog-edit.md).

```text
Use the vlog-edit skill to edit my weekly YouTube vlog.
Footage: [LOCAL FOLDER]
Dates: [DAY LABELS]
Style: [MY LOCAL PROFILE OR THE OPTIONAL PLAYFUL VLOG PRESET]
Deliverable: review draft
```

The optional [playful vlog preset](.agents/skills/vlog-edit/references/personal-vlog-preset.md) includes pink reactions, yellow bottom-left commentary, white centered activity labels and edge-to-edge video with no blurred fill. Other users can supply their own profile. New corrections are saved using the [feedback learning workflow](docs/feedback-learning.md); this is reusable local memory, not background training.

**What you receive from this workflow:** a playable versioned MP4, the actual editable project/render commands, source-to-output mapping, a request checklist, validation evidence and a concise pending-asset list. The uncut compilation is a separate deliverable when requested. A final export uses the requested/source-appropriate resolution after review or an explicit final request. No private footage, meme bank, music, proprietary fonts or AI subscription is included.

This skill guides an assistant using FFmpeg or another configured compositor. It does **not** add a one-click multi-track vlog editor to the existing portrait browser UI or ship a new executable vlog timeline engine. The existing skills and three portrait templates remain available.

## YouTube Discovery skill

Use [youtube-discovery](.agents/skills/youtube-discovery/SKILL.md) with YouTube Studio or a private analytics export to see how people find published videos. It separates Search from Browse and Suggested traffic, checks metadata and viewer links, and verifies any live edits you authorize. A [Claude Code copy](.claude/skills/youtube-discovery/SKILL.md) is included.

```text
Use $youtube-discovery to audit my published videos. Identify search opportunities
and missing links between episodes. Leave the channel unchanged.
```

## White Story Reel skill

Use [white-story-reel](.agents/skills/white-story-reel/SKILL.md) for a **9:16 personal story** with static white Helvetica Neue Bold in two sizes, large words behind the actual speaker, selected full-screen B-roll, natural colour, gentle 1.01× pacing, and rounded pop/magic accents.

![Illustrated White Story Reel layout](assets/previews/white-story-reel-layout.png)

```text
Use $white-story-reel with my new story.
Talking footage: [PATH]
Personal B-roll: [FOLDER]
Licensed Helvetica Neue Bold: [FONT PATH]
Optional saved local reference: [PROJECT PATH]
```

The public package provides a prepared-media compositor, absolute-speed timing helper, original sound generator, measured style settings and a [copyable prompt](prompts/white-story-reel.md). It supports 540×960 previews and 1080×1920 exports. Prepare a clean base, synchronized real subject matte, selected B-roll and frame-timed captions using the [project format](.agents/skills/white-story-reel/references/project-format.md). It does not automatically transcribe, choose footage, generate a matte, or add a fourth template to the existing browser editor. Install `requirements.txt` and `requirements-portrait.txt` in the project environment. Personal footage, exact saved project and proprietary fonts stay local; the sound effects are generated from original code.

## Pale Yellow Reel skill

For a single lifestyle clip with a fixed title, use [pale-yellow-reel](.agents/skills/pale-yellow-reel/SKILL.md). It saves the approved four-second, 30 fps layout: pale-yellow lettering, fixed text placement and a lower, wider crop. It provides both 540×960 previews and 1080×1920 exports, with explicit source/output timing and validation.

```text
Use the pale-yellow-reel skill to edit my portrait clip.
Source: [MY VIDEO PATH]
Local template assets: [FOLDER WITH title.png AND audio.m4a]
```

The exact lettering and audio stay in your local asset folder; public copies contain the style settings and renderer. An installed personal skill can keep the assets beside its settings. The [composition diagram](assets/previews/pale-yellow-reel-layout.png) illustrates the layout without using personal footage. This skill has its own render command and does not change the editor's three talking-head templates.

## Choosing Video skill

Use [choosing-video](.agents/skills/choosing-video/SKILL.md) for the saved **16:9 landscape** edit: white Playfair Display headings behind the speaker, pale-yellow bottom subtitles, floating B-roll cards, original camera colours and a gentle transition to brighter music. It includes measured layouts, an adaptable compositor, 960×540 previews and native-source 4K exports, with optional ProRes 422 HQ masters.

```text
Use the choosing-video skill to edit my footage in the saved landscape style.
Talking footage: [PATH]
B-roll: [FOLDER]
Local saved project or music stems: [PATH, IF AVAILABLE]
```

This standalone skill does not change the three portrait templates in the browser editor. Its renderer takes a prepared assembly, aligned subject matte, word-timed captions, cards and mixed audio; the skill guides that preparation. See the [project format](.agents/skills/choosing-video/references/project-format.md). The public package includes the Playfair OFL font, code and geometry. Personal footage, music and exact saved project stay local; Helvetica Neue requires a licensed local font.

## Warm Vlog Intro skill

Use [warm-vlog-intro](.agents/skills/warm-vlog-intro/SKILL.md) for a **four-second, 16:9** intro: a centered person cutout in front of changing “vlog” type, a fast montage strip that expands to fill the frame, and a warm grade across the full composition. Fonts change every 0.3 seconds. It includes editable source selects, local matte preparation, 1280×720 previews and 4K MP4/ProRes 4444 XQ exports.

![Warm Vlog Intro layout](assets/previews/warm-vlog-intro-layout.png)

```text
Use the warm-vlog-intro skill to make my four-second YouTube intro.
Foreground: [VIDEO PATH AND FOUR-SECOND SELECT]
Background footage: [CLIPS OR FOLDER]
Music: [FOUR-SECOND STEREO 48 KHZ MIX]
Local model and licensed fonts: [PATHS]
```

Create the project in `.local/` and fill in its source paths before preparing media. The public package includes the design settings, renderer, preparation helpers and OFL Playfair font. Supply your own footage, music, MODNet model and licensed Didot/Helvetica Neue fonts. See the [project controls](.agents/skills/warm-vlog-intro/references/project.md) and install `requirements-portrait.txt` for NumPy and optional matte inference. This standalone skill has matching Codex and Claude Code packages.

## Script from a reel that already works

Before you record, hand the assistant a reel you admire and your own facts:

```text
Use the reference-script skill in this repository to write my version of a reel.

Reference: [LINK, FILE PATH, OR PASTED TRANSCRIPT]
My facts: voice/[MY NAME].md
```

It logs the reference beat by beat (transcript, hook, B-roll, captions, pace), then writes your version beside it in one table: time, their line, your line, the visual, the on-screen text. Every number, name and goal comes from your facts file, written once from [voice/facts-interview.md](voice/facts-interview.md); anything missing is marked `[CHECK]` instead of invented. You revise line by line, record, and the `reel-edit` skill takes it from there. The full prompt is [prompts/reference-script.md](prompts/reference-script.md); [voice/example-facts.md](voice/example-facts.md) is a filled example for a fictional founder.

## No AI account? Use the editor

1. Install [Python 3.12 or newer](https://www.python.org/downloads/) if you do not already have it.
2. Open **Start-Mac.command** on Mac, **Start-Windows.bat** on Windows, or run `sh start-linux.sh` on Linux. The first setup installs the tools inside this folder and needs internet access. Leave that window open.
3. The local editor opens in your browser. Click **Try an illustrated demo**, or add your own footage. Choose a style, edit the words, and click **Render preview**. Review it, then **Export 1080p**.

If the launcher does not open, run `python3 bootstrap.py` (Windows: `py bootstrap.py`) from a terminal in this folder. See [troubleshooting](docs/troubleshooting.md). Nothing is installed into your global Python. Speech recognition and optional background separation run on your computer and download a model on first use.

## Three templates, make them yours

| Template | Best for | Look | Fill-in script |
| --- | --- | --- | --- |
| **Founder Story** | Founder profiles, origin stories, lessons | Editorial serif, cream note cards, warm accents | [scripts/founder-story.md](scripts/founder-story.md) |
| **Product Breakdown** | Launches, tool reviews, feature explainers | Bold sans type, numbered white cards, muted green | [scripts/product-breakdown.md](scripts/product-breakdown.md) |
| **Playful Explainer** | AI concepts, analogies, approachable explainers | Bold amber type, original icons, subtle sound hooks | [scripts/playful-explainer.md](scripts/playful-explainer.md) |

Watch the [Founder](assets/previews/founder-story.mp4), [Product](assets/previews/product-breakdown.mp4), or [Explainer](assets/previews/playful-explainer.mp4) demos. They use an original illustration and no recorded speech, so you can try the whole renderer before adding your own footage. The example companies are fictional.

Each template is a JSON file in `templates/`. Copy one, change the hook, cards, ending, colours and positions, and it is your style. The [project format](docs/project-format.md) documents every field.

## What the renderer does on its own

- Conservative long-pause trimming, short audio joins, optional steady-noise reduction, and dialogue loudness normalisation.
- Captions from local speech recognition or your own source-timed SRT, remapped through the cuts.
- Editable hook, three cards, ending, accent, text positions, warm grade, per-clip tint correction, and synthesised transition sounds.
- Original framing kept intact, blurred canvas fill for non-vertical sources, optional portrait separation for background blur.
- A 540×960 draft or 1080×1920 H.264/AAC export, plus the edit decisions, project JSON, captions, and a validation report.

Default card timing splits the edit into five even sections. Phrase-specific timing comes from `stage_starts`, which the skill fills in from the transcript. The renderer does not decide which repeated phrases are intentional, promise exact reference matching, or fetch B-roll. Those are the assistant's editorial calls, with your review.

## How the workflow runs

The [walkthrough](docs/walkthrough.md) is the real review loop: inspect the source, transcribe, cut in source time, add graphics, match colour across clips, revise with timestamps, export, keep the project. Cuts are expressed in original source time and graphics in edited output time, so a revision never loses track of where a moment came from.

## Review with notes, not paragraphs

```sh
.venv/bin/python -m reelkit review my-preview/preview.mp4
```

The draft opens in your browser with a waveform and its captions. Click a moment or drag a range, type what is wrong, press Enter. Notes save next to the render as `preview.review.json`, with the words you were hearing. Paste the "Work through my review notes" prompt from [prompts/revisions.md](prompts/revisions.md) and the assistant fixes each note, writes a one-line reply under it and marks it done; the page refreshes by itself. `python -m reelkit review FOLDER` lists every render under a folder with its open-note count, and `--print` gives the notes as text. Nothing is uploaded.

## The rules behind the edits

[docs/editing-rules.md](docs/editing-rules.md) is the short list the skill applies before a cut and before a delivery: first word by frame 6, something on screen every 1.5 to 2 s, captions one to three words landing two frames early and never on the face, one type family in two weights, keep the camera colour, music 10 dB under the voice, preview before master, deliver the cut list with the render. Each rule came from a draft that was sent back. Copy it, cross out what is not you, and the skill follows yours.

## Check the edit before you post

```sh
.venv/bin/python -m reelkit check my-preview/preview.mp4
```

Prints PASS or FAIL for the faults a reviewer keeps catching: a pause left in the cut (over 0.5 s), a frozen picture, loudness off target (integrated −16 LUFS, true peak under −1 dBTP), a phrase said twice across a cut (a retake that survived), and loud stretches with no caption (speech the captions missed, or music). It picks up `captions.srt` and `edit-decisions.json` beside the render on its own; `--captions`, `--edl`, `--max-pause`, `--target-lufs` and `--json` adjust it. The skill runs it on every draft before handing the video over. It needs only the bundled FFmpeg.

## Pink B-roll Reel skill

Use [pink-broll-reel](.agents/skills/pink-broll-reel/SKILL.md) for the approved three-shot lifestyle montage: fixed pink lettering, reference audio and a 12.6-second ending. It provides 540×960 previews and 1080×1920 masters, explicit source/output timing and configurable crops. See the [layout diagram](assets/previews/pink-broll-reel-layout.png).

```text
Use the pink-broll-reel skill with these three portrait clips, in order.
Sources: [OPENING CLIP], [SECOND CLIP], [CLOSING CLIP]
Local assets: [FOLDER WITH title.png AND audio.m4a]
```

The public skill includes settings and a standalone renderer. Exact lettering, reference audio and personal footage stay local. It does not change the three talking-head templates below.

## For developers

```sh
python3 bootstrap.py --check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m reelkit demo --template all
```

On Windows use `.venv\Scripts\python.exe`. `python3 bootstrap.py --lite` skips the speech and portrait dependencies. Code is in `reelkit/`, styles in `templates/`, renders go to `.local/` which Git ignores. Python 3.10+ required, 3.12+ recommended. SDR/Rec.709 input, English and Latin-script typography.

Version 0.2.0 is a tested starter, not a general timeline editor. [Test evidence](release/TEST-REPORT.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## License and credits

Original code, docs, icons, and demo artwork are MIT licensed. Inter Tight, Instrument Serif and Playfair Display keep their SIL Open Font Licenses. Dependencies and downloaded models keep their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No personal footage, proprietary fonts, or other creators' reference videos are included.

This is an independent community workflow. GPT-6 Astra and Codex are OpenAI products; see [OpenAI's model documentation](https://learn.chatgpt.com/docs/models) for availability.
