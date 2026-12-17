# SaveForge - GNU GPL v3 with the additional terms in NOTICE; see LICENSE. Based on Save Garage by NotHGM.
"""SaveForge: a LOCAL CACHE of the 3D models (GET /assets3d-local/<file>).

The page reads the 3D models through this app instead of straight from savegarage.dev. Each file is fetched from
savegarage.dev the first time the page asks for it (the same one request the page would have made itself, never a bulk
download) and kept on this computer under DATA/assets3d-cache. After that it is served from disk, so a model already
opened keeps working offline and if savegarage.dev stops answering copies that aren't official Save Garage releases.
Nothing is uploaded and nothing is shared: the cache stays on this computer.

config.json "models3d": {"cache": false} turns it off (the page then reads savegarage.dev directly, as Save Garage does).
"""
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

UPSTREAM = 'https://savegarage.dev/assets3d/'
PREFIX = '/assets3d-local/'
TIMEOUT = 120
REFRESH_LISTS = 7 * 86400          # the .json lists (manifest, wardrobe) are fetched again after a week
TYPES = {'.glb': 'model/gltf-binary', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png',
         '.jpg': 'image/jpeg', '.bin': 'application/octet-stream', '.ktx2': 'image/ktx2'}
# a path under the assets: plain names in at most 10 folders, no '..', no hidden files, a known file type
SAFE = re.compile(r'^(?:[A-Za-z0-9_][A-Za-z0-9._~-]{0,120}/){0,10}[A-Za-z0-9_][A-Za-z0-9._~-]{0,160}$')
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
_LOCKS, _LOCKS_LOCK = {}, threading.Lock()


def enabled(cfg):
    m = cfg.get('models3d') if isinstance(cfg, dict) else None
    return not (isinstance(m, dict) and m.get('cache') is False)


def safe_rel(rel):
    """The cache-relative path if it is one this cache serves, else None."""
    if not isinstance(rel, str) or not SAFE.match(rel) or '..' in rel.split('/'):
        return None
    return rel if Path(rel).suffix.lower() in TYPES else None


def _lock(rel):
    with _LOCKS_LOCK:
        return _LOCKS.setdefault(rel, threading.Lock())


def _curl():
    if os.name == 'nt':
        return os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32', 'curl.exe')
    return shutil.which('curl') or 'curl'


def fetch(url, dest, curl=None):
    """Download url into dest (through a .part file). True when a whole file came back with HTTP 200."""
    import garlic
    curl = curl or _curl()
    part = dest.with_name(dest.name + '.part')
    cmd = [curl, '-q', '-sS', '-f', '-L', '--max-redirs', '2', '-m', str(TIMEOUT), '--connect-timeout', '15'] \
        + garlic.revoke_args(curl) + ['-o', str(part), url]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT + 10, creationflags=NOWIN, env=garlic.curl_env())
    except (subprocess.SubprocessError, OSError):
        r = None
    if r is None or r.returncode != 0 or not part.is_file() or part.stat().st_size == 0:
        part.unlink(missing_ok=True)
        return False
    os.replace(part, dest)
    return True


def get(root, rel, upstream=UPSTREAM, fetcher=fetch):
    """(bytes, content type) of an assets file, from the cache or fetched into it; None when it can't be had."""
    rel = safe_rel(rel)
    if rel is None:
        return None
    root = Path(root)
    dest = (root / rel).resolve()
    if root.resolve() not in dest.parents:
        return None
    with _lock(rel):
        if not dest.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not fetcher(upstream + rel, dest):
                return None
        elif dest.suffix.lower() == '.json' and time.time() - dest.stat().st_mtime > REFRESH_LISTS:
            fetcher(upstream + rel, dest)            # the lists may grow: try a fresh copy, keep the old one if not
    try:
        return dest.read_bytes(), TYPES[dest.suffix.lower()]
    except OSError:
        return None


def usage(root):
    """{'files', 'bytes'} the cache holds now."""
    n = size = 0
    for p in Path(root).rglob('*'):
        if p.is_file() and not p.name.endswith('.part'):
            n += 1
            size += p.stat().st_size
    return {'files': n, 'bytes': size}
