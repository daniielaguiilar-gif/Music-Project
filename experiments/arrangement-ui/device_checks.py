"""Generated track and persistence coverage for the device workspace."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import workspace as ws
from arrangement_view import foreground, lane_tint, ruler_ticks
from mixer_overlay import format_volume, rail_position, volume_from_db
from devices import CATALOG, FAMILIES, STAGES
from midi_regions import length_in_frames
from slice import encode
from step_pattern import midi_data, pattern_origin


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

    def test_panel_catalog_settings_are_persistent_and_skip_preview(self):
        self.assertEqual(len(FAMILIES), 4)
        for family in FAMILIES[1:]:
            kind = next(key for key, spec in CATALOG.items() if spec.family == family and key not in STAGES)
            added = self.edit(self.key, 'add', kind=kind)
            self.assertEqual(self.chain(added)[0]['type'], kind)
            self.assertEqual(*ws.preview_track(self.store, added, self.track))

    def test_ruler_tempo_and_midi_regions_preserve_audio_positions(self):
        events = bytes.fromhex('00 FF 51 03 09 27 C0 00 90 3C 40 83 60 3C 00 00 FF 2F 00')
        midi = bytes.fromhex('4D546864 00000006 0000 0001 01E0 4D54726B') + len(events).to_bytes(4, 'big') + events
        self.assertEqual(length_in_frames(midi, ws.ar.RATE), 28800)
        with self.assertRaises(ValueError):
            length_in_frames(midi[:-1], ws.ar.RATE)
        imported = ws.change(self.store, self.key, 'import_midi', data=midi, name='test.mid',
                             track_id=self.track, position=24000)
        state = ws.reopen(self.store, imported)
        region, = state['midi_clips']
        self.assertEqual(self.store.get('midi-media', region['media']), midi)
        moved = ws.change(self.store, imported, 'move', region['id'], position=48000)
        tempo = ws.change(self.store, moved, 'tempo', bpm=90)
        color = ws.change(self.store, tempo, 'track_controls', self.track, color=ws.TRACK_COLORS[3])
        saved = ws.reopen(self.store, color)
        self.assertEqual(saved['tracks'][0]['color'], ws.TRACK_COLORS[3])
        self.assertEqual(saved['tempo'], 90)
        self.assertEqual(saved['midi_clips'][0]['position'], 48000)
        self.assertEqual(saved['arrangement'], state['arrangement'])
        self.assertEqual(len(ws.effective(self.store, color)['clips']), 1)
        self.assertEqual(list(ruler_ticks(96000, 400, 'Beats', 120))[1], (24000, '1.2', True))
        self.assertEqual(list(ruler_ticks(96000, 400, 'Beats', 60))[1], (48000, '1.2', True))
        self.assertEqual(list(ruler_ticks(96000, 400, 'Time', 60))[1], (24000, '0.5s', False))
        quarter = list(ruler_ticks(48000, 400, 'Beats', 120, 'Quarter beats'))
        self.assertEqual(quarter[1], (6000, '', False))
        self.assertEqual(quarter[4], (24000, '1.2', True))

    def test_playground_pattern_transfer_keeps_the_draft_source_and_project_history(self):
        midi_track = ws.change(self.store, self.key, 'add_track', name='MIDI 1', kind='midi')
        target = ws.reopen(self.store, midi_track)['tracks'][-1]['id']
        steps = {(1, 1), (2, 5), (3, 9)}
        origin = pattern_origin(steps, 120)
        source = midi_data(steps, 120)
        transferred = ws.change(self.store, midi_track, 'import_midi', track_id=target,
                                position=24000, name='Playground step sketch', data=source, origin=origin)
        self.assertNotIn('midi_clips', ws.reopen(self.store, midi_track))
        region, = ws.reopen(self.store, transferred)['midi_clips']
        self.assertEqual(region['origin'], origin)
        self.assertEqual(region['position'], 24000)
        self.assertEqual(self.store.get('midi-media', region['media']), source)
        self.assertEqual(region['length'], length_in_frames(source, ws.ar.RATE))
        self.assertEqual(ws.reopen(ws.ar.Store(self.store.root), transferred)['midi_clips'][0], region)
        invalid = ws.reopen(self.store, transferred)
        invalid['midi_clips'][0]['origin']['steps'] = [[4, 1]]
        with self.assertRaises(ValueError):
            ws.commit(self.store, invalid)

    def test_remove_track_keeps_original_media_and_previous_revision(self):
        legacy = ws.reopen(self.store, self.key)
        del legacy['tracks'][0]['type']
        key = ws.commit(self.store, legacy)
        key = ws.change(self.store, key, 'add_track', name='MIDI 1', kind='midi')
        state = ws.reopen(self.store, key)
        clip = ws.validate(self.store, state)['clips'][0]
        removed = ws.change(self.store, key, 'remove_track', self.track)
        state = ws.reopen(self.store, removed)
        self.assertEqual([track['type'] for track in state['tracks']], ['midi'])
        self.assertEqual(state['parent'], key)
        self.assertEqual(ws.validate(self.store, state)['clips'], [])
        self.assertEqual(self.store.get('media', clip['media']), encode([2048] * 100))
        empty = ws.change(self.store, removed, 'remove_track', state['tracks'][0]['id'])
        self.assertEqual(ws.reopen(self.store, empty)['tracks'], [])

    def test_track_color_and_precise_fader_persist(self):
        self.assertEqual(foreground('#ffffff'), '#000000')
        self.assertEqual(foreground('#111111'), '#ffffff')
        self.assertEqual(lane_tint('#ee2222'), '#3d2932')
        volume = volume_from_db('-12.34')
        self.assertEqual(format_volume(volume), '-12.34')
        self.assertEqual(volume_from_db('-inf'), 0)
        for value in ('1', '-121', 'NaN'):
            with self.assertRaises(ValueError):
                volume_from_db(value)
        key = ws.change(self.store, self.key, 'track_controls', self.track,
                        color='#ee2222', volume=volume)
        track = ws.reopen(self.store, key)['tracks'][0]
        self.assertEqual((track['color'], track['volume']), ('#ee2222', volume))
        self.assertEqual(rail_position(0, 900), 274)
        self.assertEqual(rail_position(1, 900), 872)


if __name__ == '__main__':
    unittest.main()
