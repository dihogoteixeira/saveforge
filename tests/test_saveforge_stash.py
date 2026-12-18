"""SaveForge: Send the originals, keep my edits (engine/saveforge.py stash_edits, used through app)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine'))
import app  # noqa: E402


class Stash(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name) / 'sessions'
        self.src = root / '20261217-191206'
        for d in ('orig', 'mod', 'lib', 'upload'):
            (self.src / d).mkdir(parents=True)
        (self.src / 'mod' / 'sdimg_SAVEDATASARC0014.edits.json').write_text('{}')
        (self.src / 'uploaded').write_text('')
        (self.src / 'send-ready').write_text('')
        self.patches = [mock.patch.object(app, 'console_dir', lambda: Path(self.tmp.name)),
                        mock.patch.dict(app.STATE, {'session': str(self.src), 'console': {'hostId': 'C0151B1E4588'}, 'localEdit': None,
                                                    'slots': [{'file': 'sdimg_SAVEDATASARC0014', 'modified': True}]}),
                        mock.patch.dict(app.JOB, {'status': 'idle'})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_a_copy_with_the_edits_and_never_sent(self):
        got = app.stash_edits()['id']
        copy = self.src.parent / got
        self.assertNotEqual(got, self.src.name)
        self.assertTrue((copy / 'mod' / 'sdimg_SAVEDATASARC0014.edits.json').is_file())
        for gone in ('uploaded', 'send-ready', 'upload'):
            self.assertFalse((copy / gone).exists(), gone)
        self.assertEqual((copy / 'stashed-from.txt').read_text(), self.src.name)
        self.assertTrue((self.src / 'uploaded').exists())     # the open download is left as it was

    def test_nothing_edited_is_refused(self):
        with mock.patch.dict(app.STATE, {'slots': [{'file': 'x', 'modified': False}]}):
            with self.assertRaises(app.Fail):
                app.stash_edits()


if __name__ == '__main__':
    unittest.main()
