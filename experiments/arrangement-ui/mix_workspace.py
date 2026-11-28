"""Desktop mixer and track device-chain workspaces."""
import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

import workspace as ws
from devices import CATALOG, FAMILIES, STAGES
from slice import encode


class MixWorkspace:
    def __init__(self, editor):
        self.editor = editor
        self.window = tk.Toplevel(editor.root)
        self.window.title('Music Project | Mixer and Devices')
        self.window.geometry('880x555')
        self.tabs = ttk.Notebook(self.window)
        self.tabs.pack(fill='both', expand=True, padx=10, pady=10)
        self.mixer = ttk.Frame(self.tabs, padding=12)
        self.devices = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.mixer, text='Mixer')
        self.tabs.add(self.devices, text='Devices')
        self.preview_job = self.preview_data = None
        self.preview_source = None
        self.current_workspace = None
        self.build_mixer()
        self.build_devices()
        self.window.protocol('WM_DELETE_WINDOW', self.window.withdraw)
        self.refresh()

    def open(self, tab):
        self.refresh()
        self.tabs.select(tab)
        self.window.deiconify()
        self.window.lift()

    def build_mixer(self):
        columns = ('volume', 'pan', 'mute', 'solo', 'devices')
        self.mix_list = ttk.Treeview(self.mixer, columns=columns, show='tree headings', height=10, selectmode='browse')
        self.mix_list.heading('#0', text='Track')
        for column in columns:
            self.mix_list.heading(column, text=column.title())
            self.mix_list.column(column, width=126, anchor='center')
        self.mix_list.pack(fill='both', expand=True)
        self.mix_list.bind('<<TreeviewSelect>>', lambda _: self.load_mix())
        row = ttk.Frame(self.mixer)
        row.pack(fill='x', pady=(12, 0))
        self.volume, self.pan = tk.DoubleVar(value=1), tk.DoubleVar(value=0)
        self.mute, self.solo = tk.BooleanVar(), tk.BooleanVar()
        for label, value, low, high in [('Volume', self.volume, 0, 1), ('Pan', self.pan, -1, 1)]:
            ttk.Label(row, text=label).pack(side='left', padx=(4, 3))
            ttk.Scale(row, variable=value, from_=low, to=high, length=95).pack(side='left', padx=3)
        for label, value in [('Mute', self.mute), ('Solo', self.solo)]:
            ttk.Checkbutton(row, text=label, variable=value).pack(side='left', padx=4)
        ttk.Button(row, text='Apply track', command=lambda: self.editor.safe(self.apply_mix)).pack(side='right')
        ttk.Button(row, text='Open devices', command=self.open_selected_devices).pack(side='right', padx=5)

    def build_devices(self):
        row = ttk.Frame(self.devices)
        row.pack(fill='x')
        ttk.Label(row, text='Track').pack(side='left')
        self.track = ttk.Combobox(row, state='readonly', width=23)
        self.track.pack(side='left', padx=5)
        self.track.bind('<<ComboboxSelected>>', lambda _: self.refresh_chain())
        self.kind = ttk.Combobox(row, state='readonly', width=24)
        self.kind.pack(side='right', padx=5)
        ttk.Button(row, text='Add device', command=lambda: self.editor.safe(self.add)).pack(side='right')
        self.family = ttk.Combobox(row, state='readonly', values=FAMILIES, width=16)
        self.family.pack(side='right', padx=5)
        self.family.current(0)
        self.family.bind('<<ComboboxSelected>>', lambda _: self.load_catalog())
        self.load_catalog()
        self.chain = ttk.Treeview(self.devices, columns=('parameter', 'state'), show='tree headings', height=6, selectmode='browse')
        self.chain.heading('#0', text='Signal order')
        self.chain.heading('parameter', text='Setting')
        self.chain.heading('state', text='State')
        self.chain.column('state', width=126)
        self.chain.pack(fill='both', expand=True, pady=8)
        self.chain.bind('<<TreeviewSelect>>', lambda _: self.load_device())
        tools = ttk.Frame(self.devices)
        tools.pack(fill='x')
        self.parameter_label = ttk.Label(tools, text='Select a device')
        self.parameter_label.pack(side='left')
        self.parameter = ttk.Entry(tools, width=9)
        self.parameter.pack(side='left', padx=5)
        self.bypass = tk.BooleanVar()
        ttk.Checkbutton(tools, text='Bypass', variable=self.bypass).pack(side='left')
        ttk.Button(tools, text='Apply', command=lambda: self.editor.safe(self.apply_device)).pack(side='left', padx=4)
        for label, fn in [('Move up', lambda: self.move(-1)), ('Move down', lambda: self.move(1)),
                          ('Remove', self.remove)]:
            ttk.Button(tools, text=label, command=lambda action=fn: self.editor.safe(action)).pack(side='right', padx=3)
        live = ttk.Frame(self.devices)
        live.pack(fill='x', pady=(6, 0))
        self.meters = {}
        for name in ('Input', 'Output'):
            ttk.Label(live, text=name).pack(side='left', padx=(0, 4))
            meter = ttk.Progressbar(live, maximum=1, length=85)
            meter.pack(side='left', padx=(0, 5))
            value = ttk.Label(live, width=12)
            value.pack(side='left', padx=(0, 8))
            self.meters[name] = meter, value

        preview = ttk.LabelFrame(self.devices, text='Offline track preview', padding=8)
        preview.pack(fill='x', pady=(12, 0))
        ttk.Label(preview, text='Preview-ready devices render here. Settings-only controls save values for future processing.').pack(anchor='w')
        row = ttk.Frame(preview)
        row.pack(fill='x', pady=(6, 0))
        ttk.Button(row, text='Render comparison', command=lambda: self.editor.safe(self.render)).pack(side='left')
        self.save_preview = ttk.Button(row, text='Save processed WAV', state='disabled',
                                       command=lambda: self.editor.safe(self.write_preview))
        self.save_preview.pack(side='left', padx=5)
        self.preview_status = ttk.Label(preview, text='Pre-fader mono comparison')
        self.preview_status.pack(anchor='w', pady=(4, 0))

    def refresh(self):
        previous = self.mix_list.selection()
        current_track = self.track.get()
        self.tracks = {name: self.track_state(identity) for name, identity in self.editor.labels.items()}
        self.mix_list.delete(*self.mix_list.get_children())
        for track in self.tracks.values():
            self.mix_list.insert('', 'end', iid=track['id'], text=track['name'],
                                 values=(f'{track["volume"]:.0%}', f'{track["pan"]:+.2f}',
                                         'On' if track['mute'] else '', 'On' if track['solo'] else '',
                                         len(track.get('devices', []))))
        current = previous[0] if previous and self.mix_list.exists(previous[0]) else (
            self.editor.labels.get(self.editor.track.get()))
        if current:
            self.mix_list.selection_set(current)
        self.load_mix()
        self.track['values'] = list(self.tracks)
        self.track.set(current_track if current_track in self.tracks else self.editor.track.get())
        if self.current_workspace != self.editor.key:
            self.current_workspace = self.editor.key
            self.invalidate_preview()
        self.refresh_chain()

    def track_state(self, identity):
        return next(track for track in self.editor.state['tracks'] if track['id'] == identity)

    def load_mix(self):
        selected = self.mix_list.selection()
        if selected:
            track = self.track_state(selected[0])
            for field in ('volume', 'pan', 'mute', 'solo'):
                getattr(self, field).set(track[field])

    def apply_mix(self):
        selected = self.mix_list.selection()
        if selected:
            self.editor.mutate('track_controls', selected[0], volume=self.volume.get(),
                               pan=self.pan.get(), mute=self.mute.get(), solo=self.solo.get())

    def open_selected_devices(self):
        selected = self.mix_list.selection()
        if selected:
            name = next(name for name, track in self.tracks.items() if track['id'] == selected[0])
            self.track.set(name)
            self.refresh_chain()
            self.tabs.select(1)

    def refresh_chain(self, select=None):
        selected = self.chain.selection()
        track = self.tracks.get(self.track.get())
        self.update_meters()
        if track is None:
            self.chain.delete(*self.chain.get_children())
            self.load_device()
            return
        if self.preview_source != (self.editor.key, track['id']):
            self.invalidate_preview()
        self.chain.delete(*self.chain.get_children())
        for index, node in enumerate(track.get('devices', []), 1):
            spec = CATALOG[node['type']]
            self.chain.insert('', 'end', iid=node['id'], text=f'{index}. {spec.name}',
                              values=(f'{node["parameters"][spec.parameter]:+.1f} {spec.unit}',
                                      'Bypassed' if node['bypassed'] else 'Live + preview' if node['type'] in STAGES else 'Settings only'))
        identity = select or (selected[0] if selected else None)
        if identity and self.chain.exists(identity):
            self.chain.selection_set(identity)
        elif self.chain.get_children():
            self.chain.selection_set(self.chain.get_children()[0])
        self.load_device()

    def selected_device(self):
        selected = self.chain.selection()
        return next((node for node in self.tracks.get(self.track.get(), {}).get('devices', [])
                     if selected and node['id'] == selected[0]), None)

    def load_device(self):
        node = self.selected_device()
        self.parameter.delete(0, 'end')
        self.bypass.set(False)
        if node:
            spec = CATALOG[node['type']]
            self.parameter_label.config(text=f'{spec.label} ({spec.unit})' if spec.unit else spec.label)
            self.parameter.insert(0, str(node['parameters'][spec.parameter]))
            self.bypass.set(node['bypassed'])
        else:
            self.parameter_label.config(text='Select a device')

    def update_meters(self):
        track = self.tracks.get(self.track.get())
        transport = self.editor.transport
        peaks = transport.peaks(track['id']) if transport and track else (0., 0.)
        for (meter, label), peak in zip(self.meters.values(), peaks):
            meter['value'] = min(1., peak)
            label.configure(text=self.db(peak))

    def edit(self, operation, identity=None, **fields):
        if self.track.get() not in self.tracks:
            raise ValueError('Add a track in Arrangement first')
        track = self.tracks[self.track.get()]['id']
        self.editor.mutate('track_devices', track, operation=operation, device_id=identity, **fields)
        self.refresh()

    def load_catalog(self):
        self.kinds = tuple(key for key, spec in CATALOG.items() if spec.family == self.family.get())
        self.kind['values'] = [CATALOG[key].name for key in self.kinds]
        self.kind.current(0)

    def add(self):
        self.edit('add', kind=self.kinds[self.kind.current()])
        self.refresh_chain(self.chain.get_children()[-1])

    def apply_device(self):
        node = self.selected_device()
        if node:
            parameter = CATALOG[node['type']].parameter
            self.edit('update', node['id'], parameters={parameter: float(self.parameter.get())},
                      bypassed=self.bypass.get())

    def remove(self):
        node = self.selected_device()
        if node:
            self.edit('remove', node['id'])

    def move(self, offset):
        node = self.selected_device()
        if node:
            tracks = self.chain.get_children()
            index = tracks.index(node['id']) + offset
            if 0 <= index < len(tracks):
                self.edit('move', node['id'], index=index)

    def invalidate_preview(self):
        self.preview_data = None
        self.preview_source = None
        self.save_preview.config(state='disabled')
        self.preview_status.config(text='Pre-fader mono comparison')

    def render(self):
        if self.preview_job:
            return
        if self.track.get() not in self.tracks:
            raise ValueError('Add a track in Arrangement first')
        key, track = self.editor.key, self.tracks[self.track.get()]['id']
        self.invalidate_preview()
        self.preview_status.config(text='Rendering…')
        self.preview_job = self.editor.pool.submit(ws.preview_track, self.editor.store, key, track)
        self.window.after(40, lambda: self.poll_preview(key, track))

    def poll_preview(self, key, track):
        if not self.preview_job.done():
            self.window.after(40, lambda: self.poll_preview(key, track))
            return
        job, self.preview_job = self.preview_job, None
        if (key, track) != (self.editor.key, self.tracks.get(self.track.get(), {}).get('id')):
            return
        try:
            dry, processed = job.result()
        except (OSError, ValueError) as exc:
            self.preview_status.config(text=str(exc))
            return
        self.preview_source = key, track
        self.preview_data = processed
        peak = lambda samples: max(map(abs, samples), default=0.0)
        self.preview_status.config(text=f'{len(dry) / ws.ar.RATE:.2f} s · dry peak {self.db(peak(dry))} · processed peak {self.db(peak(processed))}')
        self.save_preview.config(state='normal')

    @staticmethod
    def db(peak):
        return f'{20 * math.log10(peak):+.1f} dBFS' if peak else 'silence'

    def write_preview(self):
        if self.preview_data is None:
            return
        path = filedialog.asksaveasfilename(parent=self.window, defaultextension='.wav', filetypes=[('WAV', '*.wav')])
        if path:
            data = encode((value * 32768 for value in self.preview_data), ws.ar.RATE)
            with Path(path).open('xb') as stream:
                stream.write(data)
