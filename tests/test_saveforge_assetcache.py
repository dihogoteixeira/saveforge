"""SaveForge: the local cache of the 3D models (engine/assetcache.py)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import assetcache  # noqa: E402
import models3d  # noqa: E402


class AssetCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def fetcher(self, url, dest):
        self.calls.append(url)
        dest.write_bytes(b'glTF-data')
        return True

    def test_fetch_once_then_disk(self):
        for _ in range(2):
            got = assetcache.get(self.root, 'characters/lucia/base.n1.glb', fetcher=self.fetcher)
            self.assertEqual(got, (b'glTF-data', 'model/gltf-binary'))
        self.assertEqual(self.calls, [assetcache.UPSTREAM + 'characters/lucia/base.n1.glb'])

    def test_refused_paths(self):
        for rel in ('../config.json', 'a/../../x.glb', '/etc/passwd', '.hidden.glb', 'x.exe', 'a//b.glb', ''):
            self.assertIsNone(assetcache.get(self.root, rel, fetcher=self.fetcher), rel)
        self.assertEqual(self.calls, [])

    def test_failed_fetch(self):
        self.assertIsNone(assetcache.get(self.root, 'x.glb', fetcher=lambda u, d: False))
        self.assertFalse((self.root / 'x.glb').exists())

    def test_switch(self):
        self.assertTrue(assetcache.enabled({}))
        self.assertFalse(assetcache.enabled({'models3d': {'cache': False}}))

    def test_index_points_at_the_cache(self):
        out = models3d.index({}, None, 'http://127.0.0.1:7283/assets3d-local/')
        self.assertEqual(out['assets']['base'], 'http://127.0.0.1:7283/assets3d-local/')
        self.assertTrue(out['assets']['cache'])
        own = models3d.index({'models3d': {'assetsBase': 'http://127.0.0.1:8907/'}}, None, 'http://127.0.0.1:7283/assets3d-local/')
        self.assertEqual(own['assets']['base'], 'http://127.0.0.1:8907/')     # an address the player set wins


if __name__ == '__main__':
    unittest.main()


class KeyedBase(unittest.TestCase):
    def test_a_keyed_cache_address_is_taken(self):
        base = 'https://saveforge-app.example.com/assets3d-local/' + 'a' * 32 + '/'
        self.assertEqual(models3d.index({}, None, base)['assets']['base'], base)

    def test_an_odd_key_is_not(self):
        out = models3d.index({}, None, 'https://x.example.com/assets3d-local/../etc/')
        self.assertNotIn('assets3d-local', out['assets']['base'])

