"""Verify the Windows implementation against the Swift fixture in both directions."""
from pathlib import Path
import sys
from uuid import uuid4

from note_exchange import list_notes, publish

root = Path(sys.argv[1])
if sys.argv[2] == 'write':
    aid = str(uuid4())
    item = {'id': aid, 'kind': 'voice', 'file': aid + '.wav'}
    note = {'id': str(uuid4()), 'created': '2026-11-27T00:00:00Z',
            'title': 'Windows fixture', 'text': 'Windows to iPhone', 'attachments': [item]}
    publish(root / 'shared', note, {item['file']: b'Windows voice'})
else:
    notes = list_notes(root / 'shared')
    assert {note['title'] for note in notes} == {'iPhone fixture', 'Windows fixture'}
    ios = next(note for note in notes if note['title'] == 'iPhone fixture')
    assert ios['text'] == 'Cross-device note'
    assert (root / 'shared' / ios['id'] / ios['attachments'][0]['file']).read_bytes() == b'RIFF'
