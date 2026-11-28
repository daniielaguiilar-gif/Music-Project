"""Exercise editor transport handlers without a display or an audio device."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from workflow import Editor, WorkflowEditor, ar, ws
from slice import encode

LIBRARY = Path(sys.argv.pop(1)).resolve()


class TransportChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        editor = WorkflowEditor.__new__(WorkflowEditor)
        self.editor = editor
        editor.store = ar.Store(folder.name)
        self.empty = ws.new(editor.store)
        track = ws.reopen(editor.store, self.empty)['tracks'][0]['id']
        editor.key = ws.change(editor.store, self.empty, 'import', track_id=track,
                               data=encode([1000, 2000, 3000, 4000] * 500))
        editor.transport_library = LIBRARY
        editor.output_config = None
        editor.transport = editor.transport_timer = None
        editor.root = Mock()
        editor.transport_status = Mock()
        editor.seek_frame = Mock()
        self.addCleanup(editor.reset_transport)

    def test_native_samples_seek_and_priority_stop(self):
        editor = self.editor
        editor.seek_frame.get.return_value = '2'
        editor.seek()
        editor.transport_status.config.assert_called_with(text='Simulated audio • Stopped • Frame 2')
        editor.play()
        editor.transport_status.config.assert_called_with(text='Simulated audio • Playing • Frame 3')
        self.assertEqual(editor.process_transport(1), ([4000/32768], [4000/32768]))
        timer = editor.transport_timer
        editor.play()
        editor.root.after.assert_called_once()
        editor.stop()
        editor.root.after_cancel.assert_called_once_with(timer)
        editor.transport_status.config.assert_called_with(text='Simulated audio • Stopped • Frame 0')
        self.assertEqual(editor.process_transport(1), ([0.0], [0.0]))

    def test_scheduled_playback_reaches_end(self):
        editor = self.editor
        editor.play()
        for _ in range(3):
            _, callback = editor.root.after.call_args.args
            callback()
        self.assertIsNone(editor.transport_timer)
        editor.transport_status.config.assert_called_with(text='Simulated audio • Stopped • Frame 2000')
        self.assertEqual(editor.root.after.call_count, 3)

    def test_reopening_snapshot_cancels_and_releases_old_transport(self):
        editor = self.editor
        editor.forward = []
        editor.play()
        previous = editor.transport
        pending = editor.transport_timer
        with patch.object(Editor, 'refresh') as refresh:
            editor.open_key(self.empty)
            refresh.assert_called_once()
        editor.root.after_cancel.assert_called_once_with(pending)
        self.assertIsNone(previous.handle)
        self.assertIsNone(editor.transport)
        editor.play()
        self.assertEqual(editor.transport.key, self.empty)
        self.assertIsNone(editor.transport_timer)
        editor.transport_status.config.assert_called_with(text='Simulated audio • Stopped • Frame 0')

    def test_device_mode_only_polls_and_releases_disconnected_output(self):
        editor = self.editor
        editor.output_config = ('API', 'Stereo', 256)
        session = Mock()
        session.output_active.side_effect = [True, False]
        session.status.side_effect = [None, {'position': 256, 'playing': True, 'failed': False}]
        with patch('workflow.Prepared', return_value=session):
            editor.play()
        session.open_output.assert_called_once_with('API', 'Stereo', 256)
        session.command.assert_called_once_with('play')
        editor.stop()
        session.command.assert_called_with('stop')
        for _ in range(2):
            _, callback = editor.root.after.call_args.args
            callback()
        session.process.assert_not_called()
        session.close.assert_called_once()
        self.assertIsNone(editor.transport_timer)
        self.assertIsNone(editor.transport)
        editor.transport_status.config.assert_called_with(
            text='Audio output disconnected • Press Play to reconnect')

    def test_missing_output_backend_does_not_fall_back_to_simulation(self):
        editor = self.editor
        editor.output_config = ('API', 'Stereo', 256)
        with self.assertRaisesRegex(RuntimeError, 'built without native output'):
            editor.play()
        self.assertIsNone(editor.transport)
        editor.root.after.assert_not_called()
        editor.transport_status.config.assert_called_with(text='Audio output unavailable')


if __name__ == '__main__':
    unittest.main()
