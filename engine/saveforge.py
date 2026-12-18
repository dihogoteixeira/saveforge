# SaveForge - GNU GPL v3, based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage); see LICENSE and NOTICE.
"""Engine features that exist only in SaveForge, kept apart from engine/app.py so that app.py stays close to the
original and its updates merge with few conflicts (docs/SAVEFORGE.md).

app.py calls attach(itself) once, as it is imported. From then on this module reads what it needs from the app module
at call time: its STATE, JOB and LOCK, its errors (Fail) and its helpers (console_dir, log, restore_session...). A
test that patches app.console_dir or app.STATE therefore changes what this module sees too.

What is here:
  - Key-request counting (key_use_note, key_use): how many transfer-key requests this sign-in sent, and a block
    GarlicSaves announced, for the page's GarlicSaves board and the send-back brake.
  - Send the originals, keep my edits (stash_edits): a copy of the open download, with its edits, before the
    originals are put back.
  - Reopen after a restart (open_session_key, keep_open_watch, reopen_kept_session): on a server (k8s), the download
    that was open comes back after a deploy restarts the pod.
"""
import json
import re
import shutil
import threading
import time
from pathlib import Path

# the send-back brake (job_upload in app.py reads these)
SEND_LATE_TRIES = 2         # a send stops after this many PS5 tries lost to late keys
KEY_BUDGET_HOUR = 20        # no new send-back with this many key requests in the last hour (key_use)

_app = None                 # the app module, set by attach()
KEY_USE_FILE = None         # DATA/key-use.json
KEEP_OPEN = None            # DATA/open-session.json


def attach(app_module):
    """Called once by app.py, as it is imported: the module whose state and helpers this one uses."""
    global _app, KEY_USE_FILE, KEEP_OPEN
    _app = app_module
    KEY_USE_FILE = app_module.DATA / 'key-use.json'
    KEEP_OPEN = app_module.DATA / 'open-session.json'


# ---- key-request counting --------------------------------------------------------------------------------------
# GarlicSaves doesn't say how many key requests an account has left (its account answer has no such number and its
# answers no rate-limit headers), so SaveForge counts its own: each "Key service:" line's "(N requests)", kept a day in
# key-use.json, and the block GarlicSaves announced with its Retry-After (up to a day: the client itself only waits an
# hour, garlic.LimitStore). The page's GarlicSaves board shows both, so a block is never a surprise.
KEY_USE = {'times': [], 'blockedUntil': 0.0, 'loaded': False}
KEY_USE_LOCK = threading.Lock()
_REQUESTS = re.compile(r'\((\d+) requests?\b')
_BLOCKED = re.compile(r'rate limited by GarlicSaves \(retry after (\d+) s\)')
DAY = 86400


def _key_use_load():
    if KEY_USE['loaded']:
        return
    KEY_USE['loaded'] = True
    try:
        d = json.loads(KEY_USE_FILE.read_text('utf-8'))
        KEY_USE['times'] = [float(t) for t in d.get('times', []) if isinstance(t, (int, float))][-5000:]
        KEY_USE['blockedUntil'] = float(d.get('blockedUntil') or 0)
    except (OSError, ValueError, TypeError, AttributeError):
        pass


def key_use_note(msg):
    """Count a key line's requests, and a block GarlicSaves announced."""
    now = time.time()
    n, block = _REQUESTS.search(msg), _BLOCKED.search(msg)
    if not n and not block:
        return
    with KEY_USE_LOCK:
        _key_use_load()
        if n:
            KEY_USE['times'] = [t for t in KEY_USE['times'] if now - t < DAY] + [now] * min(int(n.group(1)), 20)
        if block:
            KEY_USE['blockedUntil'] = max(KEY_USE['blockedUntil'], now + min(int(block.group(1)), DAY))
        try:
            KEY_USE_FILE.write_text(json.dumps({'times': KEY_USE['times'], 'blockedUntil': KEY_USE['blockedUntil']}), 'utf-8')
        except OSError:
            pass


def key_use():
    """{'hour', 'day': key requests this SaveForge sent, 'blockedFor': seconds GarlicSaves said this sign-in is blocked
    for (0: none known)}."""
    now = time.time()
    with KEY_USE_LOCK:
        _key_use_load()
        t = KEY_USE['times']
        left = KEY_USE['blockedUntil'] - now
    try:
        g = _app.G
        left = max(left, float(g.limit_left()) if g.limited() else 0)
    except Exception:
        pass
    return {'hour': sum(1 for x in t if now - x < 3600), 'day': sum(1 for x in t if now - x < DAY), 'blockedFor': int(max(0, left))}


# ---- Send the originals, keep my edits -------------------------------------------------------------------------
STASH_SKIP = ('upload', 'uploaded', 'send-ready', 'snapshot-sent')   # what makes a download look sent: not copied


def _free_session_name(root):
    """A download folder name ("YYYYMMDD-HHMMSS", now or the first free second after) not used under root yet."""
    t = time.time()
    while True:
        name = time.strftime('%Y%m%d-%H%M%S', time.localtime(t))
        if not (root / name).exists():
            return name
        t += 1


def stash_edits():
    """Copy the open download, its edits included, to a new download folder of this PS5 (sessions/<now>, never sent
    back), so that putting its originals back (POST /api/restore) and sending them loses nothing: the copy is opened
    later from the downloads list, or the Send back step's kept card, and sent with its edits. Returns {'id': the copy,
    as POST /api/open-history takes it}."""
    a = _app
    with a.LOCK:
        if a.JOB['status'] == 'running' or a.STATE.get('localEdit'):
            raise a.Fail('busy')
        sess = a.STATE.get('session')
        if not sess or not a.STATE.get('console') or not any(x.get('modified') for x in a.STATE.get('slots') or []):
            raise a.Fail('bad_slot')
        src = Path(sess)
        if src.parent.name != 'sessions':          # a recovered copy: its download folder
            src = a.source_snapshot(src)
        root = a.console_dir() / 'sessions'
        name = _free_session_name(root)
    shutil.copytree(src, root / name, ignore=lambda d, names: [n for n in names if Path(d) == src and n in STASH_SKIP])
    (root / name / 'stashed-from.txt').write_text(src.name, 'ascii')
    a.scans_changed()                           # the downloads list reads the folder again
    a.log('Your edits are kept in a copy of this download (%s). Open it from the downloads list to send them later.' % name)
    return {'id': name}


# ---- Reopen after a restart (server only) ----------------------------------------------------------------------
# A server started again (a deploy restarts the pod) comes back with the download that was open, on the PS5 it was
# for, so the player finds their save where they left it. Only where the app runs with its token (SAVEGARAGE_TOKEN, a
# server reached over the network); the desktop app keeps the original's own restore rules.
SESSION_KEY = re.compile(r'[0-9]{8}-[0-9]{6}(?:/[0-9a-f]{24})?')
HOST_ID = re.compile(r'[0-9A-F]{12}')
WATCH_EVERY = 5             # seconds


def open_session_key():
    """The open download as POST /api/open-history takes it ("YYYYMMDD-HHMMSS" or a recovery's "<download>/<id>"),
    with the console it is for; None when nothing is open."""
    a = _app
    with a.LOCK:
        sess, con = a.STATE.get('session'), a.STATE.get('console')
        if not sess or not con or a.STATE.get('localEdit'):
            return None
    path = Path(sess)
    key = path.name if path.parent.name == 'sessions' else a.recovery_key(path)
    if not SESSION_KEY.fullmatch(key):
        return None
    return {'session': key, 'console': {k: con.get(k) for k in ('host', 'name', 'hostId', 'firmware')}}


def keep_open_watch():
    """Every few seconds: what is open now, written to KEEP_OPEN when it changes; removed once a PS5 is chosen and no
    download is open (closed by the player)."""
    a, last = _app, None
    while True:
        time.sleep(WATCH_EVERY)
        try:
            now = open_session_key()
            with a.LOCK:
                chosen = bool(a.STATE.get('console')) and a.JOB['status'] != 'running'
            if now and now != last:
                KEEP_OPEN.write_text(json.dumps(now), 'utf-8')
            elif now is None and chosen and last is not None:
                KEEP_OPEN.unlink(missing_ok=True)
            last = now if now or chosen else last
        except Exception as e:
            a.log('keep open: %r' % e)


def _kept_session():
    """KEEP_OPEN's (console, session key) when it is there and well formed, else None."""
    try:
        kept = json.loads(KEEP_OPEN.read_text('utf-8'))
        con, key = kept['console'], kept['session']
    except (OSError, ValueError, KeyError, TypeError):
        return None
    ok = (isinstance(key, str) and SESSION_KEY.fullmatch(key) and isinstance(con, dict)
          and HOST_ID.fullmatch(str(con.get('hostId') or '')) and isinstance(con.get('host'), str)
          and isinstance(con.get('firmware'), str))
    return (con, key) if ok else None


def reopen_kept_session():
    """At start: the download KEEP_OPEN names opened again, on its console (no probe: the PS5 may be off now)."""
    a, kept = _app, _kept_session()
    if not kept:
        return
    con, key = kept
    try:
        with a.LOCK:
            if a.STATE.get('console') or a.JOB['status'] == 'running':
                return
            a.STATE['console'] = {'host': con['host'], 'name': str(con.get('name') or 'PS5'), 'hostId': con['hostId'],
                                  'firmware': con['firmware']}
            a.refresh_paired()
            if a.restore_session(selected_session=key):
                a.log('Reopened the download that was open before SaveForge restarted (%s).' % key)
            else:
                a.log('The download open before the restart (%s) could not be reopened.' % key)
    except Exception as e:
        a.log('reopen skipped: %r' % e)


def start_server_features():
    """On a server (app.main, when TOKEN is set and it isn't the desktop app): reopen and keep watching."""
    reopen_kept_session()
    threading.Thread(target=keep_open_watch, daemon=True).start()
