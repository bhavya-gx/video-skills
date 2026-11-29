"""Map one frame timeline to a new absolute speed; never retime media implicitly."""
from __future__ import annotations

import argparse
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path


COLLECTIONS = ('captions', 'broll', 'shots', 'effects', 'cues', 'source_map')
RANGE_FIELDS = (('start_frame', 'end_frame'),
                ('output_start_frame', 'output_end_frame'))


def positive_fraction(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} must be a known positive number.')
    try:
        result = Fraction(str(value))
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f'{name} must be a known positive number.') from error
    if result <= 0:
        raise ValueError(f'{name} must be a known positive number.')
    return result


def integer(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}.')
    return value


def ceil_fraction(value):
    return -(-value.numerator // value.denominator)


def round_frame(value):
    """Nearest integer, with half-frame ties rounded forward (not banker's rounding)."""
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def retime_plan(plan, from_speed=None, to_speed='1.01'):
    """Return a copied plan with globally mapped output frames and stale-media metadata.

    Collections contain flat objects. Only output frame keys are changed; source
    descriptors, IDs and source_in/source_out values are copied verbatim. Ranges
    are half-open. SFX duration/duration_frames describe unchanged waveforms.
    """
    if not isinstance(plan, dict):
        raise ValueError('Project must be a JSON object.')
    frames = integer(plan.get('frames'), 'frames', 1)
    fps = integer(plan.get('fps'), 'fps', 1)
    current = plan.get('nominal_speed')
    if current is None and from_speed is None:
        raise ValueError('Current speed is unknown: set nominal_speed or --from-speed.')
    old = positive_fraction(current if current is not None else from_speed, 'Current speed')
    if from_speed is not None and positive_fraction(from_speed, '--from-speed') != old:
        raise ValueError('--from-speed conflicts with project nominal_speed.')
    new = positive_fraction(to_speed, 'Target speed')
    ratio = old / new
    new_frames = ceil_fraction(frames * ratio)
    result = deepcopy(plan)
    cue_anchors = {}

    def boundary(value, label, endpoint=False):
        integer(value, label)
        if value > frames or (value == frames and not endpoint):
            raise ValueError(f'{label} is outside the original timeline.')
        return new_frames if value == frames else round_frame(value * ratio)

    for name in COLLECTIONS:
        if name not in result:
            continue
        if not isinstance(result[name], list):
            raise ValueError(f'{name} must be a list of frame-anchored objects.')
        ranges = []
        for index, item in enumerate(result[name]):
            label = f'{name}[{index}]'
            if not isinstance(item, dict):
                raise ValueError(f'{label} must be an object.')
            anchored = False
            item_ranges = []
            for start_key, end_key in RANGE_FIELDS:
                if start_key not in item and end_key not in item:
                    continue
                anchored = True
                if start_key not in item or end_key not in item:
                    raise ValueError(f'{label} needs both {start_key} and {end_key}.')
                start, end = item[start_key], item[end_key]
                mapped_start = boundary(start, f'{label}.{start_key}')
                mapped_end = boundary(end, f'{label}.{end_key}', endpoint=True)
                if end <= start:
                    raise ValueError(f'{label} has an inverted or empty range.')
                if mapped_end <= mapped_start:
                    raise ValueError(f'{label} collapses after frame rounding.')
                item_ranges.append((start, end, mapped_start, mapped_end))
                item[start_key], item[end_key] = mapped_start, mapped_end
            if item_ranges:
                if any(span != item_ranges[0] for span in item_ranges):
                    raise ValueError(f'{label} has conflicting output range aliases.')
                ranges.append(item_ranges[0])
            if 'frame' in item:
                anchored = True
                original = item['frame']
                mapped = boundary(original, f'{label}.frame')
                if mapped >= new_frames:
                    raise ValueError(f'{label} collapses beyond the new endpoint.')
                if mapped in cue_anchors and cue_anchors[mapped] != original:
                    raise ValueError(f'{label}: distinct cue anchors collapse onto one frame.')
                cue_anchors[mapped] = original
                item['frame'] = mapped
                # Existing SFX waveforms keep their real duration and pitch.
                if 'duration_frames' in item:
                    length = integer(item['duration_frames'], f'{label}.duration_frames', 1)
                    if original + length > frames or mapped + length > new_frames:
                        raise ValueError(f'{label}: unchanged SFX duration overshoots the endpoint.')
                if 'duration' in item:
                    length = positive_fraction(item['duration'], f'{label}.duration') * fps
                    if original + length > frames or mapped + length > new_frames:
                        raise ValueError(f'{label}: unchanged SFX duration overshoots the endpoint.')
            if not anchored:
                raise ValueError(f'{label} has no supported output frame anchor.')
        ordered = sorted(ranges)
        if any(a[1] > b[0] or a[3] > b[2] for a, b in zip(ordered, ordered[1:])):
            raise ValueError(f'{name} contains overlapping ranges.')

    changed = old != new
    result['frames'] = new_frames
    result['nominal_speed'] = float(new)
    prior_retime = plan.get('retime', {})
    if not isinstance(prior_retime, dict):
        raise ValueError('retime metadata must be an object.')
    unresolved = plan.get('media_ready') is False or prior_retime.get('requires_media_regeneration') is True
    if changed or unresolved:
        result['media_ready'] = False
    if unresolved and not changed and prior_retime:
        # A no-op request cannot replace the outstanding media operation with
        # ratio 1:1: those files still need the original pending transformation.
        return result
    invalidated = [key for key in ('base', 'matte', 'audio') if key in plan]
    invalidated.extend(f'broll[{index}].clip' for index, _ in enumerate(plan.get('broll', [])))
    actions = [
        'Regenerate normalized base and aligned matte from original source anchors at the new absolute speed.',
        f'Regenerate clean voice at the new absolute speed; an existing clean voice may instead use pitch-preserving tempo {new / old}.',
        'Regenerate the mix from that clean voice and remapped cues. Do not retime an existing SFX waveform or final mix.',
    ]
    actions.extend(f'Regenerate or retime {key} from its original source anchors at the new absolute speed, even if its rounded output duration did not change.'
                   for key in invalidated if key.startswith('broll['))
    result['retime'] = {
        'from_speed': str(old), 'to_speed': str(new),
        'ratio': {'numerator': ratio.numerator, 'denominator': ratio.denominator},
        'old_frames': frames, 'new_frames': new_frames, 'fps': fps,
        'rounding': 'One global mapping; nearest/half-forward interior boundaries; ceil full endpoint.',
        'requires_media_regeneration': changed or unresolved,
        'invalidated_media': invalidated if changed or unresolved else [],
        'required_actions': actions if changed or unresolved else [],
        'source_anchors_unchanged': True,
        'sfx_waveforms_unchanged': True,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--from-speed', help='Known current absolute speed; must agree with nominal_speed.')
    parser.add_argument('--to-speed', default='1.01', help='New absolute speed (default: 1.01).')
    args = parser.parse_args()
    try:
        plan = json.loads(args.input.read_text(encoding='utf-8'))
        result = retime_plan(plan, args.from_speed, args.to_speed)
        with args.output.open('x', encoding='utf-8') as handle:
            json.dump(result, handle, indent=2, allow_nan=False)
            handle.write('\n')
        print(json.dumps(result['retime'], indent=2))
    except (ValueError, OSError, TypeError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
