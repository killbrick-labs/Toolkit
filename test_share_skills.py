import tempfile
from pathlib import Path
import unittest
from share_skills import share


class ShareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'source tree'
        self.source = self.root / 'skills/demo'
        self.source.mkdir(parents=True)
        (self.source / 'SKILL.md').write_text('hello')
        self.dest = self.root.parent / 'agents'
        self.manifest = self.root / 'manifest.txt'
        self.manifest.write_text('skills demo all core local path=skills/demo\n'
                                 'skills stats all study https://github.com/a/b path=skills/stats\n'
                                 'plugin example all core local\n')

    def check(self, apply=False, groups=('core',)):
        return dict((n, state) for state, n in share(self.root, self.root/'cache', self.dest, groups, apply))

    def test_preview_apply_repeat(self):
        self.assertEqual(self.check(), {'demo':'planned'})
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.check(True), {'demo':'linked'})
        self.assertTrue((self.dest/'demo').samefile(self.source))
        self.assertEqual(self.check(True), {'demo':'ok'})

    def test_local_only_without_cache(self):
        result=dict((n,state) for state,n in share(self.root,self.root/'absent',self.dest,
                    {'core','study'},apply=True,local_only=True))
        self.assertEqual(result,{'demo':'linked'})
        self.assertTrue((self.dest/'demo').samefile(self.source))

    def test_external(self):
        self.assertEqual(self.check(groups=('study',)), {'stats':'missing'})
        d = self.root / 'cache/a__b/skills/stats'
        d.mkdir(parents=True)
        (d/'SKILL.md').write_text('test')
        self.assertEqual(self.check(True, ('study',)), {'stats':'linked'})

    def test_linked_destination(self):
        self.dest.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'real destination'):
            self.check(True)
        self.assertFalse((self.root/'demo').exists())

    def test_custom(self):
        self.dest.mkdir()
        (self.dest/'demo').write_text('mine')
        self.assertEqual(self.check(True), {'demo':'conflict'})
        self.assertEqual((self.dest/'demo').read_text(), 'mine')

    def test_broken(self):
        self.dest.mkdir()
        (self.dest/'demo').symlink_to(self.root / 'missing')
        self.assertEqual(self.check(True), {'demo':'conflict'})

    def test_platform(self):
        from unittest.mock import patch
        self.manifest.write_text('skills demo mac-arm core local path=skills/demo')
        with patch('sys.platform', 'linux'):
            self.assertEqual(self.check(), {})
        with patch('sys.platform', 'darwin'), patch('platform.machine', return_value='arm64'):
            self.assertEqual(self.check(), {'demo':'planned'})

    def test_invalid(self):
        for row in ('skills demo', 'skills demo all core local broken', 'skills bad all core local path=../escape', 'skills ../bad all core local',
                    self.manifest.read_text()*2):
            self.manifest.write_text(row)
            with self.assertRaises(ValueError):
                self.check(True)
            self.assertFalse(self.dest.exists())
