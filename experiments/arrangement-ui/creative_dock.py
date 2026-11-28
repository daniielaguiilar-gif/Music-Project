"""Desktop dock layout prototypes and read-only views of the current arrangement."""
import tkinter as tk
from tkinter import ttk

from devices import CATALOG
from eq_alternative import EQ_TYPES, stage_eq
from step_pattern import ROWS, STEPS_PER_BAR, midi_data, pattern_origin

SHELL = '#202824'
CARD = '#303b34'
OPEN_CARD = '#39463d'
TEXT = '#eff4ee'
MUTED = '#c0cec4'
ACCENT = '#a7cfb4'
STYLE = 'CreativeDock'


class CreativeDock:
    """Keep ephemeral dock state independent of arrangement snapshots and playback."""
    def __init__(self, editor):
        self.editor = editor
        self.root = editor.root
        self.context = tk.StringVar(master=self.root, value='Project')
        self.open = False
        self.window = None
        self.panel = None
        self.expanded = {'Library'}
        self.scroll_top = 0
        self.steps = set()
        self.pins = {'Project': [], 'Playground': []}
        self.clipboard = {'Project': [], 'Playground': []}
        self.selection = None
        self.candidate = None
        self.saved_alternative = None
        self.destinations = {}
        self.destination = tk.StringVar(master=self.root)
        self.rows = {}
        self.active_hover = None
        self.capture_actions = []
        self.compare_mode = tk.StringVar(master=self.root, value='A')
        self.instrument = tk.StringVar(master=self.root, value='Sampler')
        self.transfer_destination = tk.StringVar(master=self.root)
        self.transfer_targets = {}

    def toggle(self):
        if self.open:
            self.close()
        else:
            self.open = True
            self.mount(self.root)

    def close(self):
        self.suspend_audition()
        self.open = False
        if self.panel is not None:
            self.unmount()
        if self.window is not None:
            self.window.destroy()
            self.window = None

    def unmount(self):
        self.scroll_top = max(0, self.viewport.canvasy(0))
        for sequence, binding in self.wheel_bindings.items():
            self.panel.master.unbind(sequence, binding)
        self.panel.destroy()
        self.panel = None

    def detach(self):
        self.unmount()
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
        style = ttk.Style(self.root)
        style.configure(f'{STYLE}.TFrame', background=CARD)
        style.configure(f'{STYLE}.TLabel', background=CARD, foreground=TEXT)
        style.configure(f'{STYLE}.TRadiobutton', background=CARD, foreground=TEXT)
        style.configure(f'{STYLE}.TCheckbutton', background=CARD, foreground=TEXT)
        style.configure(f'{STYLE}.TLabelframe', background=CARD)
        style.configure(f'{STYLE}.TLabelframe.Label', background=CARD, foreground=TEXT)
        style.configure(f'{STYLE}.Treeview', background=SHELL, fieldbackground=SHELL, foreground=TEXT)
        style.configure(f'{STYLE}.Treeview.Heading', background=OPEN_CARD, foreground=TEXT)
        style.map(f'{STYLE}.Treeview', background=[('selected', ACCENT)],
                  foreground=[('selected', SHELL)])
        self.panel = tk.Frame(host, bg=SHELL, padx=8, pady=6)
        if host is self.root:
            self.panel.configure(height=260)
            self.panel.pack(fill='x', before=self.editor.status, padx=8, pady=(4, 0))
            self.panel.pack_propagate(False)
        else:
            self.panel.pack(fill='both', expand=True)

        header = tk.Frame(self.panel, bg=SHELL)
        header.pack(fill='x', pady=(0, 6))
        tk.Label(header, text='Creative Dock', bg=SHELL, fg=TEXT,
                 font=('Segoe UI', 11, 'bold')).pack(side='left', padx=(0, 12))
        for name in ('Project', 'Playground'):
            ttk.Radiobutton(header, text=name, value=name, variable=self.context,
                            style=f'{STYLE}.TRadiobutton', command=self.change_context).pack(
                                side='left', padx=(0, 6))
        ttk.Button(header, text='Hide dock', command=self.close).pack(side='right')
        ttk.Button(header, text='Reattach' if self.window else 'Detach',
                   command=self.detach).pack(side='right', padx=4)

        self.viewport = tk.Canvas(self.panel, bg=SHELL, highlightthickness=0, yscrollincrement=1)
        scrollbar = ttk.Scrollbar(self.panel, orient='vertical', command=self.viewport.yview)
        self.viewport.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.viewport.pack(side='left', fill='both', expand=True)
        content = tk.Frame(self.viewport, bg=SHELL)
        window = self.viewport.create_window(0, 0, window=content, anchor='nw')
        content.bind('<Configure>', lambda _: self.viewport.configure(scrollregion=self.viewport.bbox(window)))
        self.viewport.bind('<Configure>', lambda event: self.viewport.itemconfigure(window, width=event.width))
        self.wheel_bindings = {sequence: host.bind(sequence, self.scroll, add='+')
                               for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>')}

        self.sections = {}
        for name, builder in (
            ('Library', self.library), ('Instruments', self.instruments),
            ('Sequencer', self.sequencer), ('Compare', self.compare),
            ('Capture', self.capture), ('Notes', self.notes), ('Scratchpad', self.scratchpad),
        ):
            card = tk.Frame(content, bg=CARD)
            card.pack(fill='x', pady=(0, 5))
            row = tk.Frame(card, bg=CARD)
            row.pack(fill='x')
            chevron = tk.Canvas(row, bg=CARD, width=22, height=20, highlightthickness=0, cursor='hand2')
            chevron.pack(side='right', padx=(1, 4))
            chevron.bind('<Button-1>', lambda _, section=name: self.toggle_section(section))
            summary = tk.Label(row, bg=CARD, fg=MUTED, padx=4, cursor='hand2')
            summary.pack(side='right', fill='y')
            summary.bind('<Button-1>', lambda _, section=name: self.toggle_section(section))
            button = tk.Button(row, bg=CARD, fg=TEXT, activebackground=OPEN_CARD,
                               activeforeground=TEXT, anchor='w', relief='flat', bd=0,
                               padx=9, pady=5, cursor='hand2',
                               highlightbackground=CARD, highlightcolor=ACCENT,
                               command=lambda section=name: self.toggle_section(section))
            button.pack(side='left', fill='x', expand=True)
            button.bind('<Return>', lambda event: event.widget.invoke())
            body = ttk.Frame(card, padding=(10, 5, 10, 10), style=f'{STYLE}.TFrame')
            self.sections[name] = button, summary, body, chevron
            builder(body)
            self.update_section(name)
        self.refresh()
        self.panel.update_idletasks()
        self.viewport.yview_moveto(self.scroll_top / max(1, content.winfo_height()))

    def scroll(self, event):
        # Handle wheel input over the dock without taking over Arrangement scrolling.
        if self.panel is None:
            return
        target = self.panel.winfo_containing(event.x_root, event.y_root)
        if target is None or (target != self.viewport and not str(target).startswith(f'{self.viewport}.')):
            return
        if isinstance(target, ttk.Treeview) and target.yview() != (0.0, 1.0):
            return
        if event.num in (4, 5):
            pixels = -45 if event.num == 4 else 45
        elif event.delta:
            pixels = int(-45 * event.delta / 120)
        else:
            return
        self.viewport.yview_scroll(pixels, 'units')
        return 'break'

    def toggle_section(self, name):
        if name in self.expanded:
            self.expanded.remove(name)
        else:
            self.expanded.add(name)
        self.update_section(name)
        if name == 'Compare' and name not in self.expanded:
            self.suspend_audition()

    def update_section(self, name):
        button, summary, body, chevron = self.sections[name]
        opened = name in self.expanded
        color = OPEN_CARD if opened else CARD
        button.configure(text=name, bg=color, highlightbackground=color)
        summary.configure(bg=color)
        chevron.configure(bg=color)
        chevron.delete('all')
        edge, center = (12, 8) if opened else (8, 12)
        chevron.create_line(6, edge, 11, center, 16, edge, fill=MUTED, width=1.5)
        if opened:
            body.pack(fill='x')
        else:
            body.pack_forget()

    def update_summary(self, name):
        context = self.context.get()
        summaries = {
            'Library': f'{len(self.rows)} items' if self.rows else 'No items',
            'Instruments': self.instrument.get(),
            'Sequencer': (f'{len(self.steps)} active steps' if context == 'Playground' else
                          f'{len(self.editor.state.get("midi_clips", []))} MIDI regions'),
            'Compare': f'State {self.compare_mode.get()}',
            'Capture': 'Record From' if context == 'Project' else 'Project only',
            'Notes': 'Rooms & energy map' if context == 'Project' else 'Energy map preview',
            'Scratchpad': f'{len(self.pins[context])} pinned · {len(self.clipboard[context])} copied',
        }
        self.sections[name][1].configure(text=summaries[name])

    def update_summaries(self):
        for name in self.sections:
            self.update_summary(name)

    def change_context(self):
        self.suspend_audition()
        self.selection = None
        self.refresh()
        self.draw_sequence()
        self.update_compare()
        self.update_notes_context()

    def refresh(self):
        if self.candidate is not None and self.candidate.base != self.editor.key:
            self.candidate = None
            self.compare_mode.set('A')
        if self.saved_alternative is not None and self.saved_alternative[0] != self.editor.key:
            self.saved_alternative = None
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
        self.update_eq_targets()
        self.update_transfer_targets()
        self.update_compare()
        self.update_summaries()

    def library(self, page):
        toolbar = ttk.Frame(page, style=f'{STYLE}.TFrame')
        toolbar.pack(fill='x', pady=(0, 4))
        ttk.Button(toolbar, text='Pin reference', command=lambda: self.remember('pins')).pack(side='left')
        ttk.Button(toolbar, text='Copy reference', command=lambda: self.remember('clipboard')).pack(side='left', padx=5)
        self.open_devices = ttk.Button(toolbar, text='Open devices', command=lambda: self.editor.open_mix(1))
        self.open_devices.pack(side='right')
        transfer = ttk.Frame(page, style=f'{STYLE}.TFrame')
        transfer.pack(fill='x', pady=(0, 5))
        ttk.Label(transfer, text='Copy EQ to', style=f'{STYLE}.TLabel').pack(side='left')
        self.destination_field = ttk.Combobox(transfer, textvariable=self.destination,
                                              state='disabled', width=22)
        self.destination_field.pack(side='left', padx=5)
        self.stage_button = ttk.Button(transfer, text='Stage alternative', state='disabled',
                                       command=lambda: self.editor.safe(self.stage_selected_eq))
        self.stage_button.pack(side='left')
        self.assets = ttk.Treeview(page, style=f'{STYLE}.Treeview', columns=('track',), show='tree headings', height=4)
        self.assets.heading('#0', text='Arrangement item')
        self.assets.heading('track', text='Track')
        self.assets.column('#0', width=205)
        self.assets.column('track', width=108)
        self.assets.pack(side='left', fill='both', expand=True)
        self.assets.bind('<<TreeviewSelect>>', self.choose_asset)
        self.assets.bind('<Motion>', self.hover_asset)
        self.assets.bind('<Leave>', lambda _: self.hover_asset(None))
        detail = ttk.Frame(page, style=f'{STYLE}.TFrame', width=280, padding=(8, 0))
        detail.pack(side='right', fill='both', padx=(5, 0))
        detail.pack_propagate(False)
        self.detail = ttk.Label(detail, style=f'{STYLE}.TLabel', wraplength=255)
        self.detail.pack(fill='x')
        self.preview = tk.Canvas(detail, height=60, bg=SHELL, highlightthickness=0)
        self.preview.pack(fill='both', expand=True, pady=(4, 0))
        self.preview.bind('<Configure>', lambda _: self.show_preview(self.active_hover or self.selection))

    def choose_asset(self, _event):
        selected = self.assets.selection()
        self.selection = selected[0] if selected else None
        self.show_preview(self.selection)
        self.update_eq_targets()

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
            if value['type'] in EQ_TYPES:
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

    def update_eq_targets(self):
        selection = self.selection
        source = next((track for track in self.editor.state['tracks']
                       if any(node['id'] == selection and node['type'] in EQ_TYPES
                              for node in track.get('devices', []))), None)
        self.destinations = {}
        if source is not None and self.context.get() == 'Project':
            audio = {track['id'] for track in self.editor.state['tracks']
                     if track.get('type', 'audio') == 'audio' and track['id'] != source['id']}
            self.destinations = {name: identity for name, identity in self.editor.labels.items()
                                 if identity in audio}
        self.destination_field.configure(values=tuple(self.destinations),
                                         state='readonly' if self.destinations else 'disabled')
        if self.destination.get() not in self.destinations:
            self.destination.set(next(iter(self.destinations), ''))
        self.stage_button.configure(state='normal' if self.destinations else 'disabled')

    def stage_selected_eq(self):
        target = self.destinations.get(self.destination.get())
        if self.context.get() != 'Project' or not target:
            raise ValueError('Choose a high-shelf EQ and a destination audio track')
        candidate = stage_eq(self.editor.store, self.editor.key, self.selection, target)
        self.suspend_audition()
        self.candidate = candidate
        self.expanded.add('Compare')
        self.update_section('Compare')
        self.update_compare()
        self.reveal_compare()
        self.editor.status.configure(text=f'{candidate.label} staged. Select B to audition.')

    def reveal_compare(self):
        self.panel.update_idletasks()
        header = self.sections['Compare'][0]
        offset = header.winfo_rooty() - self.viewport.winfo_rooty()
        if offset < 0 or offset + header.winfo_height() > self.viewport.winfo_height():
            _, _, _, bottom = self.viewport.bbox('all')
            self.viewport.yview_moveto(self.viewport.canvasy(offset) / max(1, bottom))
        header.focus_set()

    def suspend_audition(self):
        try:
            self.editor.set_eq_audition(None)
        finally:
            self.compare_mode.set('A')
            if self.panel is not None:
                self.update_compare()
                self.update_summary('Compare')

    def discard_eq(self):
        self.suspend_audition()
        self.candidate = None
        self.update_compare()

    def save_eq(self):
        if self.context.get() != 'Project' or self.candidate is None or self.candidate.base != self.editor.key:
            raise ValueError('Stage an EQ from the current arrangement first')
        if self.editor.recording:
            raise ValueError('Finish recording before saving an alternative')
        self.suspend_audition()
        candidate = self.candidate
        key = candidate.save(self.editor.store)
        self.saved_alternative = candidate.base, key
        self.candidate = None
        self.update_compare()
        self.editor.status.configure(text=f'Alternative saved · {candidate.label}')

    def open_saved_eq(self):
        if self.editor.recording or self.editor.job:
            raise ValueError('Finish recording or exporting before opening another version')
        if self.saved_alternative is not None:
            self.editor.open_key(self.saved_alternative[1])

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
            self.update_summary('Scratchpad')

    def instruments(self, page):
        bar = ttk.Frame(page, style=f'{STYLE}.TFrame')
        bar.pack(fill='x')
        for name in ('Sampler', 'Synth', 'Pads'):
            ttk.Radiobutton(bar, style=f'{STYLE}.TRadiobutton', text=name, value=name, variable=self.instrument,
                            command=self.change_instrument).pack(side='left', padx=(0, 8))
        self.instrument_body = ttk.Frame(page, style=f'{STYLE}.TFrame')
        self.instrument_body.pack(fill='both', expand=True, pady=(7, 0))
        self.draw_instrument()

    def change_instrument(self):
        self.draw_instrument()
        self.update_summary('Instruments')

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
            card = ttk.LabelFrame(self.instrument_body, style=f'{STYLE}.TLabelframe', text=title, padding=5)
            card.grid(row=i//4, column=i%4, sticky='nsew', padx=3, pady=2)
            self.instrument_body.columnconfigure(i%4, weight=1)
            ttk.Label(card, style=f'{STYLE}.TLabel', text='Instrument slot' if instrument == 'Pads' else 'Source slot').pack(anchor='w')
        ttk.Label(self.instrument_body, style=f'{STYLE}.TLabel', text='Instrument layout preview').grid(
            row=2, column=0, columnspan=4, sticky='w', pady=(4, 0))

    def sequencer(self, page):
        transfer = ttk.Frame(page, style=f'{STYLE}.TFrame')
        transfer.pack(fill='x', pady=(0, 6))
        self.sequence_context = ttk.Label(transfer, style=f'{STYLE}.TLabel')
        self.sequence_context.pack(side='left')
        self.transfer_destination_field = ttk.Combobox(transfer, textvariable=self.transfer_destination,
                                                       width=20, state='disabled')
        self.transfer_destination_field.pack(side='left', padx=(10, 4))
        self.transfer_button = ttk.Button(transfer, text='Transfer to project', state='disabled',
                                          command=lambda: self.editor.safe(self.transfer_steps))
        self.transfer_button.pack(side='left')
        self.sequence = ttk.Frame(page, style=f'{STYLE}.TFrame')
        self.sequence.pack(fill='both', expand=True)
        self.draw_sequence()

    def draw_sequence(self):
        for child in self.sequence.winfo_children():
            child.destroy()
        sandbox = self.context.get() == 'Playground'
        if sandbox:
            self.sequence_context.configure(text='Place this draft at the arrangement playhead')
        else:
            self.sequence_context.configure(text='Playground drafts stay separate until transferred')
        self.update_transfer_targets()
        ttk.Label(self.sequence, style=f'{STYLE}.TLabel', text='Playground step sketch' if sandbox else
                  'Project MIDI regions appear in Arrangement').grid(
                      row=0, column=0, columnspan=STEPS_PER_BAR + 1, sticky='w')
        for row, (label, _) in enumerate(ROWS, 1):
            ttk.Label(self.sequence, style=f'{STYLE}.TLabel', text=label, width=9).grid(row=row, column=0, sticky='w')
            for col in range(1, STEPS_PER_BAR + 1):
                on = (row, col) in self.steps if sandbox else False
                button = ttk.Button(self.sequence, text='●' if on else '·', width=2,
                                    command=lambda r=row, c=col: self.toggle_step(r, c))
                button.grid(row=row, column=col, padx=(4 if col % 4 == 1 else 1, 1), pady=1, sticky='ew')
                self.sequence.columnconfigure(col, weight=1)
                if not sandbox:
                    button.state(['disabled'])

    def update_transfer_targets(self):
        self.transfer_targets = {
            track['name']: track['id'] for track in self.editor.state['tracks']
            if track.get('type', 'audio') == 'midi'
        }
        target = self.transfer_destination.get()
        if target not in self.transfer_targets:
            self.transfer_destination.set(next(iter(self.transfer_targets), ''))
        enabled = self.context.get() == 'Playground' and bool(self.steps) and bool(self.transfer_targets)
        self.transfer_destination_field.configure(
            values=tuple(self.transfer_targets),
            state='readonly' if self.context.get() == 'Playground' and self.transfer_targets else 'disabled')
        self.transfer_button.configure(state='normal' if enabled else 'disabled')

    def transfer_steps(self):
        if self.context.get() != 'Playground':
            raise ValueError('Switch to Playground before transferring its draft')
        target = self.transfer_targets.get(self.transfer_destination.get())
        if target is None:
            raise ValueError('Add a MIDI track before transferring this draft')
        if not self.steps:
            raise ValueError('Add at least one step before transferring this draft')
        bpm = self.editor.state.get('tempo', 120)
        data = midi_data(self.steps, bpm)
        self.editor.mutate('import_midi', track_id=target, position=self.editor.playhead,
                           name='Playground step sketch', data=data,
                           origin=pattern_origin(self.steps, bpm))
        self.editor.select_track(target)
        self.context.set('Project')
        self.change_context()
        self.expanded.add('Library')
        self.update_section('Library')
        self.editor.status.configure(text='Playground step sketch added to the selected MIDI track')

    def toggle_step(self, row, column):
        step = row, column
        if step in self.steps:
            self.steps.remove(step)
        else:
            self.steps.add(step)
        self.draw_sequence()
        self.update_summary('Sequencer')

    def compare(self, page):
        bar = ttk.Frame(page, style=f'{STYLE}.TFrame')
        bar.pack(fill='x')
        self.compare_choices = []
        for label in ('A', 'B'):
            choice = ttk.Radiobutton(bar, style=f'{STYLE}.TRadiobutton', text=label,
                                     variable=self.compare_mode, value=label, command=self.change_comparison)
            choice.pack(side='left', padx=4)
            self.compare_choices.append(choice)
        self.compare_play = ttk.Button(bar, text='Play / Pause', command=lambda: self.editor.safe(
            lambda: self.editor.midi_transport('Play / Pause')))
        self.compare_play.pack(side='left', padx=4)
        self.compare_actions = []
        for label, action in (('Save as alternative', self.save_eq), ('Discard candidate', self.discard_eq)):
            button = ttk.Button(bar, text=label, command=lambda run=action: self.editor.safe(run))
            button.pack(side='right', padx=3)
            self.compare_actions.append(button)
        detail = ttk.Frame(page, style=f'{STYLE}.TFrame')
        detail.pack(fill='x', pady=(7, 0))
        self.comparison = ttk.Label(detail, style=f'{STYLE}.TLabel', wraplength=480)
        self.comparison.pack(side='left', fill='x', expand=True)
        self.open_alternative = ttk.Button(detail, text='Open saved alternative',
                                          command=lambda: self.editor.safe(self.open_saved_eq))
        self.open_alternative.pack(side='right', padx=4)

    def change_comparison(self):
        def apply():
            try:
                if self.compare_mode.get() == 'B':
                    if self.context.get() != 'Project' or self.candidate is None:
                        raise ValueError('Stage an EQ alternative first')
                    self.editor.set_eq_audition(self.candidate)
                else:
                    self.editor.set_eq_audition(None)
            finally:
                self.compare_mode.set('B' if self.editor.eq_audition is not None else 'A')
                self.update_compare()
                self.update_summary('Compare')
        self.editor.safe(apply)

    def update_compare(self):
        project = self.context.get() == 'Project'
        ready = project and self.candidate is not None
        for button in (*self.compare_choices, self.compare_play, *self.compare_actions):
            button.configure(state='normal' if ready else 'disabled')
        self.open_alternative.configure(state='normal' if project and self.saved_alternative else 'disabled')
        if ready:
            candidate = self.candidate
            spec = CATALOG[candidate.device['type']]
            value = candidate.device['parameters'][spec.parameter]
            bypassed = ' · Bypassed' if candidate.device['bypassed'] else ''
            text = f'A · Original mix     B · {candidate.label} ({value:+g} {spec.unit}{bypassed})'
            if candidate.target_track not in self.editor.state['membership'].values():
                text += '\nThe destination has no audio regions.'
        elif project and self.saved_alternative:
            text = 'Alternative saved. Open it now or find it in File → Open snapshot.'
        else:
            text = 'Select a high-shelf EQ in Library and stage it on another track.' if project else (
                'EQ alternatives are available in Project.')
        self.comparison.configure(text=text)

    def capture(self, page):
        self.capture_actions.clear()
        ttk.Label(page, style=f'{STYLE}.TLabel', text='Record From').pack(anchor='w')
        actions = ttk.Frame(page, style=f'{STYLE}.TFrame')
        actions.pack(fill='x', pady=(4, 8))
        for label, action in (
            ('Interface input 1', lambda: self.editor.midi_transport('Record')),
            ('Microphone', lambda: self.editor.open_arrangement_capture('Record audio')),
            ('Computer output', lambda: self.editor.open_arrangement_capture('Record computer output')),
        ):
            button = ttk.Button(actions, text=label, command=lambda run=action: self.editor.safe(run))
            button.pack(side='left', padx=(0, 4))
            self.capture_actions.append(button)
        self.internal_capture = ttk.Button(actions, text='Internal arrangement mix',
                                           command=lambda: self.editor.safe(self.editor.capture_internal_mix))
        self.internal_capture.pack(side='left')
        history = ttk.LabelFrame(page, style=f'{STYLE}.TLabelframe', text='Retrospective capture', padding=6)
        history.pack(fill='x')
        ttk.Label(history, style=f'{STYLE}.TLabel', text='Recent source timeline · buffering pending').pack(side='left')
        self.update_capture_context()

    def update_capture_context(self):
        for button in self.capture_actions:
            button.configure(state='normal' if self.context.get() == 'Project' else 'disabled')
        self.internal_capture.configure(state='normal' if self.context.get() == 'Project' else 'disabled')

    def notes(self, page):
        self.notes_button = ttk.Button(page, text='Open Notes rooms', command=self.editor.open_notes)
        self.notes_button.pack(anchor='w')
        energy = ttk.LabelFrame(page, style=f'{STYLE}.TLabelframe', text='Energy map', padding=8)
        energy.pack(fill='x', pady=(7, 0))
        ttk.Label(energy, style=f'{STYLE}.TLabel', text='Timeline annotations · shape, intensity and section notes').pack(anchor='w')
        graph = tk.Canvas(energy, height=42, bg=SHELL, highlightthickness=0)
        graph.pack(fill='x', pady=(4, 0))

        def draw(_event):
            width = graph.winfo_width()
            graph.delete('all')
            for i, title in enumerate(('Intro', 'Build', 'Release')):
                first, last = width*i/3, width*(i+1)/3
                graph.create_rectangle(first, 0, last, 42, outline='#566a80')
                graph.create_text((first+last)/2, 20, text=title, fill='#b4c7db')
        graph.bind('<Configure>', draw)
        ttk.Label(energy, style=f'{STYLE}.TLabel', text='Example sections · layout preview').pack(anchor='w')
        self.update_notes_context()

    def update_notes_context(self):
        self.notes_button.configure(state='normal' if self.context.get() == 'Project' else 'disabled')
        self.update_capture_context()

    def scratchpad(self, page):
        self.references = {}
        for title, key in (('Pinned references', 'pins'), ('Clipboard history', 'clipboard')):
            box = ttk.LabelFrame(page, style=f'{STYLE}.TLabelframe', text=title, padding=4)
            box.pack(side='left', fill='both', expand=True, padx=(0, 4))
            tree = ttk.Treeview(box, style=f'{STYLE}.Treeview', show='tree', height=4)
            tree.column('#0', width=180)
            tree.pack(fill='both', expand=True)
            self.references[key] = tree

    def update_scratchpad(self):
        for key, tree in self.references.items():
            tree.delete(*tree.get_children())
            for identity, label in getattr(self, key)[self.context.get()]:
                tree.insert('', 'end', iid=identity, text=label)
