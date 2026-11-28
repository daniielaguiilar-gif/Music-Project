"""Generated integration coverage for internal arrangement capture."""
import sys
import tempfile
import unittest
from pathlib import Path

import workspace as ws
from internal_capture import place_mix, render_mix
from slice import encode

LIB = Path(sys.argv.pop(1)).resolve()


class InternalCaptureChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ws.ar.Store(Path(self.temp.name) / 'store')
        self.original = ws.new(self.store)
        self.track = ws.reopen(self.store, self.original)['tracks'][0]['id']
        self.source = encode([8192, -16384, 4096, -2048])
        self.key = ws.change(self.store, self.original, 'import', track_id=self.track, data=self.source)

    def test_render_and_place_preserve_source_workspace_and_stereo_provenance(self):
        capture = render_mix(self.store, self.key, LIB)
        self.assertEqual(capture.workspace, self.key)
        self.assertEqual(capture.frames, 4)
        self.assertEqual(len(capture.channels), 2)
        key, track, clip_id = place_mix(self.store, capture)
        self.assertEqual(ws.reopen(self.store, self.key)['tracks'][0]['id'], self.track)
        state = ws.reopen(self.store, key)
        captured_track = next(item for item in state['tracks'] if item['id'] == track)
        self.assertEqual((captured_track['name'], captured_track['mute']), ('Internal Mix 1', True))
        clip = next(item for item in ws.validate(self.store, state)['clips'] if item['id'] == clip_id)
        self.assertIn('right_media', clip)
        self.assertEqual(clip['internal_capture']['workspace'], self.key)
        self.assertEqual(clip['internal_capture']['frames'], capture.frames)
        self.assertEqual(self.store.get('internal-captures', clip['internal_capture']['original']), capture.original)
        self.assertEqual(ws.ar.audio(self.store.get('media', clip['media'])), [8192, -16384, 4096, -2048])
        self.assertEqual(ws.ar.audio(self.store.get('media', clip['right_media'])), [8192, -16384, 4096, -2048])
        invalid = ws.validate(self.store, ws.reopen(self.store, key))
        invalid_clip = invalid['clips'][-1]
        invalid_clip['internal_capture']['frames'] = 3
        with self.assertRaises(ValueError):
            ws.ar.commit(self.store, invalid)

    def test_empty_arrangement_cannot_produce_an_internal_mix(self):
        with self.assertRaisesRegex(ValueError, 'Add audio'):
            render_mix(self.store, self.original, LIB)

    def test_capture_requires_an_available_destination_track(self):
        for number in range(2, 17):
            self.key = ws.change(self.store, self.key, 'add_track', name=f'Audio {number}')
        capture = render_mix(self.store, self.key, LIB)
        with self.assertRaisesRegex(ValueError, 'Remove a track'):
            place_mix(self.store, capture)


if __name__ == '__main__':
    unittest.main()
