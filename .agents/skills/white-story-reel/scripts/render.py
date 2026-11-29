"""Render a prepared White Story Reel locally, without changing its edit or audio mix.

Inputs are described by project.json. Frame intervals are half-open and use 30 fps.
The supplied subject matte is white for the person, black for the background.
No footage, fonts, segmentation model, or licensed sound is bundled here.
"""
from __future__ import annotations

import argparse
import errno
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
CANVAS = (1080, 1920)


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def number(value, label, low, high):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or not low <= value <= high):
        raise ValueError(f"{label} must be a finite number in [{low}, {high}]")
    return value


def local_file(root, value, label):
    if not isinstance(value, str) or not value.strip() or '://' in value:
        raise ValueError(f"{label} must name a local file")
    path = (root / value).resolve()
    if not path.is_file():
        raise ValueError(f"Missing {label}: {path}")
    return path


def normalized(text):
    return ' '.join(text.split())


def interval(item, frames, label):
    start = integer(item.get('start_frame'), f'{label}.start_frame')
    end = integer(item.get('end_frame'), f'{label}.end_frame', 1)
    if not start < end <= frames:
        raise ValueError(f'{label} interval must satisfy 0 <= start < end <= {frames}')
    return start, end


def disjoint(items, label):
    ordered = sorted(items, key=lambda x: x['start_frame'])
    if any(a['end_frame'] > b['start_frame'] for a, b in zip(ordered, ordered[1:])):
        raise ValueError(f'{label} intervals overlap')


def font_identity(path, index, allow_substitution):
    try:
        face = ImageFont.truetype(str(path), 68, index=index)
    except (OSError, ValueError) as exc:
        raise ValueError(f'Cannot load supplied font/index: {exc}') from exc
    family, style = face.getname()
    exact = (re.sub(r'\s+', '', family).lower() == 'helveticaneue'
             and style.lower() == 'bold')
    if not exact and not allow_substitution:
        raise ValueError('Supply licensed Helvetica Neue Bold at the correct font index; '
                         f'found {family} / {style}. A deliberate alternative requires '
                         'font.allow_substitution=true.')
    return {'family': family, 'style': style, 'index': index,
            'substitution': not exact, 'allow_substitution': allow_substitution}


def probe_video(path, expected_frames, *, portrait=False, matte=False):
    """Full decode plus timestamps: reject short, VFR, rotated, HDR or corrupt inputs."""
    filters = 'showinfo'
    if matte:
        filters = 'signalstats,metadata=mode=print:key=lavfi.signalstats.SATMAX,showinfo'
    command = [FFMPEG, '-hide_banner', '-nostdin', '-v', 'info', '-xerror',
               '-err_detect', 'explode', '-noautorotate', '-i', str(path),
               '-map', '0:v:0', '-an', '-sn', '-dn', '-vf', filters,
               '-fps_mode', 'passthrough', '-f', 'null', '-']
    result = subprocess.run(command, capture_output=True, text=True,
                            encoding='utf-8', errors='replace')
    if result.returncode:
        raise ValueError(f'Video decode failed for {path.name}: {result.stderr[-1500:]}')
    log = result.stderr
    if re.search(r'smpte2084|arib-std-b67|bt2020', log, re.I):
        raise ValueError(f'{path.name}: prepare SDR/Rec.709 media before rendering')
    rotations = re.findall(r'rotation of ([\-\d.]+) degrees', log)
    if any(abs(float(r)) % 360 > .01 for r in rotations):
        raise ValueError(f'{path.name}: bake orientation into the prepared media')
    rates = re.findall(r'config in .*?frame_rate:\s*(\d+/\d+)', log)
    if not rates or any(Fraction(r) != FPS for r in rates):
        raise ValueError(f'{path.name}: prepared video must be exactly 30 fps')
    matches = re.findall(r'\bn:\s*(\d+)\s+pts:\s*[-\d]+\s+pts_time:([-\d.e+]+).*?\bs:(\d+)x(\d+)', log)
    if len(matches) != expected_frames:
        raise ValueError(f'{path.name}: decoded {len(matches)} frames; expected {expected_frames}')
    width, height = int(matches[0][2]), int(matches[0][3])
    sample_aspects = re.findall(r'\bsar:(\d+/\d+)', log)
    if any(Fraction(r) not in (0, 1) for r in sample_aspects):
        raise ValueError(f'{path.name}: prepare square-pixel media before rendering')
    time_bases = re.findall(r'config in time_base:\s*(\d+/\d+)', log)
    # Matroska commonly quantizes 30 fps timestamps to a 1 ms time base.
    tolerance = max(.00001, max((float(Fraction(t)) for t in time_bases), default=0) / 2 + .00001)
    for i, (n, timestamp, w, h) in enumerate(matches):
        if (int(n) != i or abs(float(timestamp) - i / FPS) > tolerance
                or (int(w), int(h)) != (width, height)):
            raise ValueError(f'{path.name}: timestamps/geometry must match a zero-based 30 fps timeline')
    if portrait and abs(width / height - 9 / 16) > .002:
        raise ValueError(f'{path.name}: base and matte must be prepared 9:16 portrait media')
    if matte:
        saturation = re.findall(r'lavfi.signalstats.SATMAX=([\d.]+)', log)
        if len(saturation) != expected_frames or max(map(float, saturation)) > 2:
            raise ValueError(f'{path.name}: subject matte must be grayscale')
    return {'width': width, 'height': height, 'frames': expected_frames,
            'fps': FPS, 'duration': expected_frames / FPS, 'full_decode': True}


def probe_audio(path, frames, *, encoded=False):
    """Count decoded samples without loading the whole recording into memory."""
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen([FFMPEG, '-hide_banner', '-nostdin', '-v', 'info',
                                    '-xerror', '-err_detect', 'explode', '-i', str(path),
                                    '-map', '0:a:0', '-vn', '-c:a', 'pcm_s16le',
                                    '-f', 's16le', '-'], stdout=subprocess.PIPE, stderr=log)
        count = 0
        try:
            for block in iter(lambda: process.stdout.read(1024 * 1024), b''):
                count += len(block)
        finally:
            process.stdout.close()
        status = process.wait()
        log.seek(0)
        diagnostic = log.read().decode(errors='replace')
    if status:
        raise ValueError(f'Audio decode failed for {path.name}: {diagnostic[-1500:]}')
    input_log = diagnostic.split('Output #0', 1)[0]
    streams = re.findall(r'Stream #0:\d+[^\n]*Audio:[^\n]+', input_log)
    if not streams or not re.search(r'48000 Hz, (?:stereo|2 channels)', streams[0]):
        raise ValueError(f'{path.name}: prepared mix must be 48 kHz stereo')
    samples = count // 4
    # AAC may expose one final padded packet; never accept missing voice samples.
    aac = 'Audio: aac' in streams[0]
    tolerance = 1024 if encoded or aac else 1
    expected = frames * 1600
    if count % 4 or not expected <= samples <= expected + tolerance:
        raise ValueError(f'{path.name}: decoded {samples} audio samples; expected {expected}')
    return {'sample_rate': 48000, 'channels': 2, 'decoded_samples': samples,
            'duration': samples / 48000, 'full_decode': True}


def text_sprite(text, face, max_width, anchor, leading):
    """Tight ink bounds; explicit newlines and whitespace wrapping, never font shrinking."""
    def ink_width(s):
        box = face.getbbox(s)
        return box[2] - box[0]
    lines = []
    for paragraph in text.split('\n'):
        words = paragraph.split()
        if not words:
            raise ValueError('Empty caption lines are not supported; use 2 px ink leading')
        line = ''
        for word in words:
            if ink_width(word) > max_width:
                raise ValueError(f'Word does not fit max_width at the fixed font size: {word!r}')
            candidate = f'{line} {word}'.strip()
            if line and ink_width(candidate) > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    boxes = [face.getbbox(line) for line in lines]
    width = max(box[2] - box[0] for box in boxes)
    height = sum(box[3] - box[1] for box in boxes) + leading * (len(lines) - 1)
    if width < 1 or height < 1:
        raise ValueError('Caption must contain visible glyphs')
    sprite = Image.new('RGBA', (width, height))
    draw = ImageDraw.Draw(sprite)
    y = 0
    for line, box in zip(lines, boxes):
        w, h = box[2] - box[0], box[3] - box[1]
        x = 0 if anchor == 'left' else width - w if anchor == 'right' else (width - w) // 2
        draw.text((x - box[0], y - box[1]), line, font=face, fill=(255, 255, 255, 255))
        y += h + leading
    return sprite


def compile_captions(data, width, height, font_path, font_index):
    scale = width / CANVAS[0]
    compiled = []
    for cue in data:
        default = 'parts' not in cue
        parts = cue.get('parts', [{'text': cue['text'], 'size': 68, 'x': 540,
                                  'anchor': 'center', 'layer': 'front'}])
        rendered = []
        for part in parts:
            face = ImageFont.truetype(str(font_path), round(part['size'] * scale), index=font_index)
            sprite = text_sprite(part['text'], face, round(part.get('max_width', 920) * scale),
                                 part['anchor'], round(2 * scale))
            x = round(part['x'] * scale)
            x -= sprite.width // 2 if part['anchor'] == 'center' else sprite.width if part['anchor'] == 'right' else 0
            y = round(595 * scale) - sprite.height if default else round(part['y'] * scale)
            if x < 0 or y < 0 or x + sprite.width > width or y + sprite.height > height:
                raise ValueError(f'Caption ink falls outside the canvas: {part["text"]!r}')
            rendered.append({'sprite': sprite, 'x': x, 'y': y, 'layer': part['layer'],
                             'size': part['size'], 'text': part['text']})
        compiled.append({**cue, 'rendered': rendered})
    return compiled


def load_project(directory, width=1080):
    if width not in (320, 540, 1080):
        raise ValueError('Width must be 540 or 1080 (320 is available for synthetic tests)')
    root = Path(directory).resolve()
    data = json.loads((root / 'project.json').read_text(encoding='utf-8'))
    if data.get('media_ready') is False or data.get('retime', {}).get('requires_media_regeneration') is True:
        raise ValueError('Prepared media is invalidated by retiming; regenerate aligned media and remix audio before rendering')
    if type(data.get('version')) is not int or data['version'] != 1 or type(data.get('fps')) is not int or data['fps'] != FPS:
        raise ValueError('project.json requires version: 1 and fps: 30')
    frames = integer(data.get('frames'), 'frames', 1)
    base = local_file(root, data.get('base'), 'base')
    audio = local_file(root, data.get('audio'), 'audio')
    font = data.get('font', {})
    font_path = local_file(root, font.get('path'), 'licensed local font')
    index = integer(font.get('index', 0), 'font.index')
    allow = font.get('allow_substitution', False)
    if type(allow) is not bool:
        raise ValueError('font.allow_substitution must be boolean')
    identity = font_identity(font_path, index, allow)
    broll, captions = data.get('broll', []), data.get('captions', [])
    if not isinstance(broll, list) or not isinstance(captions, list):
        raise ValueError('broll and captions must be arrays')
    ids = set()
    for shot in broll:
        interval(shot, frames, 'B-roll')
        if not isinstance(shot.get('id'), str) or not shot['id'] or shot['id'] in ids:
            raise ValueError('B-roll requires unique nonempty IDs')
        ids.add(shot['id'])
        if shot.get('layout', 'full') not in ('full', 'white-letterbox'):
            raise ValueError('B-roll layout must be full or white-letterbox')
        number(shot.get('focal_x', .5), 'focal_x', 0, 1)
        local_file(root, shot.get('clip'), 'B-roll clip')
    disjoint(broll, 'B-roll')
    needs_matte = False
    for cue in captions:
        start, end = interval(cue, frames, 'Caption')
        if not isinstance(cue.get('text'), str) or not normalized(cue['text']):
            raise ValueError('Each caption needs nonempty text')
        if 'parts' in cue:
            parts = cue['parts']
            if not isinstance(parts, list) or not parts:
                raise ValueError('Caption parts must be a nonempty array')
            for part in parts:
                if not isinstance(part.get('text'), str) or not normalized(part['text']):
                    raise ValueError('Every caption part needs nonempty text')
                if type(part.get('size')) is not int or part['size'] not in (68, 160):
                    raise ValueError('Caption font size must be 68 or 160')
                number(part.get('x'), 'part.x', 0, 1080)
                number(part.get('y'), 'part.y (top ink)', 0, 1920)
                if part.get('anchor') not in ('center', 'left', 'right') or part.get('layer') not in ('front', 'behind'):
                    raise ValueError('Invalid caption anchor or layer')
                number(part.get('max_width', 920), 'max_width', 1, 1080)
                if set(part) - {'text', 'size', 'x', 'y', 'anchor', 'layer', 'max_width'}:
                    raise ValueError('Unsupported caption part field; colour, shadows and animations are not configurable')
                if part['size'] == 160 and part['layer'] != 'behind':
                    raise ValueError('All 160 px text must be behind the real subject matte')
                needs_matte |= part['layer'] == 'behind'
                if (part['layer'] == 'behind' or part['size'] == 160) and any(
                        start < shot['end_frame'] and shot['start_frame'] < end for shot in broll):
                    raise ValueError('B-roll captions must be small/front; a behind/large cue overlaps B-roll')
            if normalized(' '.join(part['text'] for part in parts)) != normalized(cue['text']):
                raise ValueError('Caption parts must partition the full caption exactly in reading order')
    disjoint(captions, 'Caption')
    matte = local_file(root, data['matte'], 'subject matte') if data.get('matte') else None
    if needs_matte and matte is None:
        raise ValueError('Behind-person text requires an aligned real subject matte')
    height = 2 * round(width * 16 / 9 / 2)
    compiled = compile_captions(captions, width, height, font_path, index)
    # Validate 1080 geometry too: a preview cannot conceal an overflowing master layout.
    if width != 1080:
        compile_captions(captions, 1080, 1920, font_path, index)
    base_info = probe_video(base, frames, portrait=True)
    matte_info = probe_video(matte, frames, portrait=True, matte=True) if matte else None
    if matte_info and abs(base_info['width'] / base_info['height'] - matte_info['width'] / matte_info['height']) > .002:
        raise ValueError('Matte aspect ratio must align with the base')
    prepared = []
    for shot in sorted(broll, key=lambda item: item['start_frame']):
        clip = local_file(root, shot['clip'], 'B-roll clip')
        info = probe_video(clip, shot['end_frame'] - shot['start_frame'])
        if shot.get('layout', 'full') == 'white-letterbox' and info['width'] / info['height'] <= width / height:
            raise ValueError('white-letterbox requires footage wider than the portrait canvas')
        prepared.append({**shot, 'path': clip, 'info': info})
    audio_info = probe_audio(audio, frames)
    return {'root': root, 'data': data, 'frames': frames, 'width': width, 'height': height,
            'base': base, 'audio': audio, 'matte': matte, 'captions': compiled, 'broll': prepared,
            'font': identity, 'base_info': base_info, 'matte_info': matte_info, 'audio_info': audio_info}


class Decoder:
    def __init__(self, path, width, height, filters, gray=False):
        self.width, self.height, self.gray = width, height, gray
        self.log = tempfile.TemporaryFile()
        self.process = subprocess.Popen([FFMPEG, '-nostdin', '-v', 'error', '-xerror',
                                         '-noautorotate', '-i', str(path), '-map', '0:v:0',
                                         '-an', '-sn', '-dn', '-vf', filters,
                                         '-fps_mode', 'passthrough', '-pix_fmt', 'gray' if gray else 'rgb24',
                                         '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, stderr=self.log)

    def frame(self):
        size = self.width * self.height * (1 if self.gray else 3)
        raw = self.process.stdout.read(size)
        if len(raw) != size:
            raise RuntimeError('Prepared video ended before its validated final frame')
        return Image.frombytes('L' if self.gray else 'RGB', (self.width, self.height), raw)

    def finish(self):
        extra = self.process.stdout.read(1)
        if extra:
            self.process.kill()
        self.process.stdout.close()
        status = self.process.wait()
        self.log.seek(0)
        diagnostic = self.log.read().decode(errors='replace')
        self.log.close()
        if extra or status:
            raise RuntimeError(f'Decoder frame mismatch/failure: {diagnostic[-1500:]}')

    def abort(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        if self.process.stdout:
            self.process.stdout.close()
        self.log.close()


def shot_filter(shot, width, height):
    sw, sh = shot['info']['width'], shot['info']['height']
    if shot.get('layout', 'full') == 'white-letterbox':
        h = max(1, round(sh * width / sw))
        return f'format=rgb24,scale={width}:{h}:flags=lanczos,pad={width}:{height}:0:{(height-h)//2}:color=white'
    factor = max(width / sw, height / sh)
    w, h = max(width, math.ceil(sw * factor)), max(height, math.ceil(sh * factor))
    x = max(0, min(w - width, round(w * shot.get('focal_x', .5) - width / 2)))
    return f'format=rgb24,scale={w}:{h}:flags=lanczos,crop={width}:{height}:{x}:{(h-height)//2}'


def compose(base, mask, cue):
    image = base.copy()
    if cue is None:
        return image
    behind = [part for part in cue['rendered'] if part['layer'] == 'behind']
    for part in behind:
        image.paste(part['sprite'], (part['x'], part['y']), part['sprite'])
    if behind:
        if mask is None:
            raise RuntimeError('Missing real subject matte while compositing')
        # White matte restores the original person over the lettering; gray retains soft hair edges.
        alpha = np.asarray(mask, dtype=np.float32)[..., None] / 255
        image = Image.fromarray(np.rint(np.asarray(base) * alpha + np.asarray(image) * (1-alpha)).astype(np.uint8))
    for part in cue['rendered']:
        if part['layer'] == 'front':
            image.paste(part['sprite'], (part['x'], part['y']), part['sprite'])
    return image


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def refuse_existing(paths):
    for path in paths:
        if path.exists() or path.is_symlink():
            raise ValueError(f'Output already exists; choose a new name: {path}')


def remove_owned(path, identity):
    """Remove a partial/published file only if it is still the file we created."""
    try:
        current = path.stat(follow_symlinks=False)
    except FileNotFoundError:
        return
    if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
        path.unlink()


def promote_exclusive(source, destination):
    """Publish without clobbering, including on FAT/exFAT volumes without hard links."""
    identity = source.stat()
    try:
        os.link(source, destination)
        return identity
    except OSError as exc:
        unsupported = exc.errno in {errno.EXDEV, errno.EPERM, errno.ENOSYS,
                                    errno.ENOTSUP, errno.EOPNOTSUPP}
        # Windows: invalid function, not-same-device, and not-supported.
        unsupported |= getattr(exc, 'winerror', None) in {1, 17, 50}
        if isinstance(exc, FileExistsError) or not unsupported:
            raise
    created = None
    try:
        with source.open('rb') as reader:
            # Exclusive create also guards a destination appearing after the failed link.
            with destination.open('xb') as writer:
                created = os.fstat(writer.fileno())
                shutil.copyfileobj(reader, writer, length=1024 * 1024)
                writer.flush()
                os.fsync(writer.fileno())
        return created
    except BaseException:
        if created is not None:
            remove_owned(destination, created)
        raise


def render(project, output, still_frames=(), stills_only=False):
    output = Path(output).absolute()
    if not stills_only:
        refuse_existing([output])
        if output.suffix.lower() != '.mp4':
            raise ValueError('Output must use an .mp4 filename')
    report_path = output.with_suffix('.validation.json')
    width, height, frames = project['width'], project['height'], project['frames']
    selected = set(still_frames)
    if any(type(f) is not int or not 0 <= f < frames for f in selected):
        raise ValueError('--still-frames must fall within the timeline')
    still_paths = {f: project['root'] / 'review' / f'white-story-{width}-{f:06d}.png' for f in selected}
    refuse_existing(list(still_paths.values()) + ([] if stills_only else [output, report_path]))
    output.parent.mkdir(parents=True, exist_ok=True)
    if selected:
        next(iter(still_paths.values())).parent.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    candidate = output.with_name(f'.{output.stem}-{token}.candidate.mp4')
    candidate_report = output.with_name(f'.{output.stem}-{token}.validation.json')
    readers, writer, writer_log, shot_reader = [], None, None, None
    validated, promoted = False, False
    try:
        base = Decoder(project['base'], width, height, f'scale={width}:{height}:flags=lanczos')
        readers.append(base)
        matte = None
        if project['matte']:
            matte = Decoder(project['matte'], width, height, f'scale={width}:{height}:flags=bilinear', gray=True)
            readers.append(matte)
        if not stills_only:
            writer_log = tempfile.TemporaryFile()
            writer = subprocess.Popen([FFMPEG, '-nostdin', '-v', 'error', '-n',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{height}', '-r', '30', '-i', 'pipe:0',
                '-i', str(project['audio']), '-map', '0:v:0', '-map', '1:a:0',
                # Raw Pillow frames are full-range RGB. Do not rely on platform-dependent
                # automatic RGB-to-YUV matrix selection before attaching Rec.709 metadata.
                '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '16' if width == 1080 else '18',
                '-threads', '2', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-ac', '2',
                '-frames:v', str(frames), '-t', f'{frames/30:.9f}', '-movflags', '+faststart',
                str(candidate)], stdin=subprocess.PIPE, stderr=writer_log)
        shot_by_start = {s['start_frame']: s for s in project['broll']}
        current_shot = None
        for frame in range(frames):
            original = base.frame()
            mask = matte.frame() if matte else None
            if current_shot and frame == current_shot['end_frame']:
                shot_reader.finish()
                readers.remove(shot_reader)
                current_shot, shot_reader = None, None
            if frame in shot_by_start:
                current_shot = shot_by_start[frame]
                shot_reader = Decoder(current_shot['path'], width, height, shot_filter(current_shot, width, height))
                readers.append(shot_reader)
            picture = shot_reader.frame() if shot_reader else original
            if stills_only and frame not in selected:
                continue
            cue = next((c for c in project['captions'] if c['start_frame'] <= frame < c['end_frame']), None)
            result = compose(picture, None if current_shot else mask, cue)
            if writer:
                writer.stdin.write(result.tobytes())
            if frame in selected:
                with still_paths[frame].open('xb') as handle:
                    result.save(handle, format='PNG')
        for decoder in list(readers):
            decoder.finish()
            readers.remove(decoder)
        if writer:
            writer.stdin.close()
            status = writer.wait()
            writer_log.seek(0)
            diagnostic = writer_log.read().decode(errors='replace')
            if status:
                raise RuntimeError(f'Encoder failed: {diagnostic[-1500:]}')
            video = probe_video(candidate, frames, portrait=True)
            audio = probe_audio(candidate, frames, encoded=True)
            if [video['width'], video['height']] != [width, height]:
                raise RuntimeError('Actual export dimensions differ from the requested canvas')
            validated = True
            report = {'passed': True, 'file': str(output), 'frames': frames, 'fps': 30,
                      'size': [width, height], 'duration': frames/30, 'full_decode': True,
                      'video': video, 'audio': audio, 'font': project['font'], 'sha256': sha256(candidate),
                      'caption_sizes': [68, 160], 'caption_colour': '#FFFFFF',
                      'audio_source': str(project['audio']), 'camera_audio': False,
                      'final_frame_included': frames - 1}
            output_identity = None
            try:
                candidate_report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
                output_identity = promote_exclusive(candidate, output)
                promote_exclusive(candidate_report, report_path)
            except OSError as exc:
                if output_identity is not None:
                    remove_owned(output, output_identity)
                raise OSError(exc.errno, f'Export promotion failed; validated candidate retained at '
                              f'{candidate}. {exc}') from exc
            promoted = True
            return report
        return {'passed': True, 'stills': [str(still_paths[f]) for f in sorted(selected)]}
    finally:
        for decoder in readers:
            decoder.abort()
        if writer is not None:
            if writer.poll() is None:
                writer.kill()
            writer.wait()
            if writer.stdin and not writer.stdin.closed:
                writer.stdin.close()
        if writer_log is not None:
            writer_log.close()
        if not validated or promoted:
            candidate.unlink(missing_ok=True)
            candidate_report.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--width', type=int, choices=(320, 540, 1080), default=1080)
    parser.add_argument('--check', action='store_true', help='Validate all prepared media and layout without writing files')
    parser.add_argument('--stills-only', action='store_true')
    parser.add_argument('--still-frames', type=int, nargs='+')
    args = parser.parse_args(argv)
    try:
        output = args.output or args.project / 'white-story-reel.mp4'
        if not args.stills_only:
            refuse_existing([output, output.with_suffix('.validation.json')])
        project = load_project(args.project, args.width)
        selected = args.still_frames or ([0, project['frames'] - 1] if args.stills_only else [])
        if any(not 0 <= f < project['frames'] for f in selected):
            raise ValueError('--still-frames must fall within the timeline')
        if args.check:
            print(json.dumps({'passed': True, 'frames': project['frames'], 'font': project['font']}, indent=2))
        else:
            print(json.dumps(render(project, output, selected, args.stills_only), indent=2))
        return 0
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
