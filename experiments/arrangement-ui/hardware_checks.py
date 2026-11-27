"""Generated tests for visual mappings and the audition processors."""
import math
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from workflow import ws
from hardware import MappingPanel
from effect_test import fixture, process


def rms(samples):
    return math.sqrt(sum(value * value for value in samples) / len(samples))


class HardwareChecks(unittest.TestCase):
    def test_audition_processors_change_the_expected_measurement(self):
        dry = fixture()
        flat = process(dry, 0, 0, 0)
        self.assertLess(max(abs(a - b) for a, b in zip(dry, flat)), 1e-12)
        self.assertGreater(rms(process(dry, 6, 0, 0)), 1.5 * rms(dry))
        self.assertLess(rms(process(dry, 0, 0, -24)), .65 * rms(dry))
        high, low = ([math.sin(math.tau * hz * t / 48000) * .1 for t in range(4800)]
                     for hz in (3200, 180))
        self.assertGreater(rms(process(high, 0, 12, 0)) / rms(high),
                           2 * rms(process(low, 0, 12, 0)) / rms(low))

    def test_fixed_controls_route_pitch_bend_to_their_assigned_targets(self):
        with TemporaryDirectory() as directory:
            store = ws.ar.Store(directory)
            initial = ws.change(store, ws.new(store), 'add_track', name='Audio 2')
            state = ws.reopen(store, initial)
            first, second = [track['id'] for track in state['tracks']]
            panel = MappingPanel.__new__(MappingPanel)
            panel.profile = Mock()
            panel.profile.get.return_value = 'Tascam Model 12'
            panel.active_port = 'MIDIIN2'
            panel.visual_pending = (panel.panel_key('1'), '1', first)
            panel.controls, panel.previous, panel.preview, panel.indicators, panel.bindings = {}, {}, {}, {}, {}
            panel.preview_key = None
            panel.pending = None
            panel.status, panel.panel_detail, panel.editor = Mock(), Mock(), Mock()
            panel.editor.state, panel.editor.key, panel.editor.recording = state, initial, None
            panel.editor.track.get.return_value = second
            panel.handle_message(0x4000E0)
            panel.handle_message(0x2000E0)
            self.assertEqual(panel.preview, {first: 4096 / 16383})
            volume = panel.preview[first]
            edited = ws.change(store, initial, 'track_volumes', volumes=panel.preview)
            self.assertEqual([t['volume'] for t in ws.reopen(store, edited)['tracks']], [volume, 1])
            self.assertEqual([t['volume'] for t in ws.reopen(store, initial)['tracks']], [1, 1])
            panel.visual_pending = (panel.panel_key('2'), '2', 'Test EQ high shelf')
            panel.handle_message(0x0100E1)
            panel.handle_message(0x4000E1)
            panel.editor.effect_test.set_control.assert_called_once_with('Test EQ high shelf', 8192 / 16383)


if __name__ == '__main__':
    unittest.main()
