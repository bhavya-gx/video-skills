"""Synthesize original cue sounds and mix them with unchanged clean 48 kHz voice."""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess

import imageio_ffmpeg
import numpy as np


RATE = 48000
DEFAULT_SEED = 12728
DURATIONS = {'round-pop': .19, 'light-pop': .16, 'low-plop': .21,
             'soft-air': .24, 'magic-gentle': 1.20, 'magic-shimmer': 1.25}
ALIASES = {'pop': 'round-pop', 'pop-soft': 'light-pop', 'pop-deep': 'low-plop',
           'swish': 'soft-air', 'magic': 'magic-gentle', 'shimmer': 'magic-shimmer'}


def sample_at_frame(frame, fps):
    if isinstance(frame, bool) or not isinstance(frame, int) or frame < 0:
        raise ValueError('Frame anchors must be nonnegative integers.')
    if isinstance(fps, bool) or not isinstance(fps, int) or fps <= 0:
        raise ValueError('fps must be a positive integer.')
    value = Fraction(frame * RATE, fps)
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def synthesize(kind, duration=None, peak_dbfs=-16.0, seed=DEFAULT_SEED):
    """Return a deterministic stereo float32 waveform, with no borrowed audio.

    Pop variants use falling sinusoidal resonances; swish uses shaped noise;
    magic uses a gentle bell cascade; shimmer adds stereo bells and echoes.
    Defaults reconstruct the saved synthesis recipes at 48 kHz; these are not
    byte-identical copies of earlier rendered assets. A custom duration can
    change the sound's character. Duration includes the complete release.
    Both boundary samples are zero.
    """
    kind = ALIASES.get(kind, kind)
    if kind not in DURATIONS:
        raise ValueError(f'Unknown sound kind {kind!r}; choose {", ".join(DURATIONS)}.')
    duration = float(DURATIONS[kind] if duration is None else duration)
    peak_dbfs = float(peak_dbfs)
    if not math.isfinite(duration) or not .02 <= duration <= 5:
        raise ValueError('Sound duration must be between 0.02 and 5 seconds, including release.')
    if not math.isfinite(peak_dbfs) or peak_dbfs > 0:
        raise ValueError('peak_dbfs must be finite and <= 0.')
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError('seed must be a nonnegative integer.')
    count = round(duration * RATE)
    t = np.arange(count, dtype=np.float64) / RATE
    rng = np.random.default_rng(seed)
    if kind in ('round-pop', 'light-pop', 'low-plop'):
        high, low, decay = {'round-pop': (620, 210, .038),
                            'light-pop': (740, 260, .028),
                            'low-plop': (400, 145, .042)}[kind]
        frequency = low + (high-low) * np.exp(-t/.024)
        phase = 2*np.pi*np.cumsum(frequency)/RATE
        envelope = (1-np.exp(-t/.003))**2 * np.exp(-t/decay)
        mono = (np.sin(phase) + .15*np.sin(2.08*phase) + .035*np.sin(3.1*phase)) * envelope
        release = min(count, round(.015*RATE))
        mono[-release:] *= np.linspace(1, 0, release)
        mono -= np.mean(mono)
        mono[:96] *= np.linspace(0, 1, 96)
        mono[-192:] *= np.linspace(1, 0, 192)
        sound = np.column_stack((mono, mono))
    elif kind == 'soft-air':
        frequencies = np.fft.rfftfreq(count, 1/RATE)
        band = np.exp(-.5*((frequencies-1800)/1000)**2)
        band *= 1-np.exp(-(frequencies/400)**4)
        mono = np.fft.irfft(np.fft.rfft(rng.normal(size=count))*band, n=count)
        mono *= np.sin(np.pi*np.linspace(0, 1, count))**2
        sound = np.column_stack((mono, mono))
    elif kind == 'magic-gentle':
        mono = np.zeros(count, dtype=np.float64)
        notes = ((0, 1318.51), (.08, 1760), (.16, 2093),
                 (.24, 2637), (.33, 3136), (.43, 3520))
        for offset, frequency in notes:
            local = t - offset * duration / DURATIONS['magic-gentle']
            active = local >= 0
            q = local[active]
            mono[active] += .032 * np.exp(-7*q) * (
                np.sin(2*np.pi*frequency*q) + .3*np.sin(2*np.pi*frequency*2.01*q))
        release = min(count, round(.05*RATE))
        mono[-release:] *= np.linspace(1, 0, release)
        sound = np.column_stack((mono, mono))
    else:
        sound = np.zeros((count, 2), dtype=np.float64)
        scale = duration / DURATIONS['magic-shimmer']
        notes = ((0, 1567.98), (.07, 2093), (.14, 2637),
                 (.22, 3135.96), (.31, 4186), (.43, 5274))
        for index, (offset, frequency) in enumerate(notes):
            position = int(offset*scale*RATE)
            length = min(count-position, int(.82*scale*RATE))
            local = np.arange(length)/RATE
            envelope = (1-np.exp(-local/.0018)) * np.exp(-local/((.18+index*.028)*scale))
            bell = (np.sin(2*np.pi*frequency*local) + .25*np.sin(2*np.pi*frequency*2.004*local)
                    + .08*np.sin(2*np.pi*frequency*3.01*local)) * envelope
            pan = .3 + .4*(index % 2)
            gain = .075 if index < 4 else .05
            sound[position:position+length] += (bell*gain)[:, None] * np.sqrt([1-pan, pan])
        for seconds, gain in ((.070, .16), (.140, .08)):
            delay = int(seconds*scale*RATE)
            if delay < count:
                sound[delay:] += sound[:-delay].copy() * gain
        release = min(count, int(.04*RATE))
        sound[-release:] *= np.linspace(1, 0, release)[:, None]
    # Each recipe completes its release inside the event, never at a picture cut.
    sound[0] = sound[-1] = 0
    peak = float(np.max(np.abs(sound)))
    if peak == 0:
        raise ValueError('Synthesized event is silent.')
    return (sound * (10 ** (peak_dbfs/20) / peak)).astype(np.float32)


def read_voice(path):
    """Decode mono/stereo 48 kHz audio without gain, tempo or rate changes."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    probe = subprocess.run([ffmpeg, '-hide_banner', '-i', str(path)],
                           capture_output=True, text=True)
    match = re.search(r'Stream[^\n]*Audio:[^\n]*? (\d+) Hz, (mono|stereo)(?:[,\s])', probe.stderr)
    if not match or int(match[1]) != RATE:
        raise ValueError('Voice must contain a readable mono/stereo 48000 Hz audio stream.')
    channels = 1 if match[2] == 'mono' else 2
    decoded = subprocess.run([ffmpeg, '-v', 'error', '-xerror', '-i', str(path),
                              '-map', '0:a:0', '-c:a', 'pcm_f32le', '-f', 'f32le', '-'],
                             capture_output=True)
    if decoded.returncode or decoded.stderr.strip():
        raise ValueError('Voice decode failed: ' + decoded.stderr.decode(errors='replace')[-1000:])
    values = np.frombuffer(decoded.stdout, dtype='<f4')
    if not values.size or values.size % channels:
        raise ValueError('Voice decoded to an empty or incomplete audio frame.')
    voice = values.reshape(-1, channels)
    return np.repeat(voice, 2, axis=1) if channels == 1 else voice.copy()


def mix_voice(voice, events, frames, fps=30):
    """Return (fx, mix, event_manifest, assets), without altering any voice sample.

    A shorter voice is padded with silence. Longer voice, event overshoot and
    clipping are errors. Event time is an absolute frame anchor; duration is in
    real seconds and no tempo operation is performed on voice or SFX.
    """
    if isinstance(frames, bool) or not isinstance(frames, int) or frames < 1:
        raise ValueError('frames must be a positive integer.')
    count = sample_at_frame(frames, fps)
    if count < 1:
        raise ValueError('Timeline collapses below one audio sample.')
    voice = np.asarray(voice, dtype=np.float32)
    if voice.ndim == 1:
        voice = np.repeat(voice[:, None], 2, axis=1)
    if voice.ndim != 2 or voice.shape[1] != 2 or not len(voice):
        raise ValueError('Voice must be a nonempty mono vector or stereo array.')
    if not np.isfinite(voice).all() or np.max(np.abs(voice)) > 1:
        raise ValueError('Voice contains nonfinite samples or clipping; it will not be normalized.')
    if len(voice) > count:
        raise ValueError('Voice overshoots the picture endpoint; no samples were truncated.')
    if not isinstance(events, list):
        raise ValueError('Events must be a JSON array (or an object with an effects/events array).')
    clean = np.zeros((count, 2), dtype=np.float32)
    clean[:len(voice)] = voice
    fx = np.zeros((count, 2), dtype=np.float64)
    manifest, assets = [], []
    for index, event in enumerate(events):
        if not isinstance(event, dict) or not {'frame', 'kind', 'peak_dbfs'} <= event.keys():
            raise ValueError(f'Event {index} requires frame, kind and peak_dbfs.')
        frame = event['frame']
        start = sample_at_frame(frame, fps)
        if frame >= frames:
            raise ValueError(f'Event {index} starts outside the picture.')
        kind = ALIASES.get(event['kind'], event['kind'])
        sound = synthesize(kind, event.get('duration'), event['peak_dbfs'], event.get('seed', DEFAULT_SEED))
        end = start + len(sound)
        if end > count:
            raise ValueError(f'Event {index} overshoots the picture; choose an earlier cue or a shorter complete sound.')
        fx[start:end] += sound
        asset_name = f'{index:03d}-{kind}.wav'
        assets.append((asset_name, sound))
        manifest.append({**event, 'kind': kind, 'frame': frame, 'start_sample': start,
                         'end_sample': end, 'duration': len(sound)/RATE,
                         'seed': event.get('seed', DEFAULT_SEED), 'asset': f'assets/{asset_name}',
                         'actual_peak_dbfs': 20 * math.log10(float(np.max(np.abs(sound))))})
    mixed = clean.astype(np.float64) + fx
    if np.max(np.abs(fx)) > 1 or np.max(np.abs(mixed)) > 1:
        raise ValueError('Sound effects or voice+FX would clip; reduce cue peak_dbfs. Voice was not normalized.')
    return fx.astype(np.float32), mixed.astype(np.float32), manifest, assets


def write_wav(path, audio):
    """Write stereo 48 kHz IEEE float WAV, retaining unmodified decoded voice samples."""
    audio = np.asarray(audio, dtype='<f4')
    if audio.ndim != 2 or audio.shape[1] != 2:
        raise ValueError('WAV audio must be stereo.')
    data = audio.tobytes()
    fmt = struct.pack('<HHIIHH', 3, 2, RATE, RATE*8, 8, 32)
    body = (b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'fact' + struct.pack('<II', 4, len(audio))
            + b'data' + struct.pack('<I', len(data)) + data)
    with Path(path).open('xb') as handle:
        handle.write(b'RIFF' + struct.pack('<I', len(body)+4) + b'WAVE' + body)


def render_sound(voice_path, events, frames, output, fps=30):
    output, voice_path = Path(output), Path(voice_path)
    if output.exists():
        raise ValueError('Output directory already exists; choose a new directory.')
    voice = read_voice(voice_path)
    fx, mixed, cues, assets = mix_voice(voice, events, frames, fps)
    output.mkdir(parents=True, exist_ok=False)
    (output/'assets').mkdir()
    for name, samples in assets:
        write_wav(output/'assets'/name, samples)
    write_wav(output/'fx.wav', fx)
    write_wav(output/'mix.wav', mixed)
    manifest = {'sample_rate': RATE, 'channels': 2, 'encoding': 'IEEE float32 WAV',
                'fps': fps, 'frames': frames, 'samples': len(mixed),
                'duration': len(mixed)/RATE, 'voice_samples': len(voice),
                'voice': str(voice_path.resolve()),
                'voice_sha256': hashlib.sha256(voice_path.read_bytes()).hexdigest(),
                'voice_gain': 1, 'tempo_changed': False, 'voice_padded_samples': len(mixed)-len(voice),
                'fx_peak': float(np.max(np.abs(fx))), 'mix_peak': float(np.max(np.abs(mixed))),
                'events': cues,
                'outputs': {'fx': 'fx.wav', 'mix': 'mix.wav'}}
    with (output/'cues.json').open('x', encoding='utf-8') as handle:
        json.dump(manifest, handle, indent=2, allow_nan=False)
        handle.write('\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--voice', required=True, type=Path, help='Clean mono/stereo 48 kHz voice, preferably WAV.')
    parser.add_argument('--events', required=True, type=Path,
                        help='JSON array: frame, kind, peak_dbfs; optional duration/seed. Kinds: ' + ', '.join(DURATIONS))
    parser.add_argument('--frames', required=True, type=int)
    parser.add_argument('--fps', default=30, type=int)
    parser.add_argument('--output', required=True, type=Path, help='New directory for fx.wav, mix.wav, assets/ and cues.json.')
    args = parser.parse_args()
    try:
        events = json.loads(args.events.read_text(encoding='utf-8'))
        if isinstance(events, dict):
            events = events.get('events', events.get('effects'))
        report = render_sound(args.voice, events, args.frames, args.output, args.fps)
        print(json.dumps({'output': str(args.output), 'duration': report['duration'],
                          'events': len(report['events']), 'mix_peak': report['mix_peak']}, indent=2))
    except (ValueError, OSError, TypeError, OverflowError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
