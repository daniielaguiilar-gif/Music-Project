import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from slice import Store, encode, decode, open_sampler
from transport import Transport, pitched_sample


class TransportChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(self.temp.name)
        self.raw = encode([1000, 2000, 3000, 4000])
        self.media = self.store.put('media', self.raw)
        self.state = {'session': 's1', 'project': None, 'rate': 48000,
                      'clips': [{'id': 'c1', 'media': self.media, 'position': 1,
                                 'offset': 0, 'length': 4, 'gain': 0.5}]}
        self.origin = self.store.save(self.state)
        self.t = Transport(self.store, self.origin)

    def test_play_pause_resume(self):
        self.t.command('transport.play')
        self.assertEqual(self.t.pull(2), [0, 500])
        self.t.command('transport.pause')
        self.assertEqual(self.t.pull(3), [0, 0, 0])
        self.assertEqual(self.t.position, 2)
        self.t.command('transport.play')
        self.assertEqual(self.t.pull(2), [1000, 1500])

    def test_seek_stop_end(self):
        self.t.command('transport.seek', 3)
        self.t.command('transport.play')
        self.assertEqual(self.t.pull(4), [1500, 2000, 0, 0])
        self.assertFalse(self.t.playing)
        self.t.command('transport.play')
        self.assertEqual(self.t.pull(2), [0, 500])
        self.t.command('transport.stop')
        self.assertEqual(self.t.position, 0)
        self.assertEqual(self.t.pull(2), [0, 0])

    def test_invalid_command_is_nonmutating(self):
        self.t.command('transport.seek', 2)
        for action, value in [('unknown', None), ('transport.seek', -1), ('transport.seek', 99)]:
            with self.assertRaises(ValueError):
                self.t.command(action, value)
        self.assertEqual(self.t.position, 2)
        self.assertFalse(self.t.playing)

    def test_pitch_and_original(self):
        instrument = open_sampler(self.store, self.origin, 'c1')
        self.assertEqual(decode(pitched_sample(self.store, instrument, 60))[1], [1000,2000,3000,4000])
        self.assertEqual(decode(pitched_sample(self.store, instrument, 72))[1], [1000,3000])
        self.assertEqual(decode(pitched_sample(self.store, instrument, 48))[1], [1000,1500,2000,2500,3000,3500,4000,4000])
        self.assertEqual(self.store.get('media', self.media), self.raw)

    def test_separate_process_reopen(self):
        script = 'import sys,json; from slice import Store; print(json.dumps(Store(sys.argv[1]).reopen(sys.argv[2])))'
        result = subprocess.check_output([sys.executable, '-c', script, self.temp.name, self.origin], cwd=Path(__file__).resolve().parent, text=True)
        self.assertEqual(json.loads(result), self.state)

    def test_failed_replace_preserves_previous(self):
        changed = copy.deepcopy(self.state)
        changed['clips'][0]['gain'] = 0.25
        with patch('slice.os.replace', side_effect=OSError('injected before rename')):
            with self.assertRaises(OSError):
                self.store.save(changed)
        self.assertEqual(self.store.reopen(self.origin), self.state)
        self.assertEqual(len(list((Path(self.temp.name)/'snapshots').iterdir())), 1)

    def test_mix_snapshot_pinned(self):
        changed = copy.deepcopy(self.state)
        changed['clips'].append(dict(changed['clips'][0], id='c2'))
        updated = Transport(self.store, self.store.save(changed))
        updated.command('transport.play')
        self.t.command('transport.play')
        self.assertEqual(updated.pull(5), [0,1000,2000,3000,4000])
        self.assertEqual(self.t.pull(5), [0,500,1000,1500,2000])


if __name__ == '__main__':
    unittest.main()
