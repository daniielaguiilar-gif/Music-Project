"""Real native capture and real subprocess interruption with generated audio."""
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from recording import Journal, HEADER, Prepared, cs, journal_path, record, recover, ws

LIB = Path(sys.argv.pop(1)).resolve()


class RecordingChecks(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.store = ws.ar.Store(root.name)
        self.workspace = ws.new(self.store)

    def test_finalized_take_is_idempotent_and_can_play_from_timeline(self):
        with Prepared(self.store, self.workspace, LIB, capacity=8) as session:
            with Journal(self.store, self.workspace) as journal:
                session.command('record')
                session.process(2, [.25, -.5])
                journal.drain(session)
                session.process(2, [.125, .75])
                session.command('finish')
                session.process(1)
                journal.drain(session)
                journal.finish(session.status()['take'])
        take = recover(self.store, journal.key)
        self.assertEqual(take, recover(self.store, journal.key))
        metadata = cs.reopen(self.store, take)
        self.assertEqual((metadata['status'], metadata['frames']), ('finished', 4))
        track = ws.reopen(self.store, self.workspace)['tracks'][0]['id']
        entry = Path(__file__).with_name('recording.py')
        result = subprocess.check_output([sys.executable, str(entry), '--store',
                                          str(self.store.root), 'place',
                                          self.workspace, take, track, '3'], text=True)
        placed = result.splitlines()[0].split()[1]
        with Prepared(self.store, placed, LIB) as session:
            session.command('seek', 3)
            session.command('play')
            self.assertEqual(session.process(4)[1:], ([.25, -.5, .125, .75],) * 2)
        self.assertEqual(ws.validate(self.store, ws.reopen(self.store, self.workspace))['clips'], [])

    def test_process_exit_recovers_complete_prefix_and_ignores_torn_tail(self):
        script = """
import os, sys
from recording import HEADER, Journal, Prepared, ws

with Prepared(ws.ar.Store(sys.argv[1]), sys.argv[2], sys.argv[3], capacity=8) as session:
    with Journal(session.store, session.key) as journal:
        print(journal.key, flush=True)
        session.command('record')
        session.process(2, [.1234567, -.25])
        journal.drain(session)
        os.write(journal.stream.fileno(), HEADER.pack(8, 0) + b'torn')
        os._exit(9)
"""
        process = subprocess.run([sys.executable, '-c', script, str(self.store.root),
                                  self.workspace, str(LIB)], cwd=Path(__file__).parent,
                                 capture_output=True, text=True, check=False)
        self.assertEqual(process.returncode, 9, process.stderr)
        key = process.stdout.strip()
        entry = Path(__file__).with_name('recording.py')
        result = subprocess.check_output([sys.executable, str(entry), '--store',
                                          str(self.store.root), 'recover', key], text=True)
        take = cs.reopen(self.store, result.split()[1])
        self.assertEqual((take['context'], take['status'], take['frames']),
                         (self.workspace, 'interrupted', 2))
        self.assertEqual(self.store.get('capture-originals', take['original'])[56:],
                         struct.pack('<2f', .1234567, -.25))

    def test_recording_controller_drains_final_device_frames(self):
        class GeneratedDevice(Prepared):
            def open_output(self, api, name, block, *, capture=False):
                if not capture:
                    raise AssertionError('controller did not request input')

            def output_active(self):
                return True

            def dispatch_output_events(self):
                self.process(2, [.25, -.5])
                return True

        with patch('recording.Prepared', GeneratedDevice), patch('builtins.print'):
            take = record(self.store, self.workspace, LIB, 'API', 'Duplex', 256, 2)
        state = cs.reopen(self.store, take)
        self.assertEqual((state['frames'], state['status']), (2, 'full'))
        self.assertEqual(self.store.get('capture-originals', state['original'])[56:],
                         struct.pack('<2f', .25, -.5))

    def test_manual_stop_saves_exact_prefix_and_reports_capture_progress(self):
        class GeneratedDevice(Prepared):
            def open_output(self, api, name, block, *, capture=False):
                self.callbacks = 0
                if not capture:
                    raise AssertionError('controller did not request input')

            def output_active(self):
                return True

            def dispatch_output_events(self):
                if self.callbacks > 1:
                    raise AssertionError('recording did not stop after the finish callback')
                value = .25 if self.callbacks == 0 else -.5
                self.process(64, [value] * 64)
                self.callbacks += 1
                return True

        events = []
        with patch('recording.Prepared', GeneratedDevice), patch('builtins.print'):
            take = record(self.store, self.workspace, LIB, 'ASIO', 'Duplex', 64, 441,
                          rate=44100, progress=lambda state, frames: events.append((state, frames)),
                          stop_requested=lambda: True)
        self.assertEqual(events, [('idle', 0), ('recording', 64), ('finished', 64), ('saving', 64)])
        state = cs.reopen(self.store, take)
        self.assertEqual((state['status'], state['frames']), ('finished', 64))
        self.assertEqual(self.store.get('capture-originals', state['original'])[56:],
                         struct.pack('<64f', *([.25] * 64)))

    def test_44100_capture_preserves_original_and_timeline_duration(self):
        with Prepared(self.store, self.workspace, LIB, capacity=441, rate=44100) as session:
            with Journal(self.store, self.workspace, 44100) as journal:
                session.command('record')
                self.assertTrue(session.process(441, [.25] * 441)[0])
                journal.drain(session)
                journal.finish(session.status()['take'])
        key = recover(self.store, journal.key)
        take = cs.reopen(self.store, key)
        self.assertEqual((take['rate'], take['frames']), (44100, 441))
        self.assertEqual(self.store.get('capture-originals', take['original'])[56:],
                         struct.pack('<441f', *([.25] * 441)))
        from placement import attach
        track = ws.reopen(self.store, self.workspace)['tracks'][0]['id']
        placed, _ = attach(self.store, self.workspace, key, track, 480)
        with Prepared(self.store, placed, LIB, rate=44100) as session:
            session.command('seek', 480)
            session.command('play')
            self.assertEqual(session.process(442)[1], [.25] * 441 + [0])
            self.assertEqual(session.status()['position'], 960)
        with Prepared(self.store, placed, LIB) as session:
            session.command('seek', 480)
            session.command('play')
            self.assertEqual(session.process(481)[1], [.25] * 480 + [0])

    def test_complete_corrupted_block_is_rejected(self):
        with Prepared(self.store, self.workspace, LIB) as session:
            with Journal(self.store, self.workspace) as journal:
                session.command('record')
                session.process(1, [.25])
                journal.drain(session)
        path = journal_path(self.store, journal.key)
        data = path.read_bytes()
        path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, 'checksum'):
            recover(self.store, journal.key)


if __name__ == '__main__':
    unittest.main()
