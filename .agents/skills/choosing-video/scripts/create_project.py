"""Create an editable Choosing project without copying personal media."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

SKILL = Path(__file__).resolve().parents[1]


def create_project(output, *, sources=(), frames=None):
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Project already exists; choose a new folder.')
    if frames is not None and (type(frames) is not int or frames < 1):
        raise ValueError('frames must be a positive integer, or omitted until the edit is planned.')
    sources = [Path(p).resolve() for p in sources]
    for path in sources:
        if not path.is_file():
            raise ValueError(f'Source file does not exist: {path}')
    records = {
        'project-status.json': {'template': 'choosing-video', 'status': 'initialized',
            'render_ready': False, 'pending': ['Inspect sources', 'Choose source ranges and align speech',
                'Prepare assembly.mp4 and synchronized matte.mkv', 'Prepare final-mix.wav',
                'Fill graphics.json and prepare selected card media', 'Review and validate an export']},
        'sources.json': {'sources': [{'id': f'SRC-{i:03d}', 'path': str(p),
            'inspection_status': 'pending'} for i, p in enumerate(sources, 1)]},
        'edit-plan.json': {'fps': 30, 'frames': frames, 'duration': frames / 30 if frames else None,
            'source_ranges': []},
        'graphics.json': {'captions': [], 'big': [], 'mask_intervals': []},
        'broll-manifest.json': {'fps': 30, 'assets': []},
        'requests.json': {'reference_version': None, 'items': []},
    }
    output.mkdir(parents=True)
    for name, value in records.items():
        (output / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    for source, destination in [('style.json', 'style-settings.json'),
                                ('card-layouts.json', 'card-layouts.json'),
                                ('project-example.json', 'example-only.json')]:
        shutil.copy2(SKILL / 'assets' / source, output / destination)
    (output / 'START-HERE.md').write_text(
        '# Choosing project\n\n'
        'Use the choosing-video skill with this folder. This is an initialized plan, not a rendered edit.\n\n'
        'Inspect sources and set edit-plan.json frames/duration from the real edited timeline. '
        'Prepare assembly.mp4, matte.mkv, final-mix.wav and any cards locally. '
        'Fill graphics.json using actual word timings; example-only.json is documentation, '
        'not dialogue or timing to reuse. Keep source ranges separate from output frames.\n\n'
        'The saved style uses white Playfair headings behind the subject, pale-yellow '
        'bottom captions, floating cards and original camera colours. '
        'It has its own caption shadows; do not import the vlog preset.\n\n'
        'Run the skill renderer with --project pointing here. Review before final export. '
        'Do not create or advance LATEST.json until the actual output has been verified.\n', encoding='utf-8')
    return {'project': str(output), 'template': 'choosing-video', 'render_ready': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sources', type=Path, nargs='*', default=[])
    parser.add_argument('--frames', type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(create_project(args.out, sources=args.sources, frames=args.frames), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
