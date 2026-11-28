"""Windows Notes rooms with immutable main items, cards and media anchors."""
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import tempfile
import tkinter as tk
from tkinter import filedialog, ttk
from uuid import uuid4

from capture_dialog import CaptureDialog
from desktop_capture import duration_ms, waveform_peaks
from note_exchange import FORMATS, exchange, list_notes, publish


def time_label(ms):
    minutes, rem = divmod(ms, 60000)
    return f'{minutes}:{rem / 1000:06.3f}'


class DesktopNotes:
    def __init__(self, editor):
        self.editor = editor
        self.root = editor.store.root.parent / 'Notes'
        self.config = self.root.parent / 'notes-folder.txt'
        self.window = tk.Toplevel(editor.root)
        self.window.title('Music Project | Notes')
        self.window.geometry('1050x730')
        self.window.minsize(800, 650)
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        self.room = None
        self.anchor = None
        self.media = []
        self.entries = []
        self.diagnostic = None
        self.capture = None
        self.capture_pending = False
        self.preview_cache = {}
        self.peaks = []
        self.temp = tempfile.TemporaryDirectory(prefix='note-draft-')
        bar = ttk.Frame(self.window, padding=8)
        bar.pack(fill='x')
        for label, action in [('New room', self.new_room), ('Choose shared folder', self.choose),
                              ('Sync notes', self.sync)]:
            ttk.Button(bar, text=label, command=lambda fn=action: editor.safe(fn)).pack(side='left', padx=3)
        self.status = ttk.Label(bar)
        self.status.pack(side='left', padx=6)
        body = ttk.Panedwindow(self.window, orient='horizontal')
        body.pack(fill='both', expand=True, padx=8, pady=8)
        library, room = ttk.Frame(body, padding=6), ttk.Frame(body, padding=8)
        body.add(library, weight=1)
        body.add(room, weight=4)
        ttk.Label(library, text='Rooms', font=('Segoe UI', 14, 'bold')).pack(anchor='w', pady=(0, 6))
        self.listing = tk.Listbox(library, exportselection=False, width=20)
        self.listing.pack(fill='both', expand=True)
        self.listing.bind('<<ListboxSelect>>', lambda _: editor.safe(self.open_room))
        self.heading = ttk.Label(room, text='New room', font=('Segoe UI', 17, 'bold'))
        self.heading.pack(anchor='w')
        self.cards = ttk.Treeview(room, columns=('position', 'kind'), show='tree headings', height=8)
        self.cards.heading('#0', text='Room items')
        self.cards.heading('position', text='Timestamp')
        self.cards.heading('kind', text='Contents')
        self.cards.column('position', width=95)
        self.cards.column('kind', width=130)
        self.cards.pack(fill='x', pady=6)
        self.cards.bind('<<TreeviewSelect>>', lambda _: editor.safe(self.show_card))
        self.detail = ttk.Label(room, wraplength=650, justify='left')
        self.detail.pack(anchor='w')
        attachment_bar = ttk.Frame(room)
        attachment_bar.pack(fill='x', pady=4)
        self.items = ttk.Combobox(attachment_bar, state='readonly', width=32)
        self.items.pack(side='left')
        self.items.bind('<<ComboboxSelected>>', lambda _: editor.safe(self.select_media))
        ttk.Button(attachment_bar, text='Open media', command=lambda: editor.safe(self.open_media)).pack(side='left', padx=5)
        ttk.Button(attachment_bar, text='Go to comment timestamp', command=lambda: editor.safe(self.jump_anchor)).pack(side='left', padx=5)
        self.timeline = tk.Canvas(room, height=38, bg='#172536', highlightthickness=0)
        self.timeline.pack(fill='x')
        self.timeline.bind('<Configure>', lambda _: self.draw_timeline())
        self.timeline.bind('<Button-1>', self.point_at)
        note_actions = ttk.Frame(room)
        note_actions.pack(fill='x', pady=4)
        self.position = ttk.Label(note_actions, text='Select a recording to set a timestamp.')
        self.position.pack(side='left')
        ttk.Button(note_actions, text='Comment here', command=lambda: editor.safe(self.mark)).pack(side='left', padx=8)
        ttk.Button(note_actions, text='General note', command=self.general).pack(side='left')
        self.draft_heading = ttk.Label(room, text='Main item', font=('Segoe UI', 12, 'bold'))
        self.draft_heading.pack(anchor='w', pady=(8, 3))
        self.title = ttk.Entry(room)
        self.title.pack(fill='x')
        self.text = tk.Text(room, height=8, wrap='word')
        self.text.pack(fill='both', expand=True, pady=4)
        self.actions = ttk.Frame(room)
        self.actions.pack(fill='x')
        for label, action in (
                ('Record audio', lambda: self.record('Record audio', 'audio')),
                ('Record computer output', lambda: self.record('Record computer output', 'audio')),
                ('Record video', lambda: self.record('Record video', 'video')),
                ('Record ASIO input 1', self.record_asio)):
            ttk.Button(self.actions, text=label, command=lambda fn=action: editor.safe(fn)).pack(side='left', padx=2)
        imports = ttk.Frame(room)
        imports.pack(fill='x', pady=4)
        self.kind = ttk.Combobox(imports, state='readonly', width=9, values=tuple(FORMATS))
        self.kind.set('audio')
        self.kind.pack(side='left')
        ttk.Button(imports, text='Attach file', command=lambda: editor.safe(self.choose_media)).pack(side='left', padx=5)
        ttk.Button(imports, text='Save', command=lambda: editor.safe(self.save)).pack(side='right')
        self.draft_files = ttk.Label(room, wraplength=625)
        self.draft_files.pack(anchor='w')
        self.card = None
        self.selected_media = None
        self.duration = self.cursor = 0
        self.peaks = []
        self.reload()

    def close(self):
        if self.capture_pending or (self.capture and self.capture.window.winfo_exists()):
            self.status.config(text='Finish or close the capture first.')
            return
        self.temp.cleanup()
        self.window.destroy()

    def choose(self):
        value = filedialog.askdirectory(parent=self.window, mustexist=True)
        if value:
            if Path(value).resolve() == self.root.resolve():
                raise ValueError('Choose a separate cloud-backed folder')
            self.config.write_text(value, encoding='utf-8')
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

    def clear_media_selection(self):
        self.card = self.selected_media = None
        self.duration = self.cursor = 0
        self.peaks = []
        self.items.set('')
        self.items['values'] = ()
        self.detail.config(text='')
        self.draw_timeline()
        self.position.config(text='Select a recording to set a timestamp.')

    def reset_draft(self):
        self.title.delete(0, 'end')
        self.text.delete('1.0', 'end')
        for _, path, _ in self.media:
            if path.parent == Path(self.temp.name):
                path.unlink(missing_ok=True)
        self.media.clear()
        self.diagnostic = None
        self.draft_files.config(text='')
        self.general()

    def new_room(self):
        if self.media or self.text.get('1.0', 'end-1c').strip() or self.title.get().strip():
            raise ValueError('Save the current draft before opening a new room')
        self.room = None
        self.listing.selection_clear(0, 'end')
        self.heading.config(text='New room')
        self.reset_draft()
        self.refresh_cards()

    def reload(self):
        self.entries = list_notes(self.root)
        self.rooms = [note for note in self.entries if not note.get('room')]
        self.listing.delete(0, 'end')
        for index, note in enumerate(self.rooms):
            self.listing.insert('end', note['title'])
            if note['id'] == self.room:
                self.listing.selection_set(index)
        self.refresh_cards()

    def open_room(self):
        selected = self.listing.curselection()
        if not selected:
            return
        room = self.rooms[selected[0]]
        if room['id'] == self.room:
            return
        if self.media or self.text.get('1.0', 'end-1c').strip() or self.title.get().strip():
            self.reload()
            raise ValueError('Save the current draft before switching rooms')
        self.room = room['id']
        self.heading.config(text=room['title'])
        self.reset_draft()
        self.refresh_cards()

    def refresh_cards(self):
        selected = self.cards.selection()
        self.cards.delete(*self.cards.get_children())
        self.clear_media_selection()
        notes = [item for item in self.entries if item['id'] == self.room or item.get('room') == self.room and self.room]
        notes.sort(key=lambda item: (item['id'] != self.room, item['created']))
        for item in notes:
            anchor = item.get('anchor')
            position = time_label(anchor['milliseconds']) if anchor else 'General'
            kinds = ', '.join(a['kind'] for a in item['attachments']) or 'Text'
            title = ('Main · ' if item['id'] == self.room else '') + item['title']
            self.cards.insert('', 'end', iid=item['id'], text=title, values=(position, kinds))
        if notes:
            target = selected[0] if selected and self.cards.exists(selected[0]) else notes[0]['id']
            self.cards.selection_set(target)
            self.show_card()

    def show_card(self):
        selection = self.cards.selection()
        if not selection:
            return
        if self.card and self.card['id'] == selection[0]:
            return
        self.card = next(item for item in self.entries if item['id'] == selection[0])
        self.detail.config(text=self.card['text'])
        media = self.card['attachments']
        self.items['values'] = [f'{index + 1}. {item["kind"].capitalize()}' for index, item in enumerate(media)]
        if media:
            self.items.current(0)
            self.select_media()
        else:
            self.items.set('')
            self.selected_media = None
            self.duration = self.cursor = 0
            self.peaks = []
            self.draw_timeline()
            self.position.config(text='Select a recording to set a timestamp.')

    def select_media(self):
        choice = self.items.current()
        if self.card is None or choice < 0:
            return
        item = self.card['attachments'][choice]
        path = self.root / self.card['id'] / item['file']
        self.selected_media = item, path
        self.cursor = 0
        if path not in self.preview_cache:
            duration = (duration_ms(path, self.editor.assets / 'notes-camera.exe')
                        if item['kind'] in ('audio', 'voice', 'video') else 0)
            peaks = waveform_peaks(path) if path.suffix.lower() == '.wav' else []
            self.preview_cache[path] = duration, peaks
        self.duration, self.peaks = self.preview_cache[path]
        self.position.config(text='Click the timeline to choose a timestamp.' if self.duration else 'This item has no timeline.')
        self.draw_timeline()

    def point_at(self, event):
        if self.duration:
            self.cursor = min(self.duration, max(0, round(event.x / max(1, self.timeline.winfo_width()) * self.duration)))
            self.position.config(text=f'{time_label(self.cursor)} / {time_label(self.duration)}')
            self.draw_timeline()

    def draw_timeline(self):
        width = self.timeline.winfo_width()
        self.timeline.delete('all')
        if not self.duration:
            self.timeline.create_text(9, 18, anchor='w', fill='#c2cbdb', text='No timed media selected')
            return
        self.timeline.create_line(0, 21, width, 21, fill='#8ba4ba')
        for index, peak in enumerate(self.peaks):
            x = (index + .5) * width / len(self.peaks)
            self.timeline.create_line(x, 21-13*peak, x, 21+13*peak, fill='#688eaf')
        for item in self.entries:
            marker = item.get('anchor')
            if marker and marker['item'] == self.card['id'] and marker['attachment'] == self.selected_media[0]['id']:
                x = width * marker['milliseconds'] / self.duration
                self.timeline.create_line(x, 7, x, 28, fill='#80dec4', width=2)
        x = width * self.cursor / self.duration
        self.timeline.create_line(x, 3, x, 36, fill='#ffd67e', width=2)

    def open_media(self):
        if self.selected_media:
            os.startfile(self.selected_media[1])

    def jump_anchor(self):
        marker = self.card.get('anchor') if self.card else None
        if not marker or not self.cards.exists(marker['item']):
            raise ValueError('Select a timestamped comment with its source item available')
        self.cards.selection_set(marker['item'])
        self.show_card()
        for index, attachment in enumerate(self.card['attachments']):
            if attachment['id'] == marker['attachment']:
                self.items.current(index)
                self.select_media()
                self.cursor = min(marker['milliseconds'], self.duration)
                self.position.config(text=f'{time_label(self.cursor)} / {time_label(self.duration)}')
                self.draw_timeline()
                return
        raise ValueError('The referenced recording is unavailable')

    def mark(self):
        if not self.duration or not self.selected_media or not self.room:
            raise ValueError('Select an audio or video item first')
        self.anchor = {'item': self.card['id'], 'attachment': self.selected_media[0]['id'],
                       'milliseconds': self.cursor}
        self.draft_heading.config(text=f'Comment at {time_label(self.cursor)}')
        self.title.focus_set()

    def general(self):
        self.anchor = None
        self.draft_heading.config(text='Add a room item' if self.room else 'Main item')

    def choose_media(self):
        kind = self.kind.get()
        filename = filedialog.askopenfilename(parent=self.window,
                    filetypes=[(kind.capitalize(), ' '.join('*.' + ext for ext in sorted(FORMATS[kind])))])
        if filename:
            self.add(kind, Path(filename))

    def record(self, mode, kind):
        if self.capture_pending or self.editor.recording:
            raise ValueError('Finish the current capture first')
        self.capture = CaptureDialog(self.editor, self.window, mode,
                                     lambda path, report: self.accept_capture(kind, path, report))

    def accept_capture(self, kind, path, report):
        local = Path(self.temp.name) / (uuid4().hex + path.suffix)
        shutil.copyfile(path, local)
        self.add(kind, local, 'Recorded ' + kind)
        self.status.config(text=report)

    def record_asio(self):
        if self.capture_pending:
            raise ValueError('Finish the current capture first')
        self.editor.start_recording(place=False, note_receiver=self.accept_asio)
        self.capture_pending = True

    def accept_asio(self, data=None, report=None):
        self.capture_pending = False
        if data is not None:
            path = Path(self.temp.name) / (uuid4().hex + '.wav')
            path.write_bytes(data)
            self.add('audio', path, 'Recorded ASIO input 1')
            self.diagnostic = report
            self.status.config(text='ASIO recording ready to save')

    def add(self, kind, path, name=None):
        if path.suffix[1:].lower() not in FORMATS[kind]:
            raise ValueError('Unsupported attachment format')
        self.media.append((kind, path, name or path.name))
        self.draft_files.config(text=' · '.join(item[2] for item in self.media))

    def save(self):
        if self.capture_pending:
            raise ValueError('Finish the recording first')
        note = {'id': str(uuid4()), 'created': datetime.now(timezone.utc).isoformat(),
                'title': self.title.get().strip() or ('Comment' if self.room else 'Untitled room'),
                'text': self.text.get('1.0', 'end-1c'), 'attachments': []}
        if self.room:
            note['room'] = self.room
        if self.anchor:
            note['anchor'] = self.anchor
        if self.diagnostic:
            note['diagnostic'] = self.diagnostic
        contents = {}
        for kind, path, _ in self.media:
            identity = str(uuid4())
            name = identity + path.suffix.lower()
            note['attachments'].append({'id': identity, 'kind': kind, 'file': name})
            contents[name] = path
        publish(self.root, note, contents)
        if self.room is None:
            self.room = note['id']
            self.heading.config(text=note['title'])
        self.reset_draft()
        self.reload()
        self.status.config(text='Saved')
        if self.config.exists():
            self.sync()
