"""SaveForge: the key-request brake (engine/saveforge.py: key_use, KEY_BUDGET_HOUR, SEND_LATE_TRIES; app.job_upload)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine'))
import app  # noqa: E402
import saveforge  # noqa: E402


class KeyUse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = [mock.patch.object(saveforge, 'KEY_USE_FILE', Path(self.tmp.name) / 'key-use.json'),
                  mock.patch.dict(saveforge.KEY_USE, {'times': [], 'blockedUntil': 0.0, 'loaded': True})]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def test_requests_are_counted(self):
        app.key_use_note('Key service: answered in 30.4 s (1 request)')
        app.key_use_note('Key service: no worker free after 30 s (2 requests queued)')
        self.assertEqual(app.key_use()['hour'], 3)
        self.assertTrue((Path(self.tmp.name) / 'key-use.json').is_file())

    def test_a_block_is_kept(self):
        app.key_use_note('Key service: rate limited by GarlicSaves (retry after 86400 s)')
        self.assertGreater(app.key_use()['blockedFor'], 86000)

    def test_the_brake_numbers(self):
        self.assertEqual((app.SEND_LATE_TRIES, app.KEY_BUDGET_HOUR), (2, 20))
        src = Path(app.__file__).read_text()
        self.assertIn("raise Fail('key_budget'", src)
        self.assertIn('late_tries >= SEND_LATE_TRIES', src)


if __name__ == '__main__':
    unittest.main()
