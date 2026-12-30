"""Regression and optional local integration checks for OBS YANK by Vincent Li."""
import http.client
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

import yank


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.archive = Path(self.tmp.name)
        web_port = rtmp_port = yank.port()
        while rtmp_port == web_port:
            rtmp_port = yank.port()
        self.hub = yank.Hub(True, web_port, rtmp_port, self.archive)
        self.addCleanup(self.hub.shutdown)
        self.server = yank.Web((yank.LO, self.hub.port), yank.Page)
        self.server.hub = self.hub
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.cookie = ''

    def request(self, path, code=None, **extra):
        client = http.client.HTTPConnection(yank.LO, self.hub.port, timeout=10)
        headers = {'Origin': f'http://{yank.LO}:{self.hub.port}', 'Content-Type': 'application/json',
                   'Cookie': self.cookie, **extra}
        body = json.dumps(code if isinstance(code, dict) else {'code': code}) if code is not None else None
        try:
            client.request('POST' if body else 'GET', path, body, headers)
            result = client.getresponse()
            if result.getheader('Set-Cookie'):
                self.cookie = result.getheader('Set-Cookie').split(';')[0]
            return result.status, result.read()
        finally:
            client.close()

    def test_loopback_and_keys(self):
        cfg = self.hub.config()
        for key in ('apiAddress', 'hlsAddress', 'rtmpAddress'):
            self.assertTrue(cfg[key].startswith('127.0.0.1:'))
        self.assertEqual(len(set(self.hub.secrets.values())), 4)
        self.assertTrue(all(not path['overridePublisher'] for path in cfg['paths'].values()))
        self.assertEqual(self.hub.feeds, {})

    def test_sessions(self):
        self.assertEqual(self.request('/catalog?after=0')[0], 401)
        self.assertIn(b'OBS Yank', self.request('/')[1])
        self.assertEqual(self.request('/app.js')[0], 200)
        self.assertEqual(self.request('/style.css')[0], 200)
        self.assertEqual(self.request('/login', self.hub.pin)[0], 200)
        self.assertEqual(self.request('/catalog?after=0')[0], 200)
        self.assertEqual(self.request('/logout', '')[0], 200)
        self.assertEqual(self.request('/status')[0], 401)

    def test_speech_search(self):
        query = {'term': 'RETURN'}
        for route in ['/vlip', '/transcript/a']:
            self.assertEqual(self.request(route)[0], 401)
        self.assertEqual(self.request('/search', query)[0], 401)
        self.request('/login', self.hub.pin)
        voice = self.hub.speech
        voice.items = {'a': ('Ready', [[4, 'Please return'], [8, 'Stand by']]),
                       'b': ('Ready', [[3, 'Return confirmed']]),
                       'c': ('Processing', []), 'd': ('Failed', [])}
        self.assertEqual(json.loads(self.request('/search', query)[1]),
                         {'a': [[4, 'Please return']], 'b': [[3, 'Return confirmed']]})
        self.assertEqual(self.request('/search', {'term': ' '})[0], 400)
        self.assertEqual(json.loads(self.request('/vlip')[1])['d'], 'Failed')
        self.assertEqual(json.loads(self.request('/transcript/a')[1])['lines'][1][0], 8)
        self.request('/logout', '')
        self.assertEqual(self.request('/search', query)[0], 401)

    def test_player_range_and_catalogue(self):
        self.request('/login', self.hub.pin)
        folder = self.hub.archive / 'S01'
        folder.mkdir()
        path = folder / '1700000000-000000.mp4'
        path.write_bytes(b'0123456789')
        with patch.object(yank, 'measure', return_value=10):
            self.hub.addfile('S01', path)
        row = self.hub.catalog(0)['rows'][0]
        self.assertEqual(self.hub.catalog(1)['rows'], [])
        url = '/watch/' + row['id'] + '.mp4'
        self.assertEqual(self.request(url, Range='bytes=2-4'), (206, b'234'))
        self.assertEqual(self.request(url, Range='bytes=20-')[0], 416)
        self.hub.trim_demo()
        self.assertTrue(path.exists())

    @unittest.skipUnless(os.getenv('YANK_TEST_MEDIA') == '1', 'Optional local media test')
    def test_media(self):
        # Exercise the full local pipeline with generated test patterns.
        self.hub = yank.Hub(False, self.hub.port, self.hub.rtmp)
        self.addCleanup(self.hub.shutdown)
        self.server.hub = self.hub
        self.hub.start()
        self.assertEqual(self.request('/login', '')[0], 200)
        deadline = time.monotonic() + 55
        while time.monotonic() < deadline:
            self.hub.poll()
            self.hub.collect()
            if all(self.hub.counts[s] > 0 for s in ('S01', 'S02', 'E01')):
                break
            time.sleep(1)
        self.assertEqual(self.hub.status['E02']['state'], 'offline')
        self.assertEqual(sum(n > 0 for n in self.hub.counts.values()), 3)
        self.assertIn(b'#EXTM3U', self.request('/live/S01/index.m3u8')[1])
        file_id = self.hub.catalog(0)['rows'][0]['id']
        self.assertIn(b'ftyp', self.request('/download/' + file_id + '.mp4')[1][:32])


if __name__ == '__main__':
    unittest.main()
