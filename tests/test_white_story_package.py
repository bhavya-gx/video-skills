"""Packaging invariants for the optional portrait preset."""
from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WhiteStoryPackageTests(unittest.TestCase):
    def test_public_skill_mirrors_match_and_have_no_private_reference(self):
        codex = ROOT / '.agents/skills/white-story-reel'
        claude = ROOT / '.claude/skills/white-story-reel'
        expected = {
            'SKILL.md', 'agents/openai.yaml', 'assets/style.json',
            'references/project-format.md', 'references/audio-and-timing.md',
            'scripts/render.py', 'scripts/sound.py', 'scripts/timing.py',
        }
        for folder in (codex, claude):
            files = {p.relative_to(folder).as_posix() for p in folder.rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts}
            self.assertEqual(files, expected)
        for name in expected:
            with self.subTest(file=name):
                self.assertEqual((codex / name).read_bytes(), (claude / name).read_bytes())
        style = json.loads((codex / 'assets/style.json').read_text(encoding='utf-8'))
        self.assertEqual(style['nominal_speech_speed'], 1.01)
        self.assertEqual(style['typography']['colour'], '#FFFFFF')
        self.assertEqual(style['typography']['motion'], 'static')
        self.assertIn('$white-story-reel', (ROOT / 'prompts/white-story-reel.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
