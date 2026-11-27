"""Windows Notes workspace and the shared iOS note directory format."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import tkinter as tk
from tkinter import filedialog, ttk
from uuid import uuid4

ID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
FORMATS = {'audio': {'wav', 'm4a', 'mp3', 'flac'}, 'voice': {'wav', 'm4a', 'mp3'},
           'video': {'mov', 'mp4', 'm4v'}}


def read_note(directory):
    if not ID.fullmatch(directory.name) or directory.is_symlink():
        raise ValueError('invalid note directory')
    manifest = directory / 'note.json'
    if manifest.is_symlink() or manifest.stat().st_size > 1024 * 1024:
        raise ValueError('invalid note manifest')
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data['id'] != directory.name or not data['attachments']:
        raise ValueError('incomplete note')
    if any(not isinstance(data[key], str) for key in ('title', 'text', 'created')):
        raise ValueError('invalid note text')
    seen = set()
    for item in data['attachments']:
        extension = Path(item['file']).suffix[1:]
        if (not ID.fullmatch(item['id']) or extension not in FORMATS.get(item['kind'], ())
                or item['file'] != f'{item["id"]}.{extension}' or item['file'] in seen):
            raise ValueError('invalid note attachment')
        path = directory / item['file']
        if not path.is_file() or path.is_symlink():
            raise ValueError('incomplete note attachment')
        seen.add(item['file'])
    return data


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
    if not ID.fullmatch(note['id']):
        raise ValueError('invalid note ID')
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


class DesktopNotes:
    def __init__(self, editor):
        self.editor = editor
        self.root = editor.store.root.parent / 'Notes'
        self.config = self.root.parent / 'notes-folder.txt'
        self.window = tk.Toplevel(editor.root)
        self.window.title('Music Project | Notes')
        self.window.geometry('790x520')
        self.media = []
        self.entries = []
        self.diagnostic = None
        bar = ttk.Frame(self.window, padding=8)
        bar.pack(fill='x')
        ttk.Button(bar, text='Choose shared Notes folder', command=lambda: editor.safe(self.choose)).pack(side='left')
        ttk.Button(bar, text='Sync notes', command=lambda: editor.safe(self.sync)).pack(side='left', padx=6)
        self.status = ttk.Label(bar)
        self.status.pack(side='left', padx=6)
        body = ttk.Panedwindow(self.window, orient='horizontal')
        body.pack(fill='both', expand=True, padx=8, pady=8)
        saved, draft = ttk.Frame(body, padding=6), ttk.Frame(body, padding=6)
        body.add(saved, weight=1); body.add(draft, weight=2)
        self.listing = tk.Listbox(saved, exportselection=False)
        self.listing.pack(fill='both', expand=True)
        self.listing.bind('<<ListboxSelect>>', lambda _: editor.safe(self.show_note))
        self.detail = ttk.Label(saved, wraplength=235, justify='left')
        self.detail.pack(fill='x', pady=6)
        self.attachments = ttk.Frame(saved)
        self.attachments.pack(fill='x')
        ttk.Label(draft, text='New note').pack(anchor='w')
        self.title = ttk.Entry(draft)
        self.title.pack(fill='x', pady=6)
        self.text = tk.Text(draft, height=7, wrap='word')
        self.text.pack(fill='x')
        for kind in FORMATS:
            ttk.Button(draft, text='Add ' + kind,
                       command=lambda value=kind: editor.safe(lambda: self.choose_media(value))).pack(anchor='w', pady=(5, 0))
        ttk.Button(draft, text='Attach last recording', command=lambda: editor.safe(self.add_last)).pack(anchor='w', pady=(5, 0))
        self.draft_files = ttk.Label(draft, wraplength=350)
        self.draft_files.pack(fill='x', pady=6)
        ttk.Button(draft, text='Save note', command=lambda: editor.safe(self.save)).pack(anchor='w')
        self.reload()

    def choose(self):
        name = filedialog.askdirectory(parent=self.window, mustexist=True)
        if name:
            folder = Path(name)
            if folder.resolve() == self.root.resolve():
                raise ValueError('Choose a separate cloud-backed folder')
            self.config.write_text(str(folder), encoding='utf-8')
            self.sync()

    def sync(self):
        if not self.config.exists():
            raise ValueError('Choose a shared Notes folder first')
        folder = Path(self.config.read_text(encoding='utf-8'))
        if not folder.is_dir():
            raise ValueError('Shared folder is unavailable')
        sent, received = exchange(self.root, folder)
        self.reload()
        self.status.config(text=f'Sent {sent} · received {received}')

    def choose_media(self, kind):
        path = filedialog.askopenfilename(parent=self.window,
                                          filetypes=[(kind.capitalize(), ' '.join('*.' + ext for ext in sorted(FORMATS[kind])))])
        if path:
            source = Path(path)
            self.add(kind, source.suffix[1:].lower(), source, source.name)

    def add_last(self):
        if self.editor.last_note_audio is None:
            raise ValueError('Record audio in Arrangement first')
        source, self.diagnostic = self.editor.last_note_audio
        self.add('audio', 'wav', source, 'Last arrangement recording')

    def add(self, kind, ext, source, name):
        if ext not in FORMATS[kind]:
            raise ValueError('Unsupported attachment format')
        self.media.append((kind, ext, source, name))
        self.draft_files.config(text=' · '.join(item[3] for item in self.media))

    def save(self):
        if not self.media:
            raise ValueError('Add an audio, voice or video attachment first')
        note = {'id': str(uuid4()), 'created': datetime.now(timezone.utc).isoformat(),
                'title': self.title.get().strip() or 'Untitled note', 'text': self.text.get('1.0', 'end-1c'),
                'attachments': []}
        if self.diagnostic is not None:
            note['diagnostic'] = self.diagnostic
        contents = {}
        for kind, ext, src, _ in self.media:
            attachment_id = str(uuid4())
            name = f'{attachment_id}.{ext}'
            note['attachments'].append({'id': attachment_id, 'kind': kind, 'file': name})
            contents[name] = src
        publish(self.root, note, contents)
        self.title.delete(0, 'end')
        self.text.delete('1.0', 'end')
        self.media.clear()
        self.diagnostic = None
        self.draft_files.config(text='')
        self.reload()
        if self.config.exists():
            self.sync()

    def reload(self):
        self.entries = list_notes(self.root)
        self.listing.delete(0, 'end')
        for note in self.entries:
            self.listing.insert('end', note['title'])

    def show_note(self):
        selected = self.listing.curselection()
        if not selected:
            return
        note = self.entries[selected[0]]
        diagnostic = note.get('diagnostic')
        details = note['text']
        if diagnostic:
            details += f'\n\n{diagnostic["route"]} · ch {diagnostic["channel"]} · {diagnostic["rate"]} Hz'
        self.detail.config(text=details.strip())
        for widget in self.attachments.winfo_children():
            widget.destroy()
        for item in note['attachments']:
            path = self.root / note['id'] / item['file']
            ttk.Button(self.attachments, text='Open ' + item['kind'],
                       command=lambda source=path: self.editor.safe(lambda: os.startfile(source))).pack(anchor='w')
