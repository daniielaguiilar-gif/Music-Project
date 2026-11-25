import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

WORKER = Path(sys.argv.pop(1)).resolve()
CLI = Path(__file__).with_name('session.py')


class IntegratedChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = self.root / 'store'
        self.source = self.root / 'source.wav'
        self.script = self.root / 'keys.txt'
        self.script.write_text('13 down A\n250 up A\n260 down D\n510 up D\n', encoding='ascii')
        import struct
        with wave.open(str(self.source), 'wb') as w:
            w.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
            w.writeframes(b''.join(struct.pack('<h', int(10000 * math.sin(i * 2 * math.pi * 220 / 48000))) for i in range(12000)))
        self.original = self.source.read_bytes()
        self.empty = self.call('new')
        self.imported = self.call('import', self.empty, self.source, '--offset', 100, '--length', 10000)
        self.recorded = self.call('capture', self.imported, self.script)
        self.edited = self.call('quantize', self.recorded)

    def call(self, *args, fail=False):
        r = subprocess.run([sys.executable, str(CLI), '--store', str(self.store), '--worker', str(WORKER), *map(str, args)], capture_output=True, text=True)
        if fail:
            self.assertNotEqual(r.returncode, 0, r.stdout)
            return r.stderr
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_session_origin_and_original(self):
        e, i, r = [self.call('inspect', x) for x in (self.empty, self.imported, self.recorded)]
        self.assertIsNone(e['project']); self.assertIsNone(e['clip'])
        self.assertEqual(e['session'], r['session'])
        instrument = json.loads((self.store / 'instruments' / i['instrument']).read_bytes())
        self.assertEqual(self.call('inspect', instrument['origin'])['clip'], i['clip'])
        self.assertEqual((self.store / 'media' / i['clip']['media']).read_bytes(), self.original)
        self.assertEqual(hashlib.sha256(self.original).hexdigest(), i['clip']['media'])

    def test_raw_and_assisted_snapshot(self):
        r = self.call('inspect', self.recorded); e = self.call('inspect', self.edited)
        self.assertEqual(e['parent'], self.recorded); self.assertNotEqual(r['phrase'], e['phrase'])
        raw = (self.store / 'phrases' / r['phrase']).read_text().splitlines()
        edited = (self.store / 'phrases' / e['phrase']).read_text().splitlines()
        self.assertEqual(raw[-4:], edited[-4:]); self.assertNotEqual(raw[3], edited[3])
        self.assertEqual(r['instrument'], e['instrument'])

    def test_native_render_and_reopen(self):
        a, b, c = (self.root / n for n in ('a.wav', 'b.wav', 'c.wav'))
        self.call('render', self.recorded, a); self.call('render', self.recorded, b); self.call('render', self.edited, c)
        self.assertEqual(a.read_bytes(), b.read_bytes()); self.assertNotEqual(a.read_bytes(), c.read_bytes())
        with wave.open(str(a), 'rb') as w:
            self.assertEqual((w.getnchannels(), w.getframerate(), w.getnframes()), (2, 48000, 96000))
            self.assertTrue(any(w.readframes(96000)))
        self.call('render', self.recorded, a, fail=True)
        self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_missing_and_corrupt_dependencies(self):
        s = self.call('inspect', self.recorded)
        path = self.store / 'media' / s['clip']['media']
        path.write_bytes(b'bad')
        self.assertIn('digest mismatch', self.call('render', self.recorded, self.root / 'bad.wav', fail=True))
        self.assertFalse((self.root / 'bad.wav').exists())
        path.unlink()
        self.call('inspect', self.edited, fail=True)

    def test_rejected_input_does_not_create_session(self):
        before = set((self.store / 'sessions').iterdir())
        self.script.write_text('2 up A\n', encoding='ascii')
        self.call('capture', self.imported, self.script, fail=True)
        self.assertEqual(before, set((self.store / 'sessions').iterdir()))


if __name__ == '__main__':
    unittest.main()
