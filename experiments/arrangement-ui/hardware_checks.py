"""Generated tests for visual mappings and the audition processors."""
import math
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from workflow import ws
from hardware import MappingPanel
from effect_test import fixture, process
from panel_layouts import LAYOUTS
from front_panels import PANELS
from mininova_rows import FIRST_ROW, PROFILE, ROWS
from windows_app import WindowsEditor
from audio_routes import audio_devices, audio_preferences


def rms(samples):
    return math.sqrt(sum(value * value for value in samples) / len(samples))


class AudioRouteChecks(unittest.TestCase):
    def test_monitor_output_and_duplex_input_are_separate(self):
        report = ('API: ASIO\nInput devices\n  0: Model Mixer ASIO\n'
                  'Output devices\n  0: Model Mixer ASIO\n'
                  'API: Windows Audio\nInput devices\n  0: Microphone\n'
                  'Output devices\n  0: Display (NVIDIA High Definition Audio)\n')
        routes = audio_devices(report)
        self.assertEqual(routes['input'], [('ASIO', 'Model Mixer ASIO')])
        self.assertIn(('Windows Audio', 'Display (NVIDIA High Definition Audio)'), routes['output'])
        old = ['ASIO', 'Model Mixer ASIO', 64, 44100]
        self.assertEqual(audio_preferences(old), {'input': tuple(old), 'output': tuple(old)})
        monitor = ['Windows Audio', 'Display (NVIDIA High Definition Audio)', 256, 48000]
        self.assertEqual(audio_preferences({'input': old, 'output': monitor}),
                         {'input': tuple(old), 'output': tuple(monitor)})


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

    def test_mininova_reuses_cc_across_rows_and_accepts_learned_selector_positions(self):
        panel = MappingPanel.__new__(MappingPanel)
        panel.profile = Mock()
        panel.profile.get.return_value = PROFILE
        panel.active_port = 'MiniNova'
        panel.visual_pending = panel.pending = panel.selector_pending = None
        panel.controls, panel.previous, panel.bindings, panel.selector_bindings = {}, {}, {}, {}
        panel.active_rows = {'MiniNova': FIRST_ROW}
        panel.editor, panel.status, panel.panel_detail = Mock(), Mock(), Mock()
        panel.perform_row, panel.row_status, panel.draw_panel = Mock(), Mock(), Mock()
        panel.editor.recording = None
        panel.editor.safe.side_effect = lambda event: None
        panel.apply_visual = Mock()
        for row, target in [(FIRST_ROW, 'Test input gain'), ('Filter', 'Test EQ high shelf')]:
            panel.active_rows['MiniNova'] = row
            panel.visual_pending = panel.panel_key('Tweak 1'), 'Tweak 1', target
            panel.handle_message(0x4014B0)
        self.assertEqual(len(panel.controls), 2)
        panel.handle_message(0x2014B0)
        self.assertEqual(panel.apply_visual.call_args.args[0]['target'], 'Test EQ high shelf')
        # A learned selector value changes the active row before another knob moves.
        import json
        panel.selector_bindings[json.dumps(['MiniNova', 'CC', 1, 70, 0])] = FIRST_ROW
        panel.handle_message(0x0046B0)
        self.assertEqual(panel.active_rows['MiniNova'], FIRST_ROW)
        panel.handle_message(0x5014B0)
        self.assertEqual(panel.apply_visual.call_args.args[0]['target'], 'Test input gain')
        self.assertEqual([len(labels) for labels in ROWS.values()], [4] * 6)
        self.assertEqual(ROWS['Filter envelope'][-1], 'Amount')
        self.assertEqual(ROWS['Amp envelope'][-1], 'Release')

    def test_perform_matrix_rows_are_clickable(self):
        panel = MappingPanel.__new__(MappingPanel)
        panel.panel = Mock()
        panel.active_port = 'MiniNova MIDI'
        panel.active_rows = {panel.active_port: 'Filter envelope'}
        panel.row_tags = {}
        panel.perform_row, panel.choose_row = Mock(), Mock()
        panel.draw_perform_matrix(lambda *points: points, 'font')
        self.assertEqual(list(panel.row_tags.values()), list(ROWS))
        panel.panel.gettags.return_value = ('perform-row-3',)
        panel.click_panel(None)
        panel.perform_row.set.assert_called_once_with('Filter envelope')
        panel.choose_row.assert_called_once()

    def test_two_mcu_ports_share_transport_and_release_does_not_retrigger(self):
        panel = MappingPanel.__new__(MappingPanel)
        panel.active_port = 'MIDIIN2 (Model 12 MIDI)'
        panel.visual_pending = panel.pending = None
        panel.controls, panel.previous, panel.bindings = {}, {}, {}
        panel.status, panel.editor = Mock(), Mock()
        panel.editor.safe.side_effect = lambda call: call()
        tascam = 'MIDIIN2 (Model 12 MIDI)', 'Tascam Model 12'
        keylab = 'KeyLab Essential DAW', 'Arturia KeyLab 49'
        panel.handle_message(0x7F5E90, *tascam)
        panel.handle_message(0x7F5E90, *tascam)
        panel.handle_message(0x005E90, *tascam)
        panel.handle_message(0x7F5E90, *keylab)
        panel.handle_message(0x7F5B90, *keylab)
        panel.handle_message(0x7F5F90, *tascam)
        self.assertEqual([call.args[0] for call in panel.editor.midi_transport.call_args_list],
                         ['Play / Pause', 'Play / Pause', 'Rewind', 'Record'])

    def test_shared_transport_pause_seek_and_stop_recording(self):
        editor = Mock()
        editor.recording = None
        editor.content_end = 480000
        editor.transport.status.return_value = {'playing': True, 'position': 300000}
        WindowsEditor.midi_transport(editor, 'Play / Pause')
        editor.transport.command.assert_called_once_with('pause')
        WindowsEditor.midi_transport(editor, 'Rewind')
        editor.seek_frame.set.assert_called_once_with('60000')
        editor.seek.assert_called_once()
        editor.state = {'tempo': 120}
        WindowsEditor.midi_transport(editor, 'Nearest bar')
        self.assertEqual(editor.seek_frame.set.call_args.args, ('288000',))
        WindowsEditor.midi_transport(editor, 'Go to end')
        self.assertEqual(editor.seek_frame.set.call_args.args, ('480000',))
        WindowsEditor.midi_transport(editor, 'Record')
        editor.start_recording.assert_called_once()
        editor.recording = object()
        editor.record_stop_file = object()
        WindowsEditor.midi_transport(editor, 'Stop')
        editor.request_recording_stop.assert_called_once_with(editor.record_stop_file)

    def test_learned_control_targets_specific_live_device(self):
        panel = MappingPanel.__new__(MappingPanel)
        panel.editor, panel.panel_detail, panel.profile = Mock(), Mock(), Mock()
        panel.active_port = 'MiniNova MIDI'
        panel.indicators = {}
        target = 'effect:track-id:device-id'
        control = {'target': target, 'label': 'Tweak 1', 'midi': [panel.active_port, 'CC', 1, 20]}
        panel.apply_visual(control, .75)
        panel.editor.queue_midi_effect.assert_called_once_with(target, .75)

    def test_profiles_contain_unique_controls(self):
        for name, groups in LAYOUTS.items():
            controls = [label for _, row in groups for label, _, _ in row]
            self.assertEqual(len(controls), len(set(controls)), name)
        tascam = {label for _, row in LAYOUTS['Tascam Model 12'] for label, _, _ in row}
        self.assertTrue({'Gain 1', 'EQ low 9/10', '7/8', 'Record', 'Main mute'} <= tascam)
        for profile, groups in LAYOUTS.items():
            labels = {label for _, row in groups for label, _, _ in row}
            panel = PANELS[profile]
            self.assertEqual(labels, set(panel.controls))
            self.assertFalse(any(label.startswith('Key ') for label in labels))
            positions = [(x, y) for x, y, _ in panel.controls.values()]
            self.assertEqual(len(set(positions)), len(labels))
            self.assertTrue(all(0 < x < panel.width and 0 < y < panel.height for x, y in positions))

    def test_layout_follows_device_sections(self):
        mixer = PANELS['Tascam Model 12'].controls
        self.assertEqual(mixer['Gain 3'][0], mixer['3'][0])
        self.assertLess(mixer['Gain 3'][1], mixer['EQ high 3'][1])
        self.assertLess(mixer['EQ high 3'][1], mixer['3'][1])
        self.assertGreater(mixer['Stop'][0], mixer['9/10'][0])
        mini = PANELS['Novation MiniNova'].controls
        self.assertLess(mini['Data'][0], mini['Filter'][0])
        self.assertLess(mini['Tweak 1'][1], mini['Pad 1'][1])
        keylab = PANELS['Arturia KeyLab 49'].controls
        self.assertLess(keylab['Pad 1'][0], keylab['Stop'][0])
        self.assertLess(keylab['Stop'][0], keylab['Encoder 1'][0])
        self.assertEqual(keylab['Encoder 1'][0], keylab['1'][0])
        self.assertLess(keylab['Encoder 1'][1], keylab['1'][1])


if __name__ == '__main__':
    unittest.main()
