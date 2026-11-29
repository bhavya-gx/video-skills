"""Synthetic media checks for White Story Reel; no personal footage or proprietary fonts."""
import copy
import errno
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image


ROOT = Path(os.environ.get('REELKIT_TEST_ROOT', Path(__file__).resolve().parents[1]))
SCRIPT = Path(os.environ.get('REELKIT_WHITE_STORY_RENDERER', ROOT / '.agents/skills/white-story-reel/scripts/render.py'))
spec = importlib.util.spec_from_file_location('white_story_render', SCRIPT)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


class WhiteStoryRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.font = ROOT / 'assets/fonts/InterTight.ttf'
        cls.n = 18
        def movie(name, pictures, fps=30, camera_tone=False):
            folder = cls.root / (name + '-frames')
            folder.mkdir()
            for i, picture in enumerate(pictures):
                picture.save(folder / f'{i:03d}.png')
            target = cls.root / f'{name}.mkv'
            command = [FFMPEG, '-v', 'error', '-framerate', str(fps), '-i', str(folder / '%03d.png')]
            if camera_tone:
                command += ['-f', 'lavfi', '-i', f'sine=frequency=997:sample_rate=48000:duration={len(pictures)/fps}',
                            '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'pcm_s16le']
            command += ['-frames:v', str(len(pictures)), '-c:v', 'ffv1', str(target)]
            subprocess.run(command, capture_output=True, check=True)
            return target
        cls.movie = staticmethod(movie)
        base = Image.new('RGB', (360, 640), (0, 0, 100))
        base.paste((110, 0, 0), (0, 0, 180, 640))
        final = base.copy()
        final.paste((0, 255, 255), (180, 0, 360, 640))
        cls.base = movie('base', [base] * 17 + [final], camera_tone=True)
        mask = Image.new('L', (180, 320), 0)
        mask.paste(255, (0, 0, 90, 320))
        cls.matte = movie('matte', [mask] * 18)
        cls.short_matte = movie('short-matte', [mask] * 17)
        cls.colored_matte = movie('colored-matte', [Image.new('RGB', (180, 320), 'red')] * 18)
        landscape = Image.new('RGB', (640, 360), (0, 200, 0))
        landscape.paste((200, 0, 0), (0, 0, 240, 360))
        landscape.paste((200, 100, 0), (440, 0, 640, 360))
        cls.clip = movie('clip', [landscape] * 4, camera_tone=True)
        cls.short_clip = movie('short-clip', [landscape] * 3)
        cls.wrong_rate = movie('wrong-rate', [landscape] * 4, fps=24)
        cls.audio = cls.root / 'mix.wav'
        cls.write_audio(cls.audio, 18 * 1600)
        cls.short_audio = cls.root / 'short.wav'
        cls.write_audio(cls.short_audio, 17 * 1600)
        cls.mono_audio = cls.root / 'mono.wav'
        cls.write_audio(cls.mono_audio, 18 * 1600, channels=1)
        cls.prototype = {
            'version': 1, 'fps': 30, 'frames': 18, 'base': str(cls.base),
            'matte': str(cls.matte), 'audio': str(cls.audio),
            # The real OFL identity is preserved and deliberately disclosed as a substitute.
            'font': {'path': str(cls.font), 'index': 0, 'allow_substitution': True},
            'broll': [
                {'id': 'cover', 'start_frame': 6, 'end_frame': 10, 'clip': str(cls.clip), 'focal_x': 0, 'layout': 'full'},
                {'id': 'stage', 'start_frame': 10, 'end_frame': 14, 'clip': str(cls.clip), 'layout': 'white-letterbox'},
            ],
            'captions': [
                {'start_frame': 0, 'end_frame': 6, 'text': 'HELLO steady', 'parts': [
                    {'text': 'HELLO', 'size': 160, 'x': 540, 'y': 450, 'anchor': 'center', 'layer': 'behind'},
                    {'text': 'steady', 'size': 68, 'x': 540, 'y': 650, 'anchor': 'center', 'layer': 'front'},
                ]},
                {'start_frame': 6, 'end_frame': 10, 'text': 'full'},
                {'start_frame': 10, 'end_frame': 14, 'text': 'stage', 'parts': [
                    {'text': 'stage', 'size': 68, 'x': 540, 'y': 950, 'anchor': 'center', 'layer': 'front'},
                ]},
                {'start_frame': 14, 'end_frame': 18, 'text': 'end'},
            ],
        }

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    @staticmethod
    def write_audio(path, samples, channels=2):
        t = np.arange(samples) / 48000
        audio = (np.sin(t * 440 * 2 * np.pi) * 5000).astype('<i2')
        with wave.open(str(path), 'wb') as handle:
            handle.setparams((channels, 2, 48000, 0, 'NONE', 'not compressed'))
            handle.writeframes(np.repeat(audio[:, None], channels, axis=1).tobytes())

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=self.root)
        self.project = Path(self.directory.name)
        self.data = copy.deepcopy(self.prototype)

    def tearDown(self):
        self.directory.cleanup()

    def load(self, width=320):
        (self.project / 'project.json').write_text(json.dumps(self.data))
        return renderer.load_project(self.project, width)

    def test_actual_occlusion_static_type_full_cover_letterbox_audio_and_final_frame(self):
        project = self.load()
        path = self.project / 'export.mp4'
        report = renderer.render(project, path, [0, 4, 6, 9, 10, 13, 14, 17])
        self.assertTrue(report['passed'])
        self.assertEqual(report['size'], [320, 568])
        self.assertEqual(report['frames'], 18)
        self.assertTrue(report['font']['substitution'])
        self.assertEqual(report['font']['family'], 'Inter Tight')
        images = {i: np.asarray(Image.open(self.project / f'review/white-story-320-{i:06d}.png')) for i in [0, 4, 6, 9, 10, 13, 14, 17]}
        np.testing.assert_array_equal(images[0], images[4])  # Static cue on static camera frames.
        large = project['captions'][0]['rendered'][0]
        small = project['captions'][0]['rendered'][1]
        self.assertGreater(large['sprite'].height, small['sprite'].height * 1.7)
        for part in (large, small):
            pixels = np.asarray(part['sprite'])
            self.assertTrue(np.all(pixels[pixels[:, :, 3] > 0, :3] == 255))
        y0, y1 = large['y'], large['y'] + large['sprite'].height
        self.assertEqual(np.count_nonzero(np.all(images[0][y0:y1, :159] > 230, axis=2)), 0)
        self.assertGreater(np.count_nonzero(np.all(images[0][y0:y1, 162:] > 230, axis=2)), 100)
        self.assertGreater(np.count_nonzero(np.all(images[0][small['y']:small['y'] + small['sprite'].height, :159] > 230, axis=2)), 10)
        for index in [6, 9]:
            for y, x in [(0, 0), (567, 319), (567, 0)]:
                np.testing.assert_allclose(images[index][y, x], [200, 0, 0], atol=4)
        for index in [10, 13]:
            self.assertTrue(np.all(images[index][0] == 255))
            self.assertTrue(np.all(images[index][-1] == 255))
            self.assertLess(images[index][280, 20, 1], 5)  # Left of entire horizontal source retained.
            self.assertGreater(images[index][280, 300, 1], 80)  # Right edge also retained.
        np.testing.assert_allclose(images[17][-1, -1], [0, 255, 255], atol=3)
        raw_video = subprocess.check_output([FFMPEG, '-v', 'error', '-i', str(path), '-map', '0:v:0',
                                             '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
        decoded = np.frombuffer(raw_video, np.uint8).reshape(-1, 568, 320, 3)
        self.assertEqual(len(decoded), 18)
        self.assertEqual(np.count_nonzero(np.all(decoded[0][y0:y1, :159] > 230, axis=2)), 0)
        self.assertGreater(np.count_nonzero(np.all(decoded[0][y0:y1, 162:] > 230, axis=2)), 100)
        self.assertLess(np.mean(np.abs(decoded[0].astype(float) - decoded[4])), 1.0)
        np.testing.assert_allclose(decoded[-1][-5, -5], [0, 255, 255], atol=8)
        # Decode without a matrix override: actual samples must agree with their colour tags.
        np.testing.assert_allclose(decoded[6][5, 5], [200, 0, 0], atol=8)
        self.assertTrue(np.all(decoded[10][5, 5] > 245))
        raw = subprocess.check_output([FFMPEG, '-v', 'error', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'])
        sound = np.frombuffer(raw, '<f4')
        frequencies = np.fft.rfftfreq(len(sound), 1 / 48000)
        spectrum = np.abs(np.fft.rfft(sound))
        at = lambda hz: spectrum[np.abs(frequencies-hz).argmin()]
        self.assertGreater(at(440), at(997) * 100)  # No B-roll/base camera tone mixed in.
        checksum = renderer.sha256(path)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            renderer.render(project, path)
        self.assertEqual(renderer.sha256(path), checksum)

    def test_parts_exact_partition_sizes_layers_and_timing_are_enforced(self):
        changes = [
            (lambda d: d['captions'][0]['parts'][1].update(text='HELLO steady'), 'partition'),
            (lambda d: d['captions'][0]['parts'].reverse(), 'partition'),
            (lambda d: d['captions'][0]['parts'][0].update(size=100), '68 or 160'),
            (lambda d: d['captions'][0]['parts'][0].update(layer='front'), 'behind'),
            (lambda d: d['captions'][0]['parts'][0].update(color='#FF0000'), 'Unsupported'),
            (lambda d: d['captions'][0].update(end_frame=7), 'overlaps B-roll'),
            (lambda d: d['captions'][1].update(start_frame=5), 'overlap'),
            (lambda d: d['captions'][0].update(start_frame=True), 'integer'),
            (lambda d: d['captions'][-1].update(end_frame=19), 'interval'),
        ]
        for change, message in changes:
            with self.subTest(message=message):
                self.data = copy.deepcopy(self.prototype)
                change(self.data)
                with self.assertRaisesRegex(ValueError, message):
                    self.load()

    def test_font_is_local_explicit_and_real_identity_reported(self):
        self.data['font']['allow_substitution'] = False
        with self.assertRaisesRegex(ValueError, 'Helvetica Neue Bold'):
            self.load()
        self.data['font']['path'] = 'missing-font.ttf'
        with self.assertRaisesRegex(ValueError, 'Missing licensed local font'):
            self.load()
        self.data['font'] = copy.deepcopy(self.prototype['font'])
        self.data['font']['index'] = 999
        with self.assertRaisesRegex(ValueError, 'Cannot load supplied font'):
            self.load()

    def test_invalidated_media_cannot_render_after_timeline_only_retime(self):
        for change in [{'media_ready': False}, {'retime': {'requires_media_regeneration': True}}]:
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.prototype)
                self.data.update(change)
                with self.assertRaisesRegex(ValueError, 'regenerate aligned media'):
                    self.load()

    def test_missing_short_and_colored_mattes_fail_before_export(self):
        for value, message in [(None, 'requires'), (str(self.short_matte), 'decoded 17 frames'),
                               (str(self.colored_matte), 'grayscale')]:
            with self.subTest(value=value):
                self.data['matte'] = value
                with self.assertRaisesRegex(ValueError, message):
                    self.load()
                self.assertFalse((self.project / 'export.mp4').exists())

    def test_short_audio_wrong_channels_short_broll_and_rate_fail(self):
        for path, message in [(self.short_audio, 'audio samples'), (self.mono_audio, '48 kHz stereo')]:
            with self.subTest(path=path):
                self.data['audio'] = str(path)
                with self.assertRaisesRegex(ValueError, message):
                    self.load()
        self.data['audio'] = str(self.audio)
        for path, message in [(self.short_clip, 'decoded 3 frames'), (self.wrong_rate, '30 fps')]:
            with self.subTest(path=path):
                self.data['broll'][0]['clip'] = str(path)
                with self.assertRaisesRegex(ValueError, message):
                    self.load()

    def test_broll_overlap_layout_and_no_large_overlay(self):
        self.data['broll'][1]['start_frame'] = 9
        with self.assertRaisesRegex(ValueError, 'B-roll intervals overlap'):
            self.load()
        self.data = copy.deepcopy(self.prototype)
        self.data['broll'][0]['layout'] = 'floating-card'
        with self.assertRaisesRegex(ValueError, 'layout'):
            self.load()
        self.data = copy.deepcopy(self.prototype)
        self.data['captions'][0]['parts'][0]['size'] = 68
        self.data['captions'][0]['end_frame'] = 7
        with self.assertRaisesRegex(ValueError, 'B-roll captions must be small/front'):
            self.load()

    def test_overflow_rejected_and_default_bottom_and_ink_leading(self):
        self.data['captions'][0]['parts'][0]['x'] = 0
        with self.assertRaisesRegex(ValueError, 'outside the canvas'):
            self.load()
        self.data = copy.deepcopy(self.prototype)
        self.data['captions'][0]['parts'][0]['max_width'] = 10
        with self.assertRaisesRegex(ValueError, 'Word does not fit'):
            self.load()
        self.data = copy.deepcopy(self.prototype)
        compiled = renderer.compile_captions([{'start_frame': 0, 'end_frame': 2, 'text': 'HELLO\nHELLO'}], 1080, 1920, self.font, 0)
        part = compiled[0]['rendered'][0]
        self.assertEqual(part['y'] + part['sprite'].height, 595)
        alpha = np.asarray(part['sprite'])[:, :, 3]
        occupied = np.any(alpha > 0, axis=1)
        interior = np.flatnonzero(~occupied[occupied.argmax():len(occupied)-occupied[::-1].argmax()])
        self.assertEqual(len(interior), 2)

    def test_check_is_read_only_and_stills_only_does_not_encode(self):
        self.load()
        before = sorted(self.project.rglob('*'))
        command = [sys.executable, str(SCRIPT), '--project', str(self.project), '--width', '320', '--check']
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, sorted(self.project.rglob('*')))
        result = subprocess.run(command[:-1] + ['--stills-only', '--still-frames', '0', '17'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list((self.project / 'review').glob('*.png'))), 2)
        self.assertFalse(list(self.project.glob('*.mp4')))
        repeated = subprocess.run(command[:-1] + ['--stills-only', '--still-frames', '0'], capture_output=True, text=True)
        self.assertNotEqual(repeated.returncode, 0)
        self.assertIn('already exists', repeated.stderr)

    def test_failed_candidate_is_not_promoted_and_racing_output_is_preserved(self):
        project = self.load()
        output = self.project / 'export.mp4'
        with mock.patch.object(renderer, 'probe_video', side_effect=ValueError('synthetic decode failure')):
            with self.assertRaisesRegex(ValueError, 'synthetic decode failure'):
                renderer.render(project, output)
        self.assertFalse(output.exists())
        self.assertFalse(list(self.project.glob('.*.candidate.mp4')))
        original_probe = renderer.probe_video
        def create_racing_output(*args, **kwargs):
            result = original_probe(*args, **kwargs)
            output.write_bytes(b'another export appeared')
            return result
        with mock.patch.object(renderer, 'probe_video', side_effect=create_racing_output):
            with self.assertRaises(FileExistsError):
                renderer.render(project, output)
        self.assertEqual(output.read_bytes(), b'another export appeared')
        self.assertFalse(output.with_suffix('.validation.json').exists())
        self.assertEqual(len(list(self.project.glob('.*.candidate.mp4'))), 1)

    def test_utf8_probe_handles_unicode_paths_under_windows_locale(self):
        path = self.project / '\U0001f4c1-base.mkv'
        shutil.copyfile(self.base, path)
        original_run = subprocess.run
        with mock.patch('locale.getencoding', return_value='cp1252'), \
                mock.patch.object(renderer.subprocess, 'run', wraps=original_run) as run:
            result = renderer.probe_video(path, self.n, portrait=True)
        self.assertEqual(result['frames'], self.n)
        self.assertEqual(run.call_args.kwargs['encoding'], 'utf-8')
        self.assertEqual(run.call_args.kwargs['errors'], 'replace')

    def test_unsupported_hard_links_use_exclusive_copy_and_preserve_existing_file(self):
        source, destination = self.project / 'candidate.bin', self.project / 'copy.bin'
        source.write_bytes(b'complete validated contents')
        unsupported = OSError(errno.ENOSYS, 'hard links unavailable')
        with mock.patch.object(renderer.os, 'link', side_effect=unsupported):
            renderer.promote_exclusive(source, destination)
            self.assertEqual(source.read_bytes(), destination.read_bytes())
            destination.write_bytes(b'existing output')
            with self.assertRaises(FileExistsError):
                renderer.promote_exclusive(source, destination)
        self.assertEqual(destination.read_bytes(), b'existing output')
        destination.unlink()
        def racing_link(*args):
            destination.write_bytes(b'appeared during promotion')
            raise OSError(errno.ENOSYS, 'hard links unavailable')
        with mock.patch.object(renderer.os, 'link', side_effect=racing_link):
            with self.assertRaises(FileExistsError):
                renderer.promote_exclusive(source, destination)
        self.assertEqual(destination.read_bytes(), b'appeared during promotion')

    def test_fallback_render_succeeds_and_unexpected_failure_retains_candidate(self):
        project = self.load()
        output = self.project / 'fallback.mp4'
        with mock.patch.object(renderer.os, 'link', side_effect=OSError(errno.ENOSYS, 'no links')):
            report = renderer.render(project, output)
        self.assertTrue(report['passed'])
        self.assertEqual(renderer.sha256(output), report['sha256'])
        self.assertTrue(output.with_suffix('.validation.json').is_file())
        self.assertFalse(list(self.project.glob('.*.candidate.mp4')))
        failed = self.project / 'failed.mp4'
        with mock.patch.object(renderer.os, 'link', side_effect=OSError(errno.EIO, 'storage error')):
            with self.assertRaisesRegex(OSError, 'validated candidate retained'):
                renderer.render(project, failed)
        self.assertFalse(failed.exists())
        candidates = list(self.project.glob('.failed-*.candidate.mp4'))
        self.assertEqual(len(candidates), 1)
        self.assertEqual(renderer.probe_video(candidates[0], self.n)['frames'], self.n)

    def test_fallback_sidecar_failure_removes_only_partial_outputs_keeps_candidate(self):
        project = self.load()
        output = self.project / 'interrupted.mp4'
        copy_original = shutil.copyfileobj
        calls = []
        def failing_second_copy(source, destination, length):
            calls.append(destination.name)
            if len(calls) == 2:
                destination.write(b'partial sidecar')
                raise OSError(errno.ENOSPC, 'full volume')
            copy_original(source, destination, length)
        with mock.patch.object(renderer.os, 'link', side_effect=OSError(errno.ENOSYS, 'no links')), \
                mock.patch.object(renderer.shutil, 'copyfileobj', side_effect=failing_second_copy):
            with self.assertRaisesRegex(OSError, 'validated candidate retained'):
                renderer.render(project, output)
        self.assertFalse(output.exists())
        self.assertFalse(output.with_suffix('.validation.json').exists())
        self.assertEqual(len(list(self.project.glob('.interrupted-*.candidate.mp4'))), 1)


if __name__ == '__main__':
    unittest.main()
