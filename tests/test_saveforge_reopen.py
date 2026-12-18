"""SaveForge: the download open before a restart comes back (engine/saveforge.py)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine'))
import app  # noqa: E402
import saveforge  # noqa: E402

CON = {'host': '192.168.15.20', 'name': 'PS5', 'hostId': 'C0151B1E4588', 'firmware': '0a000000'}


class Reopen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kept = Path(self.tmp.name) / 'open-session.json'
        self.p = [mock.patch.object(saveforge, 'KEEP_OPEN', self.kept),
                  mock.patch.dict(app.STATE, {'console': None, 'session': None, 'localEdit': None}),
                  mock.patch.dict(app.JOB, {'status': 'idle'})]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def test_attached_to_the_app(self):
        self.assertIs(saveforge._app, app)
        self.assertIs(app.stash_edits, saveforge.stash_edits)

    def test_the_kept_download_is_reopened(self):
        self.kept.write_text(json.dumps({'session': '20261217-191206', 'console': CON}))
        with mock.patch.object(app, 'refresh_paired', lambda: None), \
                mock.patch.object(app, 'restore_session', return_value=True) as rs:
            saveforge.reopen_kept_session()
        rs.assert_called_once_with(selected_session='20261217-191206')
        self.assertEqual(app.STATE['console']['hostId'], 'C0151B1E4588')

    def test_a_bad_file_is_ignored(self):
        self.kept.write_text(json.dumps({'session': '../etc', 'console': CON}))
        with mock.patch.object(app, 'restore_session') as rs:
            saveforge.reopen_kept_session()
        rs.assert_not_called()
        self.assertIsNone(app.STATE['console'])

    def test_open_session_key(self):
        with mock.patch.dict(app.STATE, {'session': '/data/sessions/20261217-191206', 'console': CON}):
            got = saveforge.open_session_key()
        self.assertEqual(got['session'], '20261217-191206')


if __name__ == '__main__':
    unittest.main()
