"""Create source-anchored vlog project records with a selected editorial profile."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil

SKILL = Path(__file__).resolve().parents[1]


def create_project(output, *, sources=(), preset=None, profile=None, version='v1'):
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Project already exists; choose a new folder.')
    if bool(preset) == bool(profile) or (preset and preset != 'playful'):
        raise ValueError('Select exactly one: preset="playful" or a local profile file.')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', version):
        raise ValueError('Version must be a simple label, such as v1.')
    sources = [Path(p).resolve() for p in sources]
    for path in sources:
        if not path.is_file():
            raise ValueError(f'Source file does not exist: {path}')
    profile = Path(profile).resolve() if profile else SKILL / 'references/personal-vlog-preset.md'
    if not profile.is_file():
        raise ValueError('Editorial profile file does not exist.')
    source_ids = [f'SRC-{i:03d}' for i in range(1, len(sources) + 1)]
    checks = ['Complete speech at joins', 'Current-version source anchors', 'Meaningful reaction timing',
        'Face visible throughout zooms', 'Caption font, colour and position', 'One entrance sound per cue',
        'Correct date labels', 'Readable screen recordings', 'Continuous music and clear voice',
        'Pending assets disclosed', 'Full decode, geometry, duration and sync', 'Actual playback review']
    records = {
        'project-status.json': {'template': 'vlog-edit', 'status': 'initialized', 'render_ready': False,
            'version_in_preparation': version, 'creative_policy': 'follow-current-request',
            'selected_profile': preset or 'custom', 'record_only': True},
        'sources.json': {'sources': [{'id': key, 'path': str(path), 'inspection_status': 'pending',
            'date_label': None} for key, path in zip(source_ids, sources)]},
        'uncut/plan.json': {'separate_deliverable': True, 'source_order': source_ids,
            'playback_rate': 1, 'audio': 'original', 'status': 'not-rendered'},
        f'versions/{version}/timeline.json': {'record_only': True, 'fps': 30, 'frames': None,
            'duration': None, 'scenes': []},
        f'versions/{version}/requests.json': {'reference_version': None, 'items': []},
        f'versions/{version}/creative-options.json': {'policy': 'follow-current-request', 'items': []},
        f'versions/{version}/effects.json': {'events': [], 'anchor_fields':
            ['source_id', 'source_range', 'spoken_or_visible_cue', 'treatment', 'reason', 'output_frames']},
        f'versions/{version}/audio-plan.json': {'dialogue': 'natural', 'music': None,
            'source_provenance': [], 'transitions': [], 'entrance_sounds': []},
        f'versions/{version}/render-command.json': {'status': 'not-prepared', 'commands': []},
        f'versions/{version}/delivery-checklist.json': {'items':
            [{'check': check, 'status': 'pending', 'evidence': None} for check in checks]},
    }
    output.mkdir(parents=True)
    for name, value in records.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    shutil.copy2(profile, output / 'editorial-profile.md')
    if preset == 'playful':
        shutil.copy2(SKILL / 'assets/playful-style.json', output / 'style-settings.json')
    (output / 'START-HERE.md').write_text(
        '# Vlog project\n\n'
        'Use the vlog-edit skill with this folder. These files are editable project records, '
        'not an executable reelkit timeline. No video has been rendered.\n\n'
        'Read editorial-profile.md and the current request. Inspect sources, verify dates, '
        'and keep the uncut compilation separate when requested. Record complete source '
        'ranges and their output mapping. Plan effects around real words and actions; '
        'respect requests for options before additions.\n\n'
        'Prepare an actual compositor project or render commands under versions/' + version + '/. '
        'No music, meme media, sounds or proprietary fonts are supplied. Identify missing '
        'assets rather than silently substituting them. Use a continuous, ducked music bed '
        'and check every spoken join.\n\n'
        'Render and inspect a candidate. Save real validation evidence before marking '
        'checks passed or creating LATEST.json. Keep previous exports and original media.\n', encoding='utf-8')
    return {'project': str(output), 'template': 'vlog-edit', 'render_ready': False, 'version': version}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sources', type=Path, nargs='*', default=[])
    profile = parser.add_mutually_exclusive_group(required=True)
    profile.add_argument('--preset', choices=['playful'])
    profile.add_argument('--profile', type=Path)
    parser.add_argument('--version', default='v1')
    args = parser.parse_args()
    try:
        print(json.dumps(create_project(args.out, sources=args.sources, preset=args.preset,
                                       profile=args.profile, version=args.version), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
