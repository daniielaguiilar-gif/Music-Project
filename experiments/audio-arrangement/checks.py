import json
import subprocess
import sys
import tempfile
import unittest
import wave
import struct
from pathlib import Path
from arrangement import Store, KIND, new, reopen, edit, render
from slice import encode, digest

WORKER = Path(sys.argv.pop(1)).resolve()


class ArrangementChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Store(self.root / 'store')
        self.data = encode([1000, 2000, 3000, 4000])
        self.start = new(self.store)
        self.one = edit(self.store, self.start, 'import', data=self.data)
        self.clip = reopen(self.store, self.one)['clips'][0]['id']

    def mix(self, key, name='mix.wav'):
        out = self.root / name
        report = render(self.store, key, WORKER, out)
        with wave.open(str(out), 'rb') as f:
            self.assertEqual((f.getnchannels(), f.getframerate()), (2, 48000))
            samples = list(struct.iter_unpack('<hh', f.readframes(f.getnframes())))
        return report, samples

    def test_multi_source_overlap(self):
        two = edit(self.store, self.one, 'import', data=encode([100, 200]), position=1)
        changed = edit(self.store, two, 'gain', self.clip, left=0.5, right=1)
        self.assertEqual(self.mix(changed)[1], [(500,1000),(1100,2100),(1700,3200),(2000,4000)])

    def test_split_preserves_audio(self):
        split = edit(self.store, self.one, 'split', self.clip, cut=2)
        self.assertEqual(self.mix(split)[1], self.mix(self.one, 'old.wav')[1])
        clips = reopen(self.store, split)['clips']
        self.assertEqual(len(clips), 2)
        self.assertEqual(clips[0]['media'], clips[1]['media'])
        self.assertNotEqual(clips[0]['id'], clips[1]['id'])

    def test_trim_move_duplicate(self):
        key = edit(self.store, self.one, 'trim', self.clip, start=1, length=2)
        key = edit(self.store, key, 'move', self.clip, position=0)
        key = edit(self.store, key, 'duplicate', self.clip, position=3)
        self.assertEqual(self.mix(key)[1], [(2000,2000),(3000,3000),(0,0),(2000,2000),(3000,3000)])

    def test_remove_and_history(self):
        key = edit(self.store, self.one, 'remove', self.clip)
        self.assertEqual(self.mix(key)[1], [])
        self.assertEqual(reopen(self.store, key)['parent'], self.one)
        self.assertEqual(self.store.get('media', digest(self.data)), self.data)
        self.assertEqual(self.mix(self.one, 'old.wav')[1][-1], (4000,4000))

    def test_reopen_other_process(self):
        script = 'from arrangement import Store,reopen;import sys,json;print(json.dumps(reopen(Store(sys.argv[1]),sys.argv[2])))'
        result = subprocess.check_output([sys.executable, '-c', script, str(self.store.root), self.one], cwd=Path(__file__).parent, text=True)
        self.assertEqual(json.loads(result), reopen(self.store, self.one))

    def test_bad_edit_keeps_snapshots(self):
        folder = self.store.root / KIND
        before = set(folder.iterdir())
        with self.assertRaises(ValueError):
            edit(self.store, self.one, 'split', self.clip, cut=4)
        with self.assertRaises(ValueError):
            edit(self.store, self.one, 'gain', self.clip, left=float('nan'), right=1)
        self.assertEqual(before, set(folder.iterdir()))

    def test_clip_reporting_and_no_overwrite(self):
        hot = edit(self.store, self.one, 'import', data=encode([32767]*4))
        report, samples = self.mix(hot)
        self.assertEqual(report['clipped_channel_samples'], 8)
        self.assertEqual(samples, [(32767,32767)]*4)
        before = (self.root/'mix.wav').read_bytes()
        with self.assertRaises(FileExistsError):
            self.mix(self.one)
        self.assertEqual((self.root/'mix.wav').read_bytes(), before)

    def test_corrupt_media(self):
        (self.store.root/'media'/digest(self.data)).write_bytes(b'bad')
        with self.assertRaises(ValueError):
            reopen(self.store, self.one)


if __name__ == '__main__':
    unittest.main()
