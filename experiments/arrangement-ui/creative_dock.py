"""Desktop dock layout prototypes and read-only views of the current arrangement."""
import tkinter as tk
from tkinter import ttk

from devices import CATALOG

TOOLS = ('Library', 'Instruments', 'Sequencer', 'Compare', 'Capture', 'Notes', 'Scratchpad')


class CreativeDock:
    """Keep ephemeral dock state independent of arrangement snapshots and playback."""
    def __init__(self, editor):
        self.editor = editor
        self.root = editor.root
        self.context = tk.StringVar(master=self.root, value='Project')
        self.open = False
        self.window = None
        self.panel = None
        self.tool = 'Library'
        self.steps = set()
        self.pins = {'Project': [], 'Playground': []}
        self.clipboard = {'Project': [], 'Playground': []}
        self.selection = None
        self.rows = {}
        self.active_hover = None
        self.capture_actions = []
        self.compare_mode = tk.StringVar(master=self.root, value='A')
        self.instrument = tk.StringVar(master=self.root, value='Sampler')

    def toggle(self):
        if self.open:
            self.close()
        else:
            self.open = True
            self.mount(self.root)

    def close(self):
        self.open = False
        if self.panel is not None:
            self.remember_tab()
            self.panel.destroy()
            self.panel = None
        if self.window is not None:
            self.window.destroy()
            self.window = None

    def remember_tab(self):
        self.tool = TOOLS[self.tabs.index('current')]

    def detach(self):
        self.remember_tab()
        self.panel.destroy()
        if self.window is None:
            self.window = tk.Toplevel(self.root)
            self.window.title('Music Project | Creative Dock')
            self.window.geometry('840x390')
            self.window.minsize(680, 330)
            self.window.protocol('WM_DELETE_WINDOW', self.detach)
            self.mount(self.window)
        else:
            self.window.destroy()
            self.window = None
            self.mount(self.root)

    def mount(self, host):
        self.panel = ttk.Frame(host, padding=(8, 4))
        if host is self.root:
            self.panel.configure(height=260)
            self.panel.pack(fill='x', before=self.editor.status, padx=8, pady=(4, 0))
            self.panel.pack_propagate(False)
        else:
            self.panel.pack(fill='both', expand=True)

        header = ttk.Frame(self.panel)
        header.pack(fill='x', pady=(0, 4))
        ttk.Label(header, text='Creative Dock', font=('Segoe UI', 11, 'bold')).pack(side='left', padx=(0, 12))
        for name in ('Project', 'Playground'):
            ttk.Radiobutton(header, text=name, value=name, variable=self.context,
                            command=self.change_context).pack(side='left', padx=(0, 8))
        ttk.Button(header, text='Hide dock', command=self.close).pack(side='right')
        ttk.Button(header, text='Reattach' if self.window else 'Detach',
                   command=self.detach).pack(side='right', padx=4)
        self.tabs = ttk.Notebook(self.panel)
        self.tabs.pack(fill='both', expand=True)
        for name, builder in zip(TOOLS, (self.library, self.instruments, self.sequencer,
                                        self.compare, self.capture, self.notes, self.scratchpad)):
            page = ttk.Frame(self.tabs, padding=7)
            self.tabs.add(page, text=name)
            builder(page)
        self.tabs.select(TOOLS.index(self.tool))
        self.refresh()

    def change_context(self):
        self.selection = None
        self.refresh()
        self.draw_sequence()
        self.update_compare()
        self.update_notes_context()

    def refresh(self):
        if self.panel is None:
            return
        previous = self.selection
        self.rows.clear()
        if self.context.get() == 'Project':
            names = {track['id']: track['name'] for track in self.editor.state['tracks']}
            for track in self.editor.state['tracks']:
                for effect in track.get('devices', []):
                    spec = CATALOG[effect['type']]
                    self.rows[effect['id']] = (spec.name, track['name'], spec, effect)
            for clip in self.editor.arrangement['clips']:
                track = names[self.editor.state['membership'][clip['id']]]
                self.rows[clip['id']] = ('Audio region', track, None, clip)
            for clip in self.editor.state.get('midi_clips', []):
                self.rows[clip['id']] = (clip['name'], names[clip['track_id']], None, clip)
        self.open_devices.configure(state='normal' if self.context.get() == 'Project' else 'disabled')
        self.assets.delete(*self.assets.get_children())
        for identity, (name, track, _, _) in self.rows.items():
            self.assets.insert('', 'end', iid=identity, text=name, values=(track,))
        self.selection = previous if previous in self.rows else next(iter(self.rows), None)
        self.active_hover = None
        if self.selection:
            self.assets.selection_set(self.selection)
        self.show_preview(self.selection)
        self.update_scratchpad()

    def library(self, page):
        toolbar = ttk.Frame(page)
        toolbar.pack(fill='x', pady=(0, 4))
        ttk.Button(toolbar, text='Pin reference', command=lambda: self.remember('pins')).pack(side='left')
        ttk.Button(toolbar, text='Copy reference', command=lambda: self.remember('clipboard')).pack(side='left', padx=5)
        self.open_devices = ttk.Button(toolbar, text='Open devices', command=lambda: self.editor.open_mix(1))
        self.open_devices.pack(side='right')
        self.assets = ttk.Treeview(page, columns=('track',), show='tree headings', height=4)
        self.assets.heading('#0', text='Arrangement item')
        self.assets.heading('track', text='Track')
        self.assets.column('#0', width=205)
        self.assets.column('track', width=108)
        self.assets.pack(side='left', fill='both', expand=True)
        self.assets.bind('<<TreeviewSelect>>', self.choose_asset)
        self.assets.bind('<Motion>', self.hover_asset)
        self.assets.bind('<Leave>', lambda _: self.hover_asset(None))
        detail = ttk.Frame(page, width=280, padding=(8, 0))
        detail.pack(side='right', fill='both', padx=(5, 0))
        detail.pack_propagate(False)
        self.detail = ttk.Label(detail, wraplength=255)
        self.detail.pack(fill='x')
        self.preview = tk.Canvas(detail, height=60, bg='#212c39', highlightthickness=0)
        self.preview.pack(fill='both', expand=True, pady=(4, 0))
        self.preview.bind('<Configure>', lambda _: self.show_preview(self.active_hover or self.selection))

    def choose_asset(self, _event):
        selected = self.assets.selection()
        self.selection = selected[0] if selected else None
        self.show_preview(self.selection)

    def hover_asset(self, event):
        identity = self.assets.identify_row(event.y) if event is not None else None
        if identity != self.active_hover:
            self.active_hover = identity
            self.show_preview(identity or self.selection)

    def show_preview(self, identity):
        self.preview.delete('all')
        if identity not in self.rows:
            self.detail.configure(text='No arrangement items in this context. Import a clip or add a device in Project.')
            return
        name, track, spec, value = self.rows[identity]
        width = max(12, self.preview.winfo_width())
        height = max(12, self.preview.winfo_height())
        middle = height / 2
        self.preview.create_line(0, middle, width, middle, fill='#4b5c72')
        if spec is not None:
            parameter = value['parameters'][spec.parameter]
            bypassed = ' • Bypassed' if value['bypassed'] else ''
            self.detail.configure(text=f'{name}  ·  {track}\n{spec.label}  {parameter:g} {spec.unit}{bypassed}')
            if value['type'] in ('high_shelf', 'model12_high_eq'):
                offset = 0 if value['bypassed'] else max(-1, min(1, parameter / 12)) * height * .32
                self.preview.create_line(8, middle, width*.28, middle, width*.65, middle-offset,
                                         width-8, middle-offset, smooth=True, fill='#7fd9c7', width=2)
            else:
                self.preview.create_text(width/2, middle, text='Device settings', fill='#b4c7db')
        elif 'offset' in value:
            self.detail.configure(text=f'{name}  ·  {track}\n{value["length"]/48000:.2f} s')
            for i, (low, high) in enumerate(self.editor.peaks(value, 70)):
                x = (i+.5) * width / min(70, value['length'])
                self.preview.create_line(x, middle-high*middle, x, middle-low*middle, fill='#92c6e4')
        else:
            self.detail.configure(text=f'{name}  ·  {track}\nMIDI region')
            self.preview.create_text(width/2, middle, text='MIDI events', fill='#b4c7db')

    def remember(self, collection):
        if self.selection in self.rows:
            item = self.rows[self.selection]
            label = f'{item[0]}  ·  {item[1]}'
            refs = getattr(self, collection)[self.context.get()]
            reference = (self.selection, label)
            if reference in refs:
                refs.remove(reference)
            refs.insert(0, reference)
            self.update_scratchpad()

    def instruments(self, page):
        bar = ttk.Frame(page)
        bar.pack(fill='x')
        for name in ('Sampler', 'Synth', 'Pads'):
            ttk.Radiobutton(bar, text=name, value=name, variable=self.instrument,
                            command=self.draw_instrument).pack(side='left', padx=(0, 8))
        self.instrument_body = ttk.Frame(page)
        self.instrument_body.pack(fill='both', expand=True, pady=(7, 0))
        self.draw_instrument()

    def draw_instrument(self):
        for child in self.instrument_body.winfo_children():
            child.destroy()
        instrument = self.instrument.get()
        labels = {
            'Sampler': ('Layer 1 · source', 'Layer 2 · new take', 'Layer 3 · texture'),
            'Synth': ('Oscillator · waveform', 'Filter · modulation', 'Amp · envelope'),
            'Pads': tuple(f'Pad {i+1}' for i in range(8)),
        }[instrument]
        for i, title in enumerate(labels):
            card = ttk.LabelFrame(self.instrument_body, text=title, padding=5)
            card.grid(row=i//4, column=i%4, sticky='nsew', padx=3, pady=2)
            self.instrument_body.columnconfigure(i%4, weight=1)
            ttk.Label(card, text='Instrument slot' if instrument == 'Pads' else 'Source slot').pack(anchor='w')
        ttk.Label(self.instrument_body, text='Instrument layout preview').grid(
            row=2, column=0, columnspan=4, sticky='w', pady=(4, 0))

    def sequencer(self, page):
        self.sequence = ttk.Frame(page)
        self.sequence.pack(fill='both', expand=True)
        self.draw_sequence()

    def draw_sequence(self):
        for child in self.sequence.winfo_children():
            child.destroy()
        sandbox = self.context.get() == 'Playground'
        ttk.Label(self.sequence, text='Playground step sketch · silent' if sandbox else
                  'Project step editor · layout preview').grid(row=0, column=0, columnspan=17, sticky='w')
        for row, label in enumerate(('Sample', 'Notes', 'Chord'), 1):
            ttk.Label(self.sequence, text=label, width=9).grid(row=row, column=0, sticky='w')
            for col in range(1, 17):
                on = (row, col) in self.steps if sandbox else False
                button = ttk.Button(self.sequence, text='●' if on else '·', width=2,
                                    command=lambda r=row, c=col: self.toggle_step(r, c))
                button.grid(row=row, column=col, padx=(4 if col % 4 == 1 else 1, 1), pady=1, sticky='ew')
                self.sequence.columnconfigure(col, weight=1)
                if not sandbox:
                    button.state(['disabled'])

    def toggle_step(self, row, column):
        step = row, column
        if step in self.steps:
            self.steps.remove(step)
        else:
            self.steps.add(step)
        self.draw_sequence()

    def compare(self, page):
        bar = ttk.Frame(page)
        bar.pack(fill='x')
        for label in ('A', 'B'):
            ttk.Radiobutton(bar, text=label, variable=self.compare_mode, value=label,
                            command=self.update_compare).pack(side='left', padx=4)
        ttk.Checkbutton(bar, text='Match loudness',
                        state='disabled').pack(side='left', padx=10)
        for label in ('Save as alternative', 'Discard candidate'):
            ttk.Button(bar, text=label, state='disabled').pack(side='right', padx=3)
        self.comparison = ttk.Label(page, padding=(4, 10))
        self.comparison.pack(fill='x')
        self.comparison_graph = tk.Canvas(page, height=56, bg='#212c39', highlightthickness=0)
        self.comparison_graph.pack(fill='both', expand=True)
        self.comparison_graph.bind('<Configure>', lambda _: self.update_compare())
        self.update_compare()

    def update_compare(self):
        name = 'Saved state' if self.compare_mode.get() == 'A' else 'Audition candidate'
        self.comparison.configure(text=f'{self.context.get()}  ·  {name}   |   Comparison layout preview')
        graph = self.comparison_graph
        graph.delete('all')
        width, height = graph.winfo_width(), graph.winfo_height()
        for fraction in (.25, .5, .75):
            graph.create_line(0, height*fraction, width, height*fraction, fill='#465970')
        graph.create_text(width/2, height/2, text='Waveform / spectrum', fill='#b4c7db')

    def capture(self, page):
        self.capture_actions.clear()
        ttk.Label(page, text='Record From').pack(anchor='w')
        actions = ttk.Frame(page)
        actions.pack(fill='x', pady=(4, 8))
        for label, action in (
            ('Interface input 1', lambda: self.editor.midi_transport('Record')),
            ('Microphone', lambda: self.editor.open_arrangement_capture('Record audio')),
            ('Computer output', lambda: self.editor.open_arrangement_capture('Record computer output')),
        ):
            button = ttk.Button(actions, text=label, command=lambda run=action: self.editor.safe(run))
            button.pack(side='left', padx=(0, 4))
            self.capture_actions.append(button)
        ttk.Button(actions, text='Internal source', state='disabled').pack(side='left')
        history = ttk.LabelFrame(page, text='Retrospective capture', padding=6)
        history.pack(fill='x')
        ttk.Label(history, text='Recent source timeline · buffering pending').pack(side='left')
        self.update_capture_context()

    def update_capture_context(self):
        for button in self.capture_actions:
            button.configure(state='normal' if self.context.get() == 'Project' else 'disabled')

    def notes(self, page):
        self.notes_button = ttk.Button(page, text='Open Notes rooms', command=self.editor.open_notes)
        self.notes_button.pack(anchor='w')
        energy = ttk.LabelFrame(page, text='Energy map', padding=8)
        energy.pack(fill='x', pady=(7, 0))
        ttk.Label(energy, text='Timeline annotations · shape, intensity and section notes').pack(anchor='w')
        graph = tk.Canvas(energy, height=42, bg='#212c39', highlightthickness=0)
        graph.pack(fill='x', pady=(4, 0))

        def draw(_event):
            width = graph.winfo_width()
            graph.delete('all')
            for i, title in enumerate(('Intro', 'Build', 'Release')):
                first, last = width*i/3, width*(i+1)/3
                graph.create_rectangle(first, 0, last, 42, outline='#566a80')
                graph.create_text((first+last)/2, 20, text=title, fill='#b4c7db')
        graph.bind('<Configure>', draw)
        ttk.Label(energy, text='Example sections · layout preview').pack(anchor='w')
        self.update_notes_context()

    def update_notes_context(self):
        self.notes_button.configure(state='normal' if self.context.get() == 'Project' else 'disabled')
        self.update_capture_context()

    def scratchpad(self, page):
        self.references = {}
        for title, key in (('Pinned references', 'pins'), ('Clipboard history', 'clipboard')):
            box = ttk.LabelFrame(page, text=title, padding=4)
            box.pack(side='left', fill='both', expand=True, padx=(0, 4))
            tree = ttk.Treeview(box, show='tree', height=4)
            tree.column('#0', width=180)
            tree.pack(fill='both', expand=True)
            self.references[key] = tree

    def update_scratchpad(self):
        for key, tree in self.references.items():
            tree.delete(*tree.get_children())
            for identity, label in getattr(self, key)[self.context.get()]:
                tree.insert('', 'end', iid=identity, text=label)
