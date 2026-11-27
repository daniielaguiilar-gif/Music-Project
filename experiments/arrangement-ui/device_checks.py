"""Generated track and persistence coverage for the device workspace."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import workspace as ws
from slice import encode


class DeviceChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = ws.ar.Store(Path(temp.name) / 'store')
        self.original = ws.new(self.store)
        self.track = ws.reopen(self.store, self.original)['tracks'][0]['id']
        self.key = ws.change(self.store, self.original, 'import', track_id=self.track, data=encode([2048] * 100))

    def edit(self, key, operation, **fields):
        return ws.change(self.store, key, 'track_devices', self.track, operation=operation, **fields)

    def chain(self, key):
        return ws.reopen(self.store, key)['tracks'][0]['devices']

    def test_legacy_workspace_and_processed_preview_after_reopen(self):
        state = ws.reopen(self.store, self.key)
        del state['tracks'][0]['devices']
        legacy = ws.commit(self.store, state)
        added = self.edit(legacy, 'add', kind='gain')
        node = self.chain(added)[0]
        wet = self.edit(added, 'update', device_id=node['id'], parameters={'gain_db': 6}, bypassed=False)
        reopened = ws.ar.Store(self.store.root)
        self.assertEqual(ws.reopen(reopened, wet)['tracks'][0]['devices'][0]['id'], node['id'])
        dry, processed = ws.preview_track(reopened, wet, self.track)
        self.assertEqual(dry, [0.0625] * 100)
        self.assertGreater(processed[0], dry[0])
        self.assertEqual(ws.preview_track(reopened, legacy, self.track), (dry, dry))

    def test_device_order_bypass_and_earlier_state_are_independent(self):
        first = self.edit(self.key, 'add', kind='gain')
        second = self.edit(first, 'add', kind='compressor')
        gain, compressor = self.chain(second)
        third = self.edit(second, 'update', device_id=gain['id'], parameters={'gain_db': 12}, bypassed=False)
        fourth = self.edit(third, 'update', device_id=compressor['id'],
                           parameters={'threshold_db': -25}, bypassed=False)
        moved = self.edit(fourth, 'move', device_id=compressor['id'], index=0)
        self.assertEqual([node['id'] for node in self.chain(moved)], [compressor['id'], gain['id']])
        self.assertNotEqual(ws.preview_track(self.store, fourth, self.track)[1],
                            ws.preview_track(self.store, moved, self.track)[1])
        bypass = self.edit(moved, 'update', device_id=gain['id'], parameters={'gain_db': 12}, bypassed=True)
        self.assertTrue(self.chain(bypass)[1]['bypassed'])
        self.assertFalse(self.chain(moved)[1]['bypassed'])
        self.assertEqual(len(self.chain(self.edit(bypass, 'remove', device_id=gain['id']))), 1)
        with self.assertRaises(ValueError):
            self.edit(bypass, 'update', device_id=gain['id'], parameters={'gain_db': 50}, bypassed=False)


if __name__ == '__main__':
    unittest.main()
