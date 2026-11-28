"""Generated fixtures for rooms, timestamp anchors, and output captures."""
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4
import wave

from workflow import ar, ws
from desktop_capture import duration_ms, timeline_audio, waveform_peaks
from note_exchange import exchange, list_notes, publish


def attachment(kind, extension):
    id = str(uuid4())
    return {'id': id, 'kind': kind, 'file': f'{id}.{extension}'}


def item(attachments, **fields):
    return {'id': str(uuid4()), 'created': '2026-11-27T00:00:00Z',
            'title': 'Fixture', 'text': '', 'attachments': attachments, **fields}


class NotesChecks(unittest.TestCase):
    def test_timestamp_comment_preserves_media_and_identity_through_sync(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            local, shared, other = [root / name for name in ('local', 'shared', 'other')]
            main_media = attachment('audio', 'wav')
            room = item([main_media])
            publish(local, room, {main_media['file']: b'original capture'})
            anchor = {'item': room['id'], 'attachment': main_media['id'], 'milliseconds': 721}
            voice, video = attachment('voice', 'wav'), attachment('video', 'mp4')
            comment = item([voice, video], room=room['id'], anchor=anchor)
            publish(local, comment, {voice['file']: b'voice', video['file']: b'video'})
            general = item([], room=room['id'])
            general['text'] = 'A general thought'
            publish(local, general, {})
            self.assertEqual(exchange(local, shared), (3, 0))
            self.assertEqual(exchange(other, shared), (0, 3))
            self.assertEqual(exchange(other, shared), (0, 0))
            observed = {note['id']: note for note in list_notes(other)}
            self.assertEqual(observed[comment['id']]['anchor'], anchor)
            self.assertNotIn('anchor', observed[general['id']])
            self.assertEqual((other / comment['id'] / video['file']).read_bytes(), b'video')

    def test_stereo_output_capture_import_retains_original(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'source.wav'
            with wave.open(str(path), 'wb') as audio:
                audio.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
                audio.writeframes(struct.pack('<882h', *([1000, 3000] * 441)))
            self.assertEqual(duration_ms(path, root / 'not-required.exe'), 10)
            self.assertEqual(waveform_peaks(path, 4), [3000 / 32768] * 4)
            converted = timeline_audio(path)
            self.assertEqual(ar.audio(converted), [2000] * 480)
            store = ar.Store(root / 'store')
            key = ws.new(store)
            track = ws.reopen(store, key)['tracks'][0]['id']
            capture = store.put('source-captures', path.read_bytes())
            imported = ws.change(store, key, 'import', track_id=track, data=converted, capture=capture)
            clip = ws.effective(store, imported)['clips'][0]
            self.assertEqual(clip['capture'], capture)
            self.assertEqual(store.get('source-captures', capture), path.read_bytes())


if __name__ == '__main__':
    unittest.main()
