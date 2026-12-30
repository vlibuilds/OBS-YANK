"""OBS YANK | Local review console by Vincent Li
Explicit OBS publishers only. The manager interface has no workstation control API.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import queue
import argparse, base64, http.client, json, os, re, secrets, shutil, signal
import socket, subprocess, sys, tempfile, threading, time, webbrowser
from http.cookies import SimpleCookie
BASE = Path(__file__).resolve().parent
SITE = BASE
MTX = shutil.which('mediamtx')
FF = shutil.which('ffmpeg')
LO = '127.0.0.1'
clock = time.monotonic

def token():
    return secrets.token_hex(18)

def out(*args):
    print(*args, flush=True)

def port():
    with socket.socket() as s:
        s.bind((LO, 0))
        return s.getsockname()[1]

def private(f, b):
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as stream:
        stream.write(b)

def get(urlport, path, auth, timeout=4):
    c = http.client.HTTPConnection(LO, urlport, timeout=timeout)
    try:
        c.request('GET', path, headers={'Authorization': auth})
        r = c.getresponse()
        b = r.read(33554433)
        if len(b) > 33554432:
            raise ValueError()
        if r.status == 302 and '?' not in path and r.getheader('Location', '').startswith(path + '?cookieCheck='):
            return get(urlport, r.getheader('Location'), auth, timeout)
        return (r.status, r.getheader('Content-Type') or 'application/octet-stream', b)
    finally:
        c.close()

def measure(p):
    r = subprocess.run([str(FF), '-nostdin', '-hide_banner', '-i', str(p)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=15)
    text = r.stderr.decode('utf8', 'replace')
    m = re.search('Duration:\\s+(\\d+):(\\d+):([\\d.]+)', text)
    if not m or 'Video:' not in text:
        return 0
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])

def endproc(p, soft=False):
    if not p or p.poll() is not None:
        return
    try:
        if soft and p.stdin:
            p.stdin.write(b'q\n')
            p.stdin.flush()
            p.wait(timeout=4)
            return
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        p.terminate()
        p.wait(timeout=3)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(timeout=4)
    except OSError:
        pass

def generate_sample(target, index):
    """Encode fictional side-by-side test patterns from FFmpeg filters. No devices are opened."""
    patterns = ['testsrc', 'testsrc2', 'smptebars']
    left, right = (patterns[index], patterns[(index + 1) % len(patterns)])
    graph = f'{left}=size=640x360:rate=12,format=yuv420p[a];{right}=size=640x360:rate=12,format=yuv420p[b];[a][b]hstack=inputs=2'
    subprocess.run([FF, '-nostdin', '-v', 'error', '-n', '-f', 'lavfi', '-i', graph, '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', '6', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', '-threads', '2', '-g', '24', '-sc_threshold', '0', '-c:a', 'aac', '-movflags', '+faststart', str(target)], check=True, timeout=60)

class Speech:

    def __init__(self, hub):
        self.hub = hub
        self.store = hub.home / 'Transcripts'
        self.pending = queue.Queue()
        self.items = {}
        self.lock = threading.RLock()
        self.engine = BASE / 'VLIP'
        self.exe = self.engine / ('whisper-cli.exe' if os.name == 'nt' else 'whisper-cli')
        self.model = self.engine / 'ggml-small.en-q5_1.bin'
        self.vad = self.engine / 'ggml-silero-v5.1.2.bin'
        self.active = not hub.demo and all((p.is_file() for p in (self.exe, self.model, self.vad))) and (not (BASE / 'VLIP.off').exists())
        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()

    def add(self, entry, file, mtime, indexed):
        ref = entry['id']
        with self.lock:
            if ref in self.items:
                return
            if self.active:
                saved = self.store / (ref + '.json')
                try:
                    if saved.is_symlink():
                        raise ValueError()
                    obj = json.loads(saved.read_text(encoding='utf8'))
                    # Legacy transcripts lack a timestamp. Trust them only when
                    # the existing archive index still matches this exact MP4.
                    if obj.get('mtime', mtime if indexed else None) != mtime:
                        raise ValueError()
                    if obj['recording'] != entry or not isinstance(obj['lines'], list):
                        raise ValueError()
                    lines = obj['lines']
                    if any(not isinstance(m, str) or not m.strip() or not 0 <= t < entry['duration']
                           for t, m in lines):
                        raise ValueError()
                    status = obj['status']
                    if (lines and status != 'Ready') or (not lines and status not in ('No speech detected', 'No audio track')):
                        raise ValueError()
                    self.items[ref] = (status, lines)
                    return
                except (ValueError, TypeError, KeyError, AttributeError, OSError):
                    pass
            self.items[ref] = ('Queued' if self.active else 'Disabled', [])
        if self.active:
            self.pending.put((entry, file, mtime))

    def statuses(self):
        with self.lock:
            return {k: v[0] for k, v in self.items.items()}

    def search(self, term):
        with self.lock:
            ready = [(ref, lines) for ref, (status, lines) in self.items.items()
                     if status == 'Ready']
        matches = {}
        for ref, lines in ready:
            hits = [[at, line] for at, line in lines if term in line.casefold()]
            if hits:
                matches[ref] = hits
        return matches

    def read(self, ref):
        with self.lock:
            return self.items.get(ref, ('Waiting', []))

    def finish(self):
        self.pending.put(None)
        if self.pending.qsize() > 1:
            out('  Finishing local transcripts. The original MP4s are already saved.')
        self.thread.join()

    def worker(self):
        while True:
            job = self.pending.get()
            if job is None:
                return
            entry, file, mtime = job
            ref = entry['id']
            for attempt in range(2):
                try:
                    with self.lock:
                        self.items[ref] = ('Processing' if not attempt else 'Retrying', [])
                    lines = self.convert(file, entry)
                    # A video-only file is still a valid, playable recording.
                    if lines is None:
                        state, lines = 'No audio track', []
                    else:
                        state = 'Ready' if lines else 'No speech detected'
                    st = file.stat()
                    if st.st_mtime_ns != mtime or st.st_size != entry['size']:
                        raise ValueError('Recording changed during transcription')
                    self.store.mkdir(exist_ok=True)
                    dest = self.store / (ref + '.json')
                    tmp = dest.with_suffix('.tmp')
                    tmp.write_text(json.dumps(dict(recording=entry, mtime=mtime, lines=lines, status=state)), encoding='utf8')
                    tmp.replace(dest)
                    with self.lock:
                        self.items[ref] = (state, lines)
                    break
                except Exception as e:
                    if attempt:
                        out('  VLIP failed for', ref, type(e).__name__, '- original remains available.')
                        with self.lock:
                            self.items[ref] = ('Failed', [])
                    else:
                        time.sleep(1)

    def convert(self, file, entry):
        if file.is_symlink() or shutil.disk_usage(self.hub.home).free < 800000000:
            raise OSError()
        opts = {'creationflags': subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}

        def call(args, stderr=subprocess.DEVNULL):
            subprocess.run(args, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr, timeout=max(90, int(entry['duration'] * 4)), **opts)
        with tempfile.TemporaryDirectory(dir=self.hub.home) as work:
            w = Path(work) / 'speech.wav'
            target = Path(work) / 'lines'
            try:
                call([FF, '-nostdin', '-v', 'error', '-i', file, '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', w], stderr=subprocess.PIPE)
            except subprocess.CalledProcessError as exc:
                if b'matches no streams' in (exc.stderr or b''):
                    return None
                raise
            call([self.exe, '-ng', '-l', 'en', '-m', self.model, '-t', '2', '-bs', '1', '-mc', '0', '-sns', '-ml', '58', '-sow', '--vad', '-vm', self.vad, '-vsd', '450', '-vp', '200', '-oj', '-of', target, '-f', w])
            lines = []
            for row in json.loads(target.with_suffix('.json').read_text(encoding='utf8'))['transcription']:
                t = row['offsets']['from'] / 1000
                msg = row['text'].strip()
                if msg and 0 <= t < entry['duration']:
                    lines.append([t, msg])
            return lines


class Hub:
    """Run exactly one local relay. Demo and OBS archives are always separate."""

    def __init__(self, obs=False, web_port=8920, rtmp_port=19370, archive=None):
        self.demo = not obs
        self.opened = {}
        self.station = {'S01': 'Studio 01', 'S02': 'Studio 02', 'E01': 'Edit 01', 'E02': 'Edit 02'}
        self.port = web_port
        self.rtmp = rtmp_port
        if self.port == self.rtmp or not all((1024 <= v <= 65535 for v in (self.port, self.rtmp))):
            raise ValueError('Choose two distinct ports from 1024 to 65535.')
        self.api = port()
        self.hls = port()
        while self.api in (self.rtmp, self.port):
            self.api = port()
        while self.hls in (self.rtmp, self.port, self.api):
            self.hls = port()
        self.work = tempfile.TemporaryDirectory(prefix='obs-yank-')
        self.tmp = Path(self.work.name)
        self.home = self.tmp if self.demo else archive or Path.home() / '.obs-yank'
        if self.home.is_symlink():
            raise ValueError('Use a local directory for the archive.')
        self.home.mkdir(exist_ok=True, parents=True, mode=0o700)
        self.inbox = self.home / 'Incoming'
        self.archive = self.home / 'Recordings'
        self.inbox.mkdir(exist_ok=True)
        self.archive.mkdir(exist_ok=True)
        self.reader = token()
        self.auth = 'Basic ' + base64.b64encode(('console:' + self.reader).encode()).decode()
        self.pin = secrets.token_hex(8)
        self.sid = {}
        self.failures = []
        self.stop = threading.Event()
        self.lock = threading.RLock()
        self.mtx = None
        self.feeds = {}
        self.secs = 16 if self.demo else 60
        self.status = {}
        self.history = {}
        self.files = {}
        self.auditlog = []
        self.alive = False
        self.error = ''
        self.errors = set()
        self.counts = {k: 0 for k in self.station}
        self.latest = {k: [] for k in self.station}
        self.progress = {}
        self.serial = 0
        self.added = []
        self.meta = {}
        self.secrets = {k: token() for k in self.station}

        self.speech = Speech(self)

    def key(self, k):
        return k + '?user=src' + k + '&pass=' + self.secrets[k]

    def audit(self, act, station='', item='', who='Local viewer'):
        event = dict(at=round(time.time()), what=act, station=station, item=item, who=who)
        with self.lock:
            self.auditlog.insert(0, event)
            del self.auditlog[120:]
            if not self.demo:
                with (self.home / 'Access.jsonl').open('a', encoding='utf8') as f:
                    f.write(json.dumps(event) + '\n')

    def config(self):
        """Only the local relay reads these one-session credentials."""
        users = [dict(user='console', **{'pass': self.reader}, ips=[LO], permissions=[dict(action='api'), dict(action='read')])]
        paths = {}
        for k in self.station:
            if self.demo and k == 'E02':
                continue
            path = 'studio/' + k
            paths[path] = dict(source='publisher', overridePublisher=False, record=True)
            users.append(dict(user='src' + k, **{'pass': self.secrets[k]}, permissions=[dict(action='publish', path=path)]))
        return dict(
            logLevel='warn', logDestinations=['stdout'], authMethod='internal', authInternalUsers=users,
            api=True, apiAddress=LO + ':' + str(self.api),
            metrics=False, pprof=False, playback=False, rtsp=False, srt=False, moq=False, webrtc=False,
            rtmp=True, rtmpAddress=LO + ':' + str(self.rtmp),
            hls=True, hlsAddress=LO + ':' + str(self.hls), hlsAllowOrigins=[],
            hlsVariant='fmp4', hlsAlwaysRemux=False, hlsSegmentDuration='1s', hlsSegmentCount=7, hlsMuxerCloseAfter='10s',
            pathDefaults=dict(recordPath='./Incoming/%path/%s-%f', recordFormat='fmp4',
                recordPartDuration='1s', recordSegmentDuration=str(self.secs) + 's', recordDeleteAfter='0s'), paths=paths)

    def start(self):
        conf = self.tmp / 'relay.yml'
        private(conf, json.dumps(self.config(), indent=2))
        self.log = (self.tmp / 'media.log').open('wb')
        self.mtx = subprocess.Popen([str(MTX), str(conf)], cwd=self.home, stdout=self.log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env={k: v for k, v in os.environ.items() if not k.upper().startswith(('MTX_', 'RTSP_'))})
        for _ in range(100):
            if self.mtx.poll() is not None:
                note = (self.tmp / 'media.log').read_text(errors='replace')[-400:]
                for key in [self.reader, *self.secrets.values()]:
                    note = note.replace(key, '[redacted]')
                raise RuntimeError('Media server failed. Check port or configuration. ' + note)
            try:
                if get(self.api, '/v3/paths/list', self.auth, 1)[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(0.08)
        else:
            raise RuntimeError('Media server timed out.')
        if self.demo:
            for i, k in enumerate(('S01', 'S02', 'E01')):
                generate_sample(self.tmp / (k + '.mp4'), i)
                self.feeds[k] = subprocess.Popen([str(FF), '-nostats', '-loglevel', 'error', '-re', '-stream_loop', '-1', '-i', str(self.tmp / (k + '.mp4')), '-map', '0:v:0', '-map', '0:a:0', '-c', 'copy', '-f', 'flv', 'rtmp://' + LO + ':' + str(self.rtmp) + '/studio/' + self.key(k)],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.audit('Console started')

    def poll(self):
        """Track byte progress separately from observed file growth on disk."""
        code, _, b = get(self.api, '/v3/paths/list?itemsPerPage=100', self.auth, 6)
        if code != 200:
            raise ValueError()
        paths = {v['name']: v for v in json.loads(b)['items']}
        results = {}
        now = clock()
        for k, label in self.station.items():
            p = paths.get('studio/' + k, {})
            live = bool(p.get('ready', p.get('online', False)))
            count = int(p.get('bytesReceived', 0))
            past = self.history.get(k)
            delta = count - past[0] if past else 0
            fresh = now if not past or delta > 0 or (not live) else past[2]
            self.history[k] = (count, now, fresh)
            rate = max(0, delta) * 8 / 1000000.0 / max(0.1, now - past[1]) if past else 0
            staged = self.inbox / 'studio' / k
            values = [(f.name, f.stat()) for f in staged.glob('*.mp4') if not f.is_symlink()]
            newest = max(((fn, st.st_size, st.st_mtime) for fn, st in values if st.st_size > 256), default=None)
            prev, ts = self.progress.get(k, (None, 0))
            last = 0 if not newest else time.time() if prev and (newest[0] != prev[0] or newest[1] > prev[1]) else max(ts, newest[2])
            self.progress[k] = (newest, last)
            recent = time.time() - last < 7
            state = 'offline' if not live else 'stalled' if now - fresh > 7 else 'recording' if recent else 'receiving'
            results[k] = dict(id=k, label=label, state=state, rate=round(rate, 2), codecs=p.get('tracks', []), started=p.get('readyTime') or p.get('onlineTime'), lastWrite=round(last))
        with self.lock:
            self.status = results
            self.alive = True

    def load_archive(self):
        idx = self.home / 'Index.jsonl'
        if not self.demo and idx.is_file():
            with idx.open('r', encoding='utf8', errors='replace') as fh:
                for line in fh:
                    try:
                        r = json.loads(line)
                        if isinstance(r, dict) and isinstance(r.get('id'), str):
                            self.meta[r['id']] = r
                    except ValueError:
                        pass
        for k in self.station:
            d = self.archive / k
            for f in d.glob('*.mp4'):
                if not f.is_symlink() and re.fullmatch('\\d{9,11}-\\d{6}\\.mp4', f.name):
                    self.addfile(k, f)

    def addfile(self, k, f):
        ts = float(f.stem.replace('-', '.'))
        ref = k + '-' + f.stem
        if ref in self.files:
            return True
        st = f.stat()
        cached = self.meta.get(ref, {})
        valid = cached.get('size') == st.st_size and cached.get('mtime') == st.st_mtime_ns
        duration = cached.get('duration', 0) if valid else measure(f)
        if not isinstance(duration, (int, float)) or not 0 < duration <= 86400:
            return False
        entry = dict(id=ref, station=k, time=ts, duration=duration, size=st.st_size)
        if not self.demo and (not valid):
            with (self.home / 'Index.jsonl').open('a', encoding='utf8') as fh:
                fh.write(json.dumps(dict(entry, mtime=st.st_mtime_ns)) + '\n')
        with self.lock:
            self.files[ref] = entry
            self.serial += 1
            self.counts[k] += 1
            self.latest[k] = sorted(self.latest[k] + [entry], key=lambda e: -e['time'])[:2]
            if not self.demo:
                self.added.append(entry)
        if not self.demo:
            self.speech.add(entry, f, st.st_mtime_ns, valid)
        return True

    def collect(self, final=False):
        """Finalize closed segments before publishing them in the replay catalogue."""
        for k in self.station:
            d = self.inbox / 'studio' / k
            recs = sorted((f for f in d.glob('*.mp4') if not f.is_symlink() and re.fullmatch('\\d{9,11}-\\d{6}\\.mp4', f.name)))
            for i, p in enumerate(recs):
                if p in self.errors:
                    continue
                if not final and i == len(recs) - 1 and (not self.alive or self.status.get(k, {}).get('state') != 'offline' or time.time() - p.stat().st_mtime < 4):
                    continue
                target = self.archive / k / p.name
                target.parent.mkdir(exist_ok=True)
                tmp = target.with_suffix('.part.mp4')
                if target.exists():
                    self.errors.add(p)
                    continue
                try:
                    st = p.stat()
                    r = subprocess.run([str(FF), '-hide_banner', '-nostdin', '-loglevel', 'error', '-y', '-i', str(p), '-map', '0:v:0', '-map', '0:a?', '-c', 'copy', '-movflags', '+faststart', str(tmp)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
                    if r.returncode or not tmp.exists() or tmp.stat().st_size < 300 or (st.st_size != p.stat().st_size):
                        raise ValueError()
                    tmp.rename(target)
                    if not self.addfile(k, target):
                        raise ValueError()
                    p.unlink()
                except (ValueError, OSError, subprocess.SubprocessError):
                    self.errors.add(p)

    def trim_demo(self):
        """Apply the rolling window only inside this run’s temporary directory."""
        if not self.demo or self.home != self.tmp:
            return
        for ref, e in list(self.files.items()):
            if e['time'] + e['duration'] >= time.time() - 480:
                continue
            k = e['station']
            f = self.tmp / 'Recordings' / k / (ref[len(k) + 1:] + '.mp4')
            try:
                f.unlink(missing_ok=True)
            except OSError:
                continue
            with self.lock:
                self.serial += 1
                del self.files[ref]
                self.counts[k] -= 1
                self.latest[k] = [x for x in self.latest[k] if x['id'] != ref]

    def catalog(self, after):
        with self.lock:
            if self.demo or after > self.serial:
                after = 0
            rows = list(self.files.values()) if not after else self.added[after:]
            return dict(revision=self.serial, reset=not after, rows=rows)

    def worker(self):
        while not self.stop.is_set():
            try:
                self.poll()
            except Exception:
                self.alive = False
            try:
                self.collect()
                self.trim_demo()
            except Exception:
                self.error = 'Archive check failed. Check free space and permissions.'
            self.stop.wait(2)

    def snapshot(self):
        with self.lock:
            return dict(
                demo=self.demo, ok=self.alive and self.mtx.poll() is None, stations=list(self.status.values()),
                counts=dict(self.counts), revision=self.serial,
                segments=sorted((e for a in self.latest.values() for e in a), key=lambda x: -x['time']),
                warnings=len(self.errors), error=self.error, seconds=self.secs,
                free=round(shutil.disk_usage(self.home).free / 1000000000.0, 1), events=list(self.auditlog[:50]))

    def shutdown(self):
        self.stop.set()
        for p in self.feeds.values():
            endproc(p, True)
            if p.stdin:
                try:
                    p.stdin.close()
                except BrokenPipeError:
                    pass
        endproc(self.mtx)
        if hasattr(self, 'log'):
            self.log.close()
        try:
            if self.mtx is not None:
                self.collect(True)
        except Exception:
            out('An incomplete segment remains in Incoming.')
        self.speech.finish()
        self.work.cleanup()


# Explicit public routes keep source files, keys, and archives outside the static server.
ASSETS = {
    '/': ('console.html', 'text/html; charset=utf-8'),
    '/style.css': ('style.css', 'text/css'),
    '/app.js': ('app.js', 'text/javascript'),
    '/obs-yank.png': ('obs-yank.png', 'image/png'),
    '/hls.js': ('hls.light.min.js', 'text/javascript'),
}

class Page(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(20)

    @property
    def hub(self):
        return self.server.hub

    def response(self, status, content=b'', mime='text/plain', headers=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(content) if isinstance(content, bytes) else content))
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store, private')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self'; media-src 'self' blob:; worker-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD' and isinstance(content, bytes) and content:
            self.wfile.write(content)

    def data(self, d, code=200, h=None):
        return self.response(code, json.dumps(d).encode(), 'application/json', h)

    def identity(self):
        s = self.hub
        auth = self.headers.get('Host', '')
        if self.headers.get('Sec-Fetch-Site', 'same-origin') not in ('same-origin', 'none'):
            return False
        self.local = 'http://' + LO + ':' + str(s.port)
        who = 'Demo viewer' if s.demo else 'Local operator'
        origin = self.headers.get('Origin', '')
        if auth != self.local[7:] or any((h in self.headers for h in ('Forwarded', 'X-Forwarded-For', 'X-Forwarded-Proto', 'X-Forwarded-Host'))):
            return False
        if (origin or self.command == 'POST') and origin != self.local:
            return False
        self.who = who
        try:
            ck = SimpleCookie(self.headers.get('Cookie', ''))
            self.key = ck['yank_session'].value
        except Exception:
            self.key = ''
        self.session = s.sid.get(self.key)
        if self.session and (self.session[0] != who or self.session[1] < clock()):
            self.session = None
        return True

    def do_POST(self):
        if not self.identity() or self.headers.get('Content-Type') != 'application/json' or self.headers.get('Transfer-Encoding'):
            return self.response(403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 2 or length > 640:
                return self.response(400)
            d = json.loads(self.rfile.read(length))
            if not isinstance(d, dict):
                return self.response(400)
        except (ValueError, OSError):
            return self.response(400)
        s = self.hub
        ck = '; Path=/; HttpOnly; SameSite=Strict'
        if self.path == '/login':
            with s.lock:
                now = clock()
                s.failures = [x for x in s.failures if x > now - 60]
                if len(s.failures) >= 8:
                    return self.data({}, 429)
                if not s.demo and (not secrets.compare_digest(str(d.get('code', '')).strip().encode(), s.pin.encode())):
                    s.failures.append(now)
                    return self.data({}, 401)
                s.sid = {k: v for k, v in s.sid.items() if v[1] > now}
                key = token()
                s.sid[key] = (self.who, now + 8 * 3600)
                s.audit('Signed in', who=self.who)
            return self.data({'ok': True}, h={'Set-Cookie': 'yank_session=' + key + ck})
        if not self.session:
            return self.response(401)
        if self.path == '/search':
            term = d.get('term')
            if not isinstance(term, str) or not 1 <= len(term.strip()) <= 100:
                return self.response(400)
            term = term.strip().casefold()
            return self.data(s.speech.search(term))
        if self.path == '/logout':
            s.sid.pop(self.key, None)
            s.audit('Signed out', who=self.who)
            return self.data({}, h={'Set-Cookie': 'yank_session=; Max-Age=0' + ck})
        return self.response(404)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        """Unprotected UI assets, then authenticated catalogue, live media and replay."""
        if not self.identity():
            return self.response(403)
        path, _, query = self.path.partition('?')
        if path in ASSETS:
            name, mime = ASSETS[path]
            if path == '/hls.js' and (not (SITE / name).is_file()):
                return self.response(200, b'// Native HLS only', mime)
            return self.response(200, (SITE / name).read_bytes(), mime)
        s = self.hub
        if path == '/session':
            return self.data(dict(demo=s.demo, signed=bool(self.session)))
        if not self.session:
            return self.response(401)
        if path == '/vlip':
            return self.data(s.speech.statuses())
        if path.startswith('/transcript/'):
            status, lines = s.speech.read(path[len('/transcript/'):])
            return self.data(dict(status=status, lines=lines))
        if path == '/status':
            return self.data(dict(s.snapshot(), canExport=True, localOnly=True, ingestPort=s.rtmp, webPort=s.port))
        if path == '/catalog' and re.fullmatch('after=[0-9]{1,10}', query):
            return self.data(s.catalog(int(query[6:])))
        m = re.fullmatch('/live/([A-Z0-9-]{2,17})/([a-zA-Z0-9_.-]{1,180})', path)
        if m and m[1] in s.station and ('..' not in m[2]) and re.fullmatch('[A-Za-z0-9_.=%&+~-]{0,1300}', query):
            if m[2] == 'index.m3u8' and (not query):
                s.audit('Opened live view', m[1], who=self.who)
            try:
                st, typ, b = get(s.hls, '/studio/' + m[1] + '/' + m[2] + ('?' + query if query else ''), s.auth, 20)
                if st != 200:
                    return self.response(503 if st in (401, 403) else st)
                return self.response(200, b, typ)
            except Exception:
                return self.response(503)
        m = re.fullmatch('/(watch|download)/([A-Z0-9-]+)\\.mp4', path)
        if m and (entry := s.files.get(m[2])):
            k = entry['station']
            f = s.archive / k / (m[2][len(k) + 1:] + '.mp4')
            if f.is_symlink() or not f.is_file():
                return self.response(404)
            size = f.stat().st_size
            a = 0
            b = size - 1
            hdr = {'Accept-Ranges': 'bytes'}
            block = self.headers.get('Range', '')
            if block:
                rng = re.fullmatch('bytes=(\\d{0,17})-(\\d{0,17})', block)
                if not rng or not (rng[1] or rng[2]):
                    return self.response(416)
                if rng[1]:
                    a = int(rng[1])
                    b = min(b, int(rng[2] or b))
                else:
                    a = max(0, size - int(rng[2]))
                if a > b:
                    return self.response(416, headers={'Content-Range': f'bytes */{size}'})
                hdr['Content-Range'] = f'bytes {a}-{b}/{size}'
            if m[1] == 'download':
                hdr['Content-Disposition'] = 'attachment; filename="OBS-Yank-' + entry['id'] + '.mp4"'
            if self.command == 'GET':
                flag = (self.key, m[1], m[2])
                if flag not in s.opened or s.opened[flag] < clock() - 10:
                    s.audit('Downloaded MP4' if m[1] == 'download' else 'Opened replay', k, m[2], self.who)
                s.opened[flag] = clock()
            left = b - a + 1
            self.response(206 if block else 200, left, 'video/mp4', hdr)
            if self.command == 'HEAD':
                return
            with f.open('rb') as fd:
                fd.seek(a)
                while left:
                    chunk = fd.read(min(left, 262144))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            return
        return self.response(404)

class Web(ThreadingHTTPServer):

    def handle_error(self, request, client_address):
        if not issubclass(sys.exc_info()[0], (OSError, TimeoutError)):
            out('An unexpected web request failed.')

def run():
    parser = argparse.ArgumentParser(description='OBS YANK by Vincent Li. Generates local test patterns by default.')
    parser.add_argument('--obs', action='store_true', help='Receive and archive deliberately published local OBS test streams')
    parser.add_argument('--no-open', action='store_true', help='Skip opening the browser automatically')
    args = parser.parse_args()
    if not MTX or not FF:
        raise RuntimeError('Install FFmpeg and MediaMTX on PATH. See SETUP.md.')
    if args.obs:
        out('If VLIP is installed, saved and new recordings are transcribed locally. Use VLIP.off to disable it.')
        out('Local OBS test. Every published session is saved on this machine until you delete it.')
        out('Use only approved content, with permission. Closing the browser does not stop the relay.')
        if input('Type RECORD to proceed: ').strip() != 'RECORD':
            return
    hub = Hub(obs=args.obs)
    worker = None
    try:
        with Web((LO, hub.port), Page) as server:
            server.hub = hub
            server.timeout = 0.6
            hub.load_archive()
            hub.start()
            worker = threading.Thread(target=hub.worker, daemon=True)
            worker.start()
            out('OBS YANK by Vincent Li')
            if hub.demo:
                out('DEMO | Three generated test patterns. No screen or microphone capture.')
                out('The rolling archive is temporary. Any MP4 downloads remain.')
            else:
                out('RECORDING ENABLED | Local publishers only. Stop streaming in OBS to finish.')
                out('Archive:', hub.home)
                out('Server:', f'rtmp://{LO}:{hub.rtmp}/studio')
                out('Private test keys for this run. Keep this terminal out of shared scenes.')
                for k in hub.station:
                    out(k, hub.key(k))
                out('Viewer code:', hub.pin)
            out('Use Ctrl+C here to close the relay.')
            link = f'http://127.0.0.1:{hub.port}/'
            out('Console:', link)
            if not args.no_open:
                webbrowser.open(link)
            signal.signal(signal.SIGTERM, lambda *_: hub.stop.set())
            while not hub.stop.is_set():
                server.handle_request()
                if hub.mtx.poll() is not None:
                    raise RuntimeError('Relay stopped. Check the console and free space.')
    except KeyboardInterrupt:
        pass
    finally:
        hub.stop.set()
        if worker:
            worker.join(timeout=95)
        hub.shutdown()
if __name__ == '__main__':
    try:
        run()
    except Exception as e:
        out('Could not run the console.', str(e))
        sys.exit(1)
