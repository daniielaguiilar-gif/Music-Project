"""Generated source-routing checks for the unified Arrangement capture entry point."""
import unittest
from unittest.mock import Mock

from record_from import SOURCES, dispatch


class RecordFromChecks(unittest.TestCase):
    def test_sources_are_explicit_and_dispatch_to_existing_safe_paths(self):
        editor = Mock()
        for source, _, _ in SOURCES:
            dispatch(editor, source)
        editor.midi_transport.assert_called_once_with('Record')
        editor.open_arrangement_capture.assert_any_call('Record audio')
        editor.open_arrangement_capture.assert_any_call('Record computer output')
        editor.capture_internal_mix.assert_called_once_with()

    def test_unknown_source_is_rejected_without_starting_capture(self):
        editor = Mock()
        with self.assertRaisesRegex(ValueError, 'Choose a recording source'):
            dispatch(editor, 'unknown')
        self.assertFalse(editor.mock_calls)


if __name__ == '__main__':
    unittest.main()
