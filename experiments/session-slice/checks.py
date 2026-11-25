import copy
import tempfile
import unittest
from pathlib import Path
from slice import Store, encode, decode, render, open_sampler, sample


class SliceChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(self.temp.name)
        self.raw = encode([1000, -2000, 3000, -4000, 5000])
        self.media = self.store.put('media', self.raw)
        self.state = {'session': 'session-1', 'project': None, 'rate': 48000,
                      'clips': [{'id': 'c1', 'media': self.media, 'position': 2,
                                 'offset': 1, 'length': 3, 'gain': 0.5}]}
        self.origin = self.store.save(self.state)

    def test_render_and_seek(self):
        self.assertEqual(decode(render(self.store, self.state, 0, 7))[1], [0,0,-1000,1500,-2000,0,0])
        self.assertEqual(decode(render(self.store, self.state, 3, 2))[1], [1500,-2000])

    def test_original_and_dedup(self):
        self.assertEqual(self.store.put('media', self.raw), self.media)
        self.assertEqual(self.store.get('media', self.media), self.raw)
        self.assertEqual(len(list((Path(self.temp.name)/'media').iterdir())), 1)

    def test_reopen_projectless(self):
        self.assertEqual(Store(self.temp.name).reopen(self.origin), self.state)
        self.assertIsNone(self.state['project'])

    def test_sampler_independent(self):
        a = open_sampler(self.store, self.origin, 'c1')
        b = open_sampler(self.store, self.origin, 'c1')
        a['gain'] = 0.25
        self.assertEqual(decode(sample(self.store, a))[1], [-500,750,-1000])
        self.assertEqual(decode(sample(self.store, b))[1], [-2000,3000,-4000])
        self.assertEqual(a['origin'], self.origin)
        self.assertEqual(self.store.get('media', self.media), self.raw)

    def test_fork_preserves_origin(self):
        fork = copy.deepcopy(self.store.reopen(self.origin))
        fork['project'] = 'project-1'
        fork['parent'] = self.origin
        fork['clips'][0]['gain'] = 1.0
        new = self.store.save(fork)
        self.assertNotEqual(new, self.origin)
        self.assertEqual(self.store.reopen(self.origin), self.state)
        self.assertEqual(self.store.reopen(new)['parent'], self.origin)

    def test_missing_media_rejected(self):
        (Path(self.temp.name)/'media'/self.media).unlink()
        with self.assertRaises(FileNotFoundError):
            self.store.reopen(self.origin)
        with self.assertRaises(FileNotFoundError):
            self.store.save(self.state)

    def test_corrupt_media_rejected(self):
        (Path(self.temp.name)/'media'/self.media).write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.store.reopen(self.origin)

    def test_invalid_range_and_type(self):
        bad = copy.deepcopy(self.state)
        bad['clips'][0]['length'] = 100
        with self.assertRaises(ValueError):
            render(self.store, bad, 0, 7)
        with self.assertRaises(ValueError):
            sample(self.store, {'type': 'midi'})


if __name__ == '__main__':
    unittest.main()
