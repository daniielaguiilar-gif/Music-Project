"""Cross-device note directories and shared-folder exchange."""
import json
from pathlib import Path
import re
import shutil
import tempfile

ID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
FORMATS = {'audio': {'wav', 'm4a', 'mp3', 'flac'}, 'voice': {'wav', 'm4a', 'mp3'},
           'video': {'mov', 'mp4', 'm4v'}, 'file': {'pdf', 'txt', 'md', 'png', 'jpg', 'jpeg'}}


def read_note(directory):
    if not ID.fullmatch(directory.name) or directory.is_symlink():
        raise ValueError('invalid note directory')
    manifest = directory / 'note.json'
    if manifest.is_symlink() or manifest.stat().st_size > 1024 * 1024:
        raise ValueError('invalid note manifest')
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data['id'] != directory.name:
        raise ValueError('invalid note identity')
    validate_note(data)
    for item in data['attachments']:
        path = directory / item['file']
        if not path.is_file() or path.is_symlink():
            raise ValueError('incomplete note attachment')
    return data


def validate_note(data):
    if not ID.fullmatch(data['id']) or any(not isinstance(data[key], str) for key in ('title', 'text', 'created')):
        raise ValueError('invalid note')
    room = data.get('room')
    if room is not None and (not ID.fullmatch(room) or room == data['id']):
        raise ValueError('invalid room')
    anchor = data.get('anchor')
    if anchor is not None:
        if (not room or not ID.fullmatch(anchor['item']) or not ID.fullmatch(anchor['attachment'])
                or type(anchor['milliseconds']) is not int or not 0 <= anchor['milliseconds'] <= 86400000):
            raise ValueError('invalid timestamp anchor')
    if not data['attachments'] and not data['text'].strip():
        raise ValueError('Add text or an attachment')
    seen = set()
    for item in data['attachments']:
        extension = Path(item['file']).suffix[1:]
        if (not ID.fullmatch(item['id']) or extension not in FORMATS.get(item['kind'], ())
                or item['file'] != f'{item["id"]}.{extension}' or item['file'] in seen):
            raise ValueError('invalid note attachment')
        seen.add(item['file'])


def list_notes(root):
    root.mkdir(parents=True, exist_ok=True)
    notes = []
    for directory in root.iterdir():
        if directory.is_dir() and ID.fullmatch(directory.name):
            try:
                notes.append(read_note(directory))
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return sorted(notes, key=lambda note: note['created'], reverse=True)


def publish(root, note, media):
    root.mkdir(parents=True, exist_ok=True)
    validate_note(note)
    destination = root / note['id']
    if destination.exists():
        raise FileExistsError('This note already exists')
    with tempfile.TemporaryDirectory(dir=root, prefix='.notes-') as temporary:
        stage = Path(temporary) / note['id']
        stage.mkdir()
        for item in note['attachments']:
            source = media[item['file']]
            if isinstance(source, bytes):
                (stage / item['file']).write_bytes(source)
            else:
                shutil.copyfile(source, stage / item['file'])
        (stage / 'note.json').write_text(json.dumps(note, ensure_ascii=False), encoding='utf-8')
        read_note(stage)
        stage.rename(destination)


def exchange(local, shared):
    if local.resolve() == shared.resolve():
        raise ValueError('Choose a separate cloud-backed folder')
    results = []
    for source, target in ((local, shared), (shared, local)):
        count = 0
        for note in list_notes(source):
            if not (target / note['id']).exists():
                media = {item['file']: source / note['id'] / item['file'] for item in note['attachments']}
                publish(target, note, media)
                count += 1
        results.append(count)
    return tuple(results)


