"""Exercise new project creation without footage processing or external side effects."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    path = ROOT / '.agents/skills' / name / 'scripts/create_project.py'
    spec = importlib.util.spec_from_file_location(name.replace('-', '_') + '_starter', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHOOSING = load('choosing-video')
VLOG = load('vlog-edit')


class TemplateStarterTests(unittest.TestCase):
    def test_choosing_keeps_example_copy_out_of_live_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder);source = root / 'source.mov';source.write_bytes(b'not-inspected-yet')
            project = root / 'choosing'
            CHOOSING.create_project(project, sources=[source], frames=137)
            plan = json.loads((project/'edit-plan.json').read_text())
            self.assertEqual(plan['frames'],137)
            self.assertAlmostEqual(plan['duration'],137/30)
            self.assertEqual(json.loads((project/'graphics.json').read_text())['captions'],[])
            self.assertTrue((project/'example-only.json').is_file())
            self.assertEqual(json.loads((project/'sources.json').read_text())['sources'][0]['inspection_status'],'pending')
            self.assertFalse((project/'assembly.mp4').exists())
            self.assertFalse((project/'LATEST.json').exists())
            self.assertEqual(source.read_bytes(),b'not-inspected-yet')

    def test_vlog_preserves_source_order_and_does_not_claim_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            a=root/'second.mov';b=root/'first.mov'
            a.touch();b.touch()
            project=root/'vlog'
            VLOG.create_project(project,sources=[a,b],preset='playful',version='draft-2')
            inventory=json.loads((project/'sources.json').read_text())['sources']
            self.assertEqual([Path(s['path']).name for s in inventory],['second.mov','first.mov'])
            self.assertEqual(json.loads((project/'uncut/plan.json').read_text())['source_order'],[s['id'] for s in inventory])
            self.assertEqual(json.loads((project/'style-settings.json').read_text())['commentary']['shadow'],False)
            checks=json.loads((project/'versions/draft-2/delivery-checklist.json').read_text())['items']
            self.assertTrue(all(c['status']=='pending' and c['evidence'] is None for c in checks))
            self.assertFalse((project/'LATEST.json').exists())
            self.assertFalse((project/'versions/draft-2/validation.json').exists())

    def test_custom_profile_does_not_acquire_playful_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);profile=root/'profile.md';profile.write_text('Minimal monochrome style.\n')
            project=root/'custom'
            VLOG.create_project(project,profile=profile)
            self.assertEqual((project/'editorial-profile.md').read_bytes(),profile.read_bytes())
            self.assertFalse((project/'style-settings.json').exists())

    def test_rejected_input_creates_no_project_and_existing_work_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);target=root/'new'
            for action in [lambda:CHOOSING.create_project(target,frames=0),
                           lambda:CHOOSING.create_project(target,sources=[root/'missing.mov']),
                           lambda:VLOG.create_project(target,preset='playful',version='../outside'),
                           lambda:VLOG.create_project(target),
                           lambda:VLOG.create_project(target,preset='playful',profile=root/'anything.md')]:
                with self.assertRaises(ValueError):action()
                self.assertFalse(target.exists())
            target.mkdir();marker=target/'saved.txt';marker.write_text('keep me')
            for action in [lambda:CHOOSING.create_project(target),lambda:VLOG.create_project(target,preset='playful')]:
                with self.assertRaisesRegex(ValueError,'already exists'):action()
                self.assertEqual(marker.read_text(),'keep me')

    def test_changed_skill_resources_are_mirrored(self):
        for skill in ['choosing-video','vlog-edit']:
            left=ROOT/'.agents/skills'/skill;right=ROOT/'.claude/skills'/skill
            files=[p.relative_to(left) for p in left.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
            self.assertEqual(set(files),{p.relative_to(right) for p in right.rglob('*') if p.is_file() and '__pycache__' not in p.parts})
            for name in files:
                self.assertEqual((left/name).read_bytes(),(right/name).read_bytes(),str(name))


if __name__ == '__main__':
    unittest.main()
