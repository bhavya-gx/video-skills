"""Behavioral checks for absolute-speed plans and original frame-anchored audio."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / '.agents/skills/white-story-reel'
if not SKILL.exists():  # Allows the same tests to run against a staged skill package.
    SKILL = ROOT / 'skill'


def load_script(name):
    spec = importlib.util.spec_from_file_location('white_story_' + name, SKILL/'scripts'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


timing = load_script('timing')
sound = load_script('sound')


class TimingTests(unittest.TestCase):
    def plan(self):
        return {
            'fps': 30, 'frames': 1502, 'nominal_speed': 1.02,
            'base': 'old-base.mp4', 'matte': 'old-matte.mp4', 'audio': 'old-mix.wav',
            'media_ready': True,
            'captions': [{'id': 'closing-word', 'start_frame': 1501, 'end_frame': 1502,
                          'text': 'complete'}],
            'broll': [{'id': 'shot-1', 'clip': 'old-shot-1.mp4', 'start_frame': 10, 'end_frame': 100},
                      {'id': 'last-shot', 'clip': 'old-last-shot.mp4', 'start_frame': 1490, 'end_frame': 1502}],
            'effects': [{'id': 'pop', 'frame': 300, 'kind': 'pop', 'duration': .16}],
            'source_map': [{'id': 'source-a', 'start_frame': 0, 'end_frame': 1502,
                            'source_in': 4.5, 'source_out': 55.568,
                            'source_range': {'start_frame': 135, 'end_frame': 1667}}],
        }

    def test_absolute_speed_complete_endpoint_and_source_anchors(self):
        plan = self.plan()
        original = deepcopy(plan)
        revised = timing.retime_plan(plan, '1.02', '1.01')
        self.assertEqual(plan, original)
        self.assertEqual(revised['frames'], 1517)
        self.assertEqual(revised['nominal_speed'], 1.01)
        self.assertEqual(revised['captions'][0]['start_frame'], 1516)
        self.assertEqual(revised['captions'][0]['end_frame'], 1517)
        self.assertEqual(revised['broll'][-1]['end_frame'], 1517)
        self.assertEqual(revised['source_map'][0]['end_frame'], 1517)
        self.assertEqual(revised['effects'][0]['frame'], 303)
        self.assertEqual(revised['effects'][0]['duration'], .16)
        for key in ('source_in', 'source_out', 'source_range', 'id'):
            self.assertEqual(revised['source_map'][0][key], original['source_map'][0][key])
        self.assertFalse(revised['media_ready'])
        self.assertTrue(revised['retime']['requires_media_regeneration'])
        self.assertEqual(revised['retime']['invalidated_media'],
                         ['base', 'matte', 'audio', 'broll[0].clip', 'broll[1].clip'])
        self.assertEqual(revised['retime']['ratio'], {'numerator': 102, 'denominator': 101})
        # Asking for 1.01 again is absolute: no extra 1.01 multiplication.
        same = timing.retime_plan(revised, to_speed='1.01')
        self.assertEqual(same['frames'], 1517)
        self.assertEqual(same['captions'], revised['captions'])
        self.assertFalse(same['media_ready'])
        self.assertTrue(same['retime']['requires_media_regeneration'])
        self.assertEqual(same['retime'], revised['retime'])
        self.assertEqual(same['retime']['ratio'], {'numerator': 102, 'denominator': 101})

    def test_broll_invalidated_even_when_faster_speed_keeps_rounded_spans(self):
        plan = {'fps': 30, 'frames': 30, 'nominal_speed': 1.02,
                'broll': [{'clip': 'first.mp4', 'start_frame': 1, 'end_frame': 2},
                          {'clip': 'second.mp4', 'start_frame': 10, 'end_frame': 11}]}
        revised = timing.retime_plan(plan, to_speed=1.03)
        self.assertEqual(revised['broll'], plan['broll'])
        self.assertEqual(revised['retime']['invalidated_media'], ['broll[0].clip', 'broll[1].clip'])
        self.assertFalse(revised['media_ready'])
        for target in revised['retime']['invalidated_media']:
            self.assertTrue(any(target in action for action in revised['retime']['required_actions']))

    def test_noop_retains_entire_pending_operation(self):
        pending = timing.retime_plan(self.plan())
        pending['retime']['pending_job_id'] = 'keep-this-source-operation'
        original = deepcopy(pending)
        repeated = timing.retime_plan(pending, from_speed='1.01', to_speed='1.01')
        self.assertEqual(repeated, original)
        self.assertEqual(pending, original)

    def test_one_mapping_does_not_accumulate_segment_rounding(self):
        plan = {'fps': 30, 'frames': 1000, 'nominal_speed': 1.02,
                'shots': [{'start_frame': i, 'end_frame': i+10} for i in range(0, 1000, 10)]}
        revised = timing.retime_plan(plan)
        self.assertEqual(revised['frames'], 1010)
        self.assertEqual(sum(s['end_frame']-s['start_frame'] for s in revised['shots']), 1010)
        for a, b in zip(revised['shots'], revised['shots'][1:]):
            self.assertEqual(a['end_frame'], b['start_frame'])

    def test_unknown_or_conflicting_speed_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unknown'):
            timing.retime_plan({'fps': 30, 'frames': 100})
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            timing.retime_plan(self.plan(), from_speed=1)
        self.assertEqual(timing.retime_plan({'fps': 30, 'frames': 100}, 1.02)['frames'], 101)
        for speed in (0, -1, 'nan', 'inf', True):
            with self.subTest(speed=speed), self.assertRaises(ValueError):
                timing.retime_plan(self.plan(), to_speed=speed)

    def test_bad_ranges_and_collapsed_cues_rejected(self):
        for captions in ([{'start_frame': 2, 'end_frame': 2}],
                         [{'start_frame': 8, 'end_frame': 7}],
                         [{'start_frame': 0, 'end_frame': 8}, {'start_frame': 7, 'end_frame': 10}]):
            with self.subTest(captions=captions), self.assertRaises(ValueError):
                timing.retime_plan({'fps': 30, 'frames': 10, 'nominal_speed': 1, 'captions': captions})
        with self.assertRaisesRegex(ValueError, 'collapse'):
            timing.retime_plan({'fps': 30, 'frames': 100, 'nominal_speed': 1,
                                'effects': [{'frame': 3}, {'frame': 4}]}, to_speed=10)
        with self.assertRaisesRegex(ValueError, 'collapse'):
            timing.retime_plan({'fps': 30, 'frames': 100, 'nominal_speed': 1,
                                'captions': [{'start_frame': 3, 'end_frame': 4}]}, to_speed=10)

    def test_unchanged_sfx_release_cannot_run_past_new_end(self):
        with self.assertRaisesRegex(ValueError, 'overshoots'):
            timing.retime_plan({'fps': 30, 'frames': 100, 'nominal_speed': 1,
                                'effects': [{'frame': 90, 'duration': .3}]}, to_speed=2)

    def test_timing_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'input.json').write_text(json.dumps(self.plan()))
            command = [sys.executable, str(SKILL/'scripts/timing.py'), '--input', str(root/'input.json'),
                       '--output', str(root/'output.json'), '--from-speed', '1.02', '--to-speed', '1.01']
            subprocess.run(command, check=True, capture_output=True)
            first = (root/'output.json').read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual((root/'output.json').read_bytes(), first)


class SoundTests(unittest.TestCase):
    def test_canonical_durations_and_repeatable_air(self):
        expected = {'round-pop': .19, 'low-plop': .21, 'light-pop': .16,
                    'soft-air': .24, 'magic-gentle': 1.2, 'magic-shimmer': 1.25}
        for kind, duration in expected.items():
            with self.subTest(kind=kind):
                self.assertEqual(len(sound.synthesize(kind)), round(duration*48000))
        self.assertTrue(np.array_equal(sound.synthesize('soft-air'), sound.synthesize('soft-air', seed=12728)))

    def test_sounds_have_distinct_expected_identity_and_complete_releases(self):
        signals = {kind: sound.synthesize(kind, peak_dbfs=-12, seed=3) for kind in sound.DURATIONS}
        for kind, audio in signals.items():
            self.assertEqual(audio.shape, (round(sound.DURATIONS[kind]*48000), 2))
            self.assertTrue(np.isfinite(audio).all())
            self.assertTrue(np.array_equal(audio[0], [0, 0]))
            self.assertTrue(np.array_equal(audio[-1], [0, 0]))
            self.assertAlmostEqual(float(np.max(np.abs(audio))), 10**(-12/20), places=6)
        def spectral_centroid(audio):
            spectrum = np.abs(np.fft.rfft(audio[:, 0])) ** 2
            hz = np.fft.rfftfreq(len(audio), 1/48000)
            return float(np.sum(hz*spectrum)/np.sum(spectrum))
        self.assertLess(spectral_centroid(signals['low-plop']), spectral_centroid(signals['round-pop']))
        self.assertLess(spectral_centroid(signals['round-pop']), 1000)
        self.assertGreater(spectral_centroid(signals['soft-air']), 1500)
        self.assertGreater(spectral_centroid(signals['magic-gentle']), 1500)
        self.assertTrue(np.array_equal(signals['magic-gentle'][:, 0], signals['magic-gentle'][:, 1]))
        self.assertGreater(float(np.max(np.abs(signals['magic-shimmer'][:, 0]-signals['magic-shimmer'][:, 1]))), .01)
        # The first gentle magic tone is the specified 1318.51 Hz bell.
        opening = signals['magic-gentle'][:round(.075*48000), 0]
        spectrum = np.abs(np.fft.rfft(opening*np.hanning(len(opening))))
        peak = np.fft.rfftfreq(len(opening), 1/48000)[np.argmax(spectrum)]
        self.assertAlmostEqual(peak, 1318.51, delta=20)

    def test_exact_frame_anchor_no_sound_outside_events_and_unchanged_voice(self):
        voice = np.full((96000, 2), .05, dtype=np.float32)
        events = [{'id': 'a', 'frame': 7, 'kind': 'pop', 'peak_dbfs': -20},
                  {'id': 'b', 'frame': 21, 'kind': 'magic', 'peak_dbfs': -24}]
        fx, mixed, manifest, assets = sound.mix_voice(voice, events, frames=60)
        active = np.zeros(len(voice), dtype=bool)
        for event, (_, asset) in zip(manifest, assets):
            start, end = event['start_sample'], event['end_sample']
            self.assertEqual(start, event['frame']*1600)
            active[start:end] = True
            self.assertTrue(np.array_equal(fx[start:end], asset))
        self.assertTrue(np.array_equal(fx[~active], np.zeros_like(fx[~active])))
        self.assertTrue(np.array_equal(mixed[~active], voice[~active]))
        self.assertTrue(np.allclose(mixed.astype(float)-fx, voice, atol=1e-8))

    def test_cue_at_final_boundary_with_complete_release(self):
        voice = np.zeros((48000, 2), dtype=np.float32)
        fx, _, manifest, _ = sound.mix_voice(voice, [{'frame': 27, 'kind': 'pop',
                                                    'duration': .1, 'peak_dbfs': -12}], 30)
        self.assertEqual(manifest[0]['end_sample'], 48000)
        self.assertTrue(np.array_equal(fx[-1], [0, 0]))
        for event in ({'frame': 28, 'kind': 'pop', 'duration': .1, 'peak_dbfs': -12},
                      {'frame': 30, 'kind': 'pop', 'peak_dbfs': -12},
                      {'frame': -1, 'kind': 'pop', 'peak_dbfs': -12}):
            with self.subTest(event=event), self.assertRaises(ValueError):
                sound.mix_voice(voice, [event], 30)

    def test_voice_overshoot_clipping_and_padding(self):
        with self.assertRaisesRegex(ValueError, 'overshoots'):
            sound.mix_voice(np.zeros((48001, 2)), [], 30)
        with self.assertRaisesRegex(ValueError, 'clip'):
            sound.mix_voice(np.full((48000, 2), .9), [{'frame': 0, 'kind': 'pop', 'peak_dbfs': -1}], 30)
        with self.assertRaisesRegex(ValueError, 'clipping'):
            sound.mix_voice(np.full((48000, 2), 1.1), [], 30)
        fx, mixed, _, _ = sound.mix_voice(np.full((12000, 2), .1), [], 30)
        self.assertFalse(np.any(fx))
        self.assertFalse(np.any(mixed[12000:]))
        self.assertTrue(np.array_equal(mixed[:12000], np.full((12000, 2), .1, dtype=np.float32)))

    def test_sound_cli_float_wav_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            t = np.arange(48000)/48000
            voice = np.column_stack((.05*np.sin(2*np.pi*211*t), .04*np.sin(2*np.pi*293*t))).astype(np.float32)
            sound.write_wav(root/'voice.wav', voice)
            self.assertTrue(np.array_equal(sound.read_voice(root/'voice.wav'), voice))
            events = [{'frame': 8, 'kind': 'pop-soft', 'peak_dbfs': -20}]
            (root/'events.json').write_text(json.dumps(events))
            command = [sys.executable, str(SKILL/'scripts/sound.py'), '--voice', str(root/'voice.wav'),
                       '--events', str(root/'events.json'), '--frames', '30', '--fps', '30',
                       '--output', str(root/'render')]
            subprocess.run(command, check=True, capture_output=True)
            manifest = json.loads((root/'render/cues.json').read_text())
            mixed = sound.read_voice(root/'render/mix.wav')
            fx = sound.read_voice(root/'render/fx.wav')
            self.assertEqual(mixed.shape, (48000, 2))
            self.assertFalse(manifest['tempo_changed'])
            self.assertEqual(manifest['voice_gain'], 1)
            self.assertEqual(manifest['events'][0]['start_sample'], 8*1600)
            self.assertTrue(np.array_equal(mixed[np.all(fx == 0, axis=1)], voice[np.all(fx == 0, axis=1)]))
            first = (root/'render/mix.wav').read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual((root/'render/mix.wav').read_bytes(), first)


if __name__ == '__main__':
    unittest.main()
