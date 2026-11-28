"""Windows MIDI observation and manufacturer-based control group references."""
import ctypes as C
import os
import json
import math
from queue import Empty, Full, Queue
import tkinter as tk
from tkinter import ttk
import webbrowser
from effect_test import EFFECT_TARGETS
from panel_layouts import LAYOUTS, MCU, TRANSPORT
from front_panels import PANELS
from mininova_rows import PROFILE as MININOVA, ROWS, FIRST_ROW, KNOBS

CHARTS = {
    'Tascam Model 12': (
        'https://www.tascam.eu/en/docs/Model12_DAW_Control_RevC.pdf',
        ('Channel faders', '1–6 plus stereo strips 7/8 and 9/10'),
        ('Master section', 'MAIN fader and assignable function controls'),
        ('Transport', 'Rewind, fast-forward, stop, play and record'),
        ('Screen and MULTI JOG', 'Navigation and control depend on the selected DAW mode'),
        ('Analog controls', 'Gain, EQ and other mixer controls may not send MIDI'),
    ),
    'Novation MiniNova': (
        'https://userguides.novationmusic.com/hc/en-gb/articles/29023680556562-MiniNova-hardware-overview',
        ('Keyboard and wheels', '37 velocity-sensitive keys, pitch bend and modulation'),
        ('Perform section', 'Four Tweak controls, Perform Row selector and Filter'),
        ('Pads and arpeggiator', 'Eight pads, Animate/Arpeggiate, Hold, On, Latch and Tempo'),
        ('Patch and edit controls', 'Data, patch arrows and menu controls. Use Learn to check MIDI output.'),
        ('Microphone and volume', 'Vocoder input and audio output level controls'),
    ),
    'Arturia KeyLab 49': (
        'https://downloads.arturia.com/products/keylab-essential-49/manual/keylab-essential_Manual_1_0_0_EN.pdf',
        ('Keyboard and wheels', 'Keys, pitch bend and modulation'),
        ('Mixer controls', 'Faders and encoders in models that provide them'),
        ('Pads', 'Performance pads, with behavior determined by mode or preset'),
        ('DAW controls', 'Transport and navigation, with layout varying by generation'),
        ('Device mode', 'Select a DAW or User mode and learn each control on the connected model'),
    ),
}

ACTIONS = (*TRANSPORT, 'Selected track volume')


class MidiCaps(C.Structure):
    _fields_ = [('manufacturer', C.c_uint16), ('product', C.c_uint16), ('version', C.c_uint32),
                ('name', C.c_wchar * 32), ('support', C.c_uint32)]


class MidiInput:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('MIDI input is available in the Windows build')
        self.api = C.WinDLL('winmm')
        callback_type = C.WINFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_size_t, C.c_size_t, C.c_size_t)
        self.callback = callback_type(self.receive)
        self.api.midiInGetNumDevs.argtypes = []
        self.api.midiInGetDevCapsW.argtypes = [C.c_size_t, C.POINTER(MidiCaps), C.c_uint]
        self.api.midiInOpen.argtypes = [C.POINTER(C.c_void_p), C.c_uint, callback_type, C.c_size_t, C.c_uint32]
        for name in ('midiInStart', 'midiInStop', 'midiInReset', 'midiInClose'):
            getattr(self.api, name).argtypes = [C.c_void_p]
        self.messages = Queue(maxsize=256)
        self.handle = C.c_void_p()

    def receive(self, _handle, event, _instance, message, _timestamp):
        if event == 0x3C3:  # MIM_DATA
            try:
                self.messages.put_nowait(message)
            except Full:
                pass

    def devices(self):
        result = []
        for index in range(self.api.midiInGetNumDevs()):
            info = MidiCaps()
            if self.api.midiInGetDevCapsW(index, C.byref(info), C.sizeof(info)) == 0:
                result.append((index, info.name))
        return result

    def open(self, index):
        self.close()
        result = self.api.midiInOpen(C.byref(self.handle), index, self.callback, 0, 0x30000)
        if result:
            raise RuntimeError(f'Could not open MIDI port (Windows error {result}). Close other MIDI apps and retry.')
        result = self.api.midiInStart(self.handle)
        if result:
            self.close()
            raise RuntimeError(f'Could not start MIDI input (Windows error {result})')

    def close(self):
        if self.handle:
            self.api.midiInStop(self.handle)
            self.api.midiInReset(self.handle)
            # Keep callback and handle alive if Windows has not released the port.
            result = self.api.midiInClose(self.handle)
            if result:
                raise RuntimeError(f'Could not close MIDI port (Windows error {result})')
            self.handle = C.c_void_p()
        self.read()

    def read(self):
        result = []
        for _ in range(256):
            try:
                result.append(self.messages.get_nowait())
            except Empty:
                break
        return result


def decode(message):
    status, a, b = (message & 255, (message >> 8) & 127, (message >> 16) & 127)
    channel, kind = (status & 15) + 1, status & 240
    if kind in (128, 144):
        return ('Note', channel, a), b if kind == 144 else 0, 127
    if kind == 176:
        return ('CC', channel, a), b, 127
    if kind == 224:
        return ('Pitch bend', channel, 0), a | (b << 7), 16383
    return None


class MappingPanel(ttk.Frame):
    def __init__(self, parent, editor):
        super().__init__(parent, padding=12)
        self.editor = editor
        self.midi = None
        self.connections = {}
        self.ports = []
        self.active_port = None
        self.pending = None
        self.previous = {}
        self.path = editor.store.root / 'midi-mappings.json'
        self.bindings = self.load()
        self.panel_path = self.path.with_name('visual-mappings.json')
        self.controls = json.loads(self.panel_path.read_text(encoding='utf-8')) if self.panel_path.exists() else {}
        self.visual_pending = None
        self.selector_pending = None
        self.selector_path = self.path.with_name('mininova-selector.json')
        self.selector_bindings = json.loads(self.selector_path.read_text(encoding='utf-8')) if self.selector_path.exists() else {}
        self.active_rows = {}
        self.selected_control = None
        self.preview_key = None
        self.preview = {}
        self.indicators = {}
        self.visual_values = {}
        header = ttk.Frame(self)
        header.pack(fill='x')
        self.profile = ttk.Combobox(header, state='readonly', values=list(CHARTS), width=24)
        self.profile.current(0)
        self.profile.pack(side='left')
        self.profile.bind('<<ComboboxSelected>>', lambda _: self.profile_changed())
        ttk.Button(header, text='Manufacturer diagram', command=self.diagram).pack(side='left', padx=6)
        self.section = ttk.Combobox(header, state='readonly', width=26)
        self.section.pack(side='right', padx=4)
        ttk.Label(header, text='Jump to').pack(side='right')
        self.section.bind('<<ComboboxSelected>>', lambda _: self.jump_section())
        self.chart = ttk.Treeview(self, columns=('group', 'controls'), show='headings', height=3)
        self.chart.heading('group', text='Panel area')
        self.chart.heading('controls', text='Controls')
        self.chart.column('group', width=160)
        self.chart.column('controls', width=570)
        self.chart.pack(fill='x', pady=8)
        self.show_chart()
        self.set_sections()
        ports = ttk.Frame(self)
        ports.pack(fill='x')
        self.port = ttk.Combobox(ports, state='readonly', width=33)
        self.port.pack(side='left')
        ttk.Button(ports, text='Scan MIDI', command=lambda: editor.safe(self.scan)).pack(side='left', padx=4)
        ttk.Button(ports, text='Connect port', command=lambda: editor.safe(self.connect)).pack(side='left', padx=4)
        ttk.Button(ports, text='Disconnect port', command=lambda: editor.safe(lambda: self.disconnect(selected=True))).pack(side='left')
        actions = ttk.Frame(self)
        actions.pack(fill='x', pady=(10, 0))
        self.action = ttk.Combobox(actions, state='readonly', values=ACTIONS, width=24)
        self.action.current(0)
        self.action.pack(side='left')
        ttk.Button(actions, text='Learn next control', command=self.learn).pack(side='left', padx=4)
        ttk.Button(actions, text='Clear mapping', command=lambda: editor.safe(self.clear)).pack(side='left', padx=4)
        controls = ttk.Frame(self)
        controls.pack(fill='x', pady=(8, 0))
        ttk.Label(controls, text='Control target').pack(side='left')
        self.target = ttk.Combobox(controls, state='readonly', width=29)
        self.target.pack(side='left', padx=6)
        self.target.bind('<Button-1>', lambda _: self.refresh_targets())
        ttk.Button(controls, text='Apply track volumes', command=lambda: editor.safe(self.apply_volumes)).pack(side='left', padx=4)
        ttk.Button(controls, text='Clear visual mapping', command=lambda: editor.safe(self.clear_visual)).pack(side='left', padx=4)
        self.perform_controls = ttk.Frame(self)
        ttk.Label(self.perform_controls, text='MiniNova Perform Row').pack(side='left')
        self.perform_row = ttk.Combobox(self.perform_controls, state='readonly', values=list(ROWS), width=20)
        self.perform_row.set(FIRST_ROW)
        self.perform_row.pack(side='left', padx=6)
        self.perform_row.bind('<<ComboboxSelected>>', lambda _: self.choose_row())
        ttk.Button(self.perform_controls, text='Learn selector position',
                   command=self.arm_selector).pack(side='left', padx=3)
        self.row_status = ttk.Label(self.perform_controls, text='Set in app')
        self.row_status.pack(side='left', padx=6)
        self.perform_controls.pack(fill='x', pady=(6, 0))
        self.perform_controls.pack_forget()
        panel_frame = ttk.Frame(self)
        self.panel_frame = panel_frame
        panel_frame.pack(fill='both', expand=True, pady=6)
        panel_frame.columnconfigure(0, weight=1)
        panel_frame.rowconfigure(0, weight=1)
        vertical = ttk.Scrollbar(panel_frame)
        vertical.grid(row=0, column=1, sticky='ns')
        horizontal = ttk.Scrollbar(panel_frame, orient='horizontal')
        horizontal.grid(row=1, column=0, sticky='ew')
        self.panel = tk.Canvas(panel_frame, height=260, background='#111821', highlightthickness=0,
                               takefocus=True, yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.panel.grid(row=0, column=0, sticky='nsew')
        vertical.config(command=self.panel.yview)
        horizontal.config(command=self.panel.xview)
        self.panel.bind('<MouseWheel>', lambda event: self.panel.yview_scroll(-event.delta // 120, 'units'))
        self.panel.bind('<Up>', lambda _: self.panel.yview_scroll(-1, 'units'))
        self.panel.bind('<Down>', lambda _: self.panel.yview_scroll(1, 'units'))
        self.panel.bind('<Configure>', lambda _: self.draw_panel())
        self.panel.bind('<Button-1>', self.click_panel)
        self.panel.bind('<Motion>', self.hover_panel)
        self.panel.bind('<Leave>', lambda _: self.panel_hint.config(text=''))
        self.panel.bind('<Left>', lambda _: self.move_selection(-1))
        self.panel.bind('<Right>', lambda _: self.move_selection(1))
        self.panel.bind('<Return>', lambda _: self.arm_visual(self.selected_control))
        self.panel.bind('<space>', lambda _: self.arm_visual(self.selected_control))
        self.panel_detail = ttk.Label(self, text='Choose a target, click a control, then move it on the hardware.')
        self.panel_detail.pack(anchor='w')
        self.panel_hint = ttk.Label(self, text='')
        self.panel_hint.pack(anchor='w')
        self.refresh_targets()
        self.status = ttk.Label(self, text='Connect a MIDI port and move a control.')
        self.status.pack(anchor='w', pady=6)
        self.saved = ttk.Label(self, justify='left')
        self.saved.pack(anchor='w')
        self.port.bind('<<ComboboxSelected>>', lambda _: self.select_port())
        self.show_bindings()
        self.after(25, self.poll)

    def load(self):
        import json
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding='utf-8'))
            return {name: value for name, value in data.items() if name in ACTIONS}
        return {}

    def save(self):
        import json
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.bindings), encoding='utf-8')
        temporary.replace(self.path)
        self.show_bindings()

    def show_chart(self):
        self.chart.delete(*self.chart.get_children())
        for group, controls in CHARTS[self.profile.get()][1:]:
            self.chart.insert('', 'end', values=(group, controls))

    def profile_changed(self):
        name = next((name for name, (_, profile) in self.connections.items()
                     if profile == self.profile.get()), '')
        self.port.set(name)
        self.select_port()
        self.selected_control = None
        self.show_chart()
        self.set_sections()
        self.draw_panel()
        self.panel.xview_moveto(0)
        self.panel.yview_moveto(0)

    def set_sections(self):
        areas = PANELS[self.profile.get()].areas
        self.section['values'] = ('Entire panel', *(title for _, _, _, _, title in areas))
        self.section.current(0)

    def jump_section(self):
        if not self.panel_height:
            return
        if self.section.current() == 0:
            self.panel.xview_moveto(0)
            self.panel.yview_moveto(0)
            return
        area = self.section_offsets.get(self.section.get())
        if area:
            x, y = area
            self.panel.xview_moveto(x / self.panel_width)
            self.panel.yview_moveto(y / self.panel_height)

    def select_port(self):
        self.active_port = self.port.get() if self.port.get() in self.connections else None
        self.pending = self.visual_pending = self.selector_pending = None
        if self.profile.get() == MININOVA:
            self.perform_controls.pack(fill='x', pady=(6, 0), before=self.panel_frame)
            self.perform_row.set(self.active_rows.get(self.active_port, FIRST_ROW))
            self.row_status.config(text='Set in app')
        else:
            self.perform_controls.pack_forget()
        self.draw_panel()

    def choose_row(self):
        self.active_rows[self.active_port] = self.perform_row.get()
        self.pending = self.visual_pending = self.selector_pending = None
        self.row_status.config(text='Set in app')
        self.draw_panel()

    def arm_selector(self):
        if not self.active_port:
            self.panel_detail.config(text='Connect the MiniNova MIDI port first.')
            return
        self.visual_pending = self.pending = None
        self.selector_pending = self.active_port, self.perform_row.get()
        self.panel_detail.config(text='Move only the Perform Row selector to this position. Unrelated MIDI can be learned if sent first.')

    def set_hardware_row(self, port, row):
        self.active_rows[port] = row
        if self.active_port == port and self.profile.get() == MININOVA:
            self.perform_row.set(row)
            self.row_status.config(text='Matched incoming MIDI')
            self.draw_panel()

    def panel_key(self, label, port=None, profile=None):
        profile = profile or self.profile.get()
        port = port or self.active_port
        key = [profile, port, label]
        if profile == MININOVA and label in KNOBS:
            key.append(getattr(self, 'active_rows', {}).get(port, FIRST_ROW))
        return json.dumps(key)

    def mapped_visual(self, key):
        parsed = json.loads(key)
        if key in self.controls:
            return True
        return len(parsed) == 4 and parsed[3] == FIRST_ROW and json.dumps(parsed[:3]) in self.controls

    def controls_on_panel(self):
        return {name: (kind, local) for _, row in LAYOUTS[self.profile.get()] for name, kind, local in row}

    def draw_panel(self):
        self.panel.delete('all')
        self.indicators.clear()
        self.control_tags = {}
        self.row_tags = {}
        self.section_offsets = {}
        self.panel_height = 0
        width = self.panel.winfo_width()
        if width < 100:
            return
        profile = self.profile.get()
        art = PANELS[profile]
        scale = max(.72, min(1.2, (width-16) / art.width))
        self.panel_scale = scale
        self.panel_width = art.width * scale + 16
        self.panel_height = art.height * scale + 16
        self.panel.configure(scrollregion=(0, 0, self.panel_width, self.panel_height))

        def box(x1, y1, x2, y2):
            return tuple(8 + point * scale for point in (x1, y1, x2, y2))

        heading = ('Segoe UI', -max(9, round(13 * scale)), 'bold')
        label_font = ('Segoe UI', -max(7, round(11 * scale)))
        self.panel.create_rectangle(*box(0, 0, art.width, art.height), fill='#1d2a39', outline='#7890a8', width=2)
        self.panel.create_text(*box(18, 18, 0, 0)[:2], anchor='w', text=profile, fill='#ffffff', font=heading)
        for x1, y1, x2, y2, title in art.areas:
            self.section_offsets[title] = box(x1, y1, x2, y2)[:2]
            self.panel.create_rectangle(*box(x1, y1, x2, y2), fill='#233449', outline='#52687e')
            self.panel.create_text(*box((x1+x2)/2, y1+12, 0, 0)[:2], text=title,
                                   fill='#e2eefb', font=heading)

        if profile == MININOVA:
            self.draw_perform_matrix(box, label_font)

        for index, (label, (kind, local)) in enumerate(self.controls_on_panel().items()):
            x, y, legend = art.controls[label]
            if profile == MININOVA and label == "Perform Row":
                continue
            x, y = 8 + x*scale, 8 + y*scale
            tag = f'control{index}'
            self.control_tags[tag] = label
            key = self.panel_key(label)
            mapped = self.mapped_visual(key)
            armed = self.visual_pending is not None and self.visual_pending[0] == key
            color = '#a9b4c0' if local else '#71e0bf' if mapped else '#dae6f4'
            value = self.visual_values.get(key, .5)
            hit_width = 17*scale if label.startswith(('Low cut ', 'INST ')) else 22*scale
            self.panel.create_rectangle(x-hit_width, y-15*scale, x+hit_width, y+23*scale,
                                        fill='#30415a' if self.selected_control == label else '#233449',
                                        outline='#ffd586' if armed else '', tags=tag)
            if kind == 'Fader':
                self.panel.create_line(x, y-16*scale, x, y+10*scale, fill='#101722', width=4, tags=tag)
                handle = y + (10-26*value)*scale
                item = self.panel.create_rectangle(x-10*scale, handle-3, x+10*scale, handle+3,
                                                  fill=color, outline='#101722', tags=tag)
                self.indicators[label] = kind, x, y, item
            elif kind == 'Knob':
                radius = 9*scale
                self.panel.create_oval(x-radius, y-radius, x+radius, y+radius,
                                       fill='#111821', outline=color, width=1, tags=tag)
                angle = math.radians(135+270*value)
                item = self.panel.create_line(x, y, x+radius*math.cos(angle), y+radius*math.sin(angle),
                                             fill=color, width=2, tags=tag)
                self.indicators[label] = kind, x, y, item
            else:
                shape = 11 if kind == 'Switch' else 8
                self.panel.create_rectangle(x-shape*scale, y-6*scale, x+shape*scale, y+6*scale,
                                            fill='#111821', outline=color, tags=tag)
            self.panel.create_text(x, y+16*scale, width=70*scale, text=legend,
                                   fill=color, font=label_font, tags=tag)

    def draw_perform_matrix(self, box, font):
        active = self.active_rows.get(self.active_port, FIRST_ROW)
        names = ('Tweak', 'FX / Tweak', 'Filter', 'Filter Env', 'Amp Env', 'Oscillator')
        self.panel.create_rectangle(*box(995, 59, 1010, 166), fill='#111821', outline='#52687e')
        for i, (row, legends) in enumerate(ROWS.items()):
            y = 63 + i * 19
            tag = f'perform-row-{i}'
            self.row_tags[tag] = row
            selected = row == active
            foreground = '#f4fff9' if selected else '#c9d9ec'
            self.panel.create_rectangle(*box(567, y-9, 946, y+9),
                                        fill='#335d69' if selected else '#293d54', outline='', tags=tag)
            self.panel.create_oval(*box(571, y-3, 577, y+3),
                                   fill='#71e0bf' if selected else '#647a91', outline='', tags=tag)
            self.panel.create_text(*box(582, y, 0, 0)[:2], text=names[i], anchor='w',
                                   fill=foreground, font=font, tags=tag)
            for knob, legend in zip(KNOBS, legends):
                x = PANELS[MININOVA].controls[knob][0]
                self.panel.create_text(*box(x, y, 0, 0)[:2], text=legend, fill=foreground, font=font, tags=tag)
            self.panel.create_rectangle(*box(983, y-8, 1021, y+8),
                                        fill='#71e0bf' if selected else '#2e435b',
                                        outline='#52687e', tags=tag)
        self.panel.create_text(*box(1002, 189, 0, 0)[:2], text='Perform row', fill='#e2eefb', font=font)

    def pointed_control(self):
        return next((self.control_tags[tag] for tag in self.panel.gettags('current')
                     if tag in self.control_tags), None)

    def click_panel(self, _event):
        for tag in self.panel.gettags('current'):
            if tag in self.row_tags:
                self.perform_row.set(self.row_tags[tag])
                self.choose_row()
                return
        self.arm_visual(self.pointed_control())

    def hover_panel(self, _event):
        label = self.pointed_control()
        if label:
            kind, local = self.controls_on_panel()[label]
            self.panel_hint.config(text=f'{label} · {kind}' + (' · Hardware only' if local else ''))
        else:
            self.panel_hint.config(text='')

    def move_selection(self, delta):
        labels = list(self.controls_on_panel())
        current = labels.index(self.selected_control) if self.selected_control in labels else 0
        self.selected_control = labels[(current + delta) % len(labels)]
        self.visual_pending = None
        self.draw_panel()
        x, y, _ = PANELS[self.profile.get()].controls[self.selected_control]
        if not self.panel.canvasx(0) <= x*self.panel_scale <= self.panel.canvasx(self.panel.winfo_width()):
            self.panel.xview_moveto(x*self.panel_scale / self.panel_width)
        if not self.panel.canvasy(0) <= y*self.panel_scale <= self.panel.canvasy(self.panel.winfo_height()):
            self.panel.yview_moveto(y*self.panel_scale / self.panel_height)

    def refresh_targets(self):
        self.targets = dict(self.editor.labels)
        self.targets.update(self.editor.effect_targets())
        choices = (*self.targets, *EFFECT_TARGETS, *TRANSPORT)
        self.target['values'] = choices
        if self.target.get() not in choices:
            self.target.set(self.editor.track.get())

    def arm_visual(self, label):
        if not label:
            return
        self.panel.focus_set()
        self.selected_control = label
        self.draw_panel()
        _, local = self.controls_on_panel()[label]
        self.visual_pending = self.pending = self.selector_pending = None
        if label == 'Perform Row' and self.profile.get() == MININOVA:
            self.perform_row.focus_set()
            self.panel_detail.config(text='Choose a Perform Row above or learn MIDI for the selected position.')
            return
        if local:
            self.panel_detail.config(text=f'{label} is a hardware control. Use Effects test to check its audio response.')
            return
        if not self.active_port:
            self.panel_detail.config(text='Connect your MIDI port before learning.')
            return
        self.refresh_targets()
        name = label if label in TRANSPORT else self.target.get()
        self.pending = None
        self.visual_pending = self.panel_key(label), label, self.targets.get(name, name)
        self.draw_panel()
        self.panel_detail.config(text=f'Move or press {label} on the hardware to map it to {name}.')

    def save_visual(self):
        temporary = self.panel_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.controls), encoding='utf-8')
        temporary.replace(self.panel_path)
        self.draw_panel()

    def clear_visual(self):
        if self.selected_control:
            self.visual_pending = None
            key = self.panel_key(self.selected_control)
            self.controls.pop(key, None)
            fields = json.loads(key)
            if len(fields) == 4 and fields[3] == FIRST_ROW:
                self.controls.pop(json.dumps(fields[:3]), None)
            self.save_visual()
            self.panel_detail.config(text=f'Cleared {self.selected_control}.')

    def apply_volumes(self):
        if not self.preview or self.preview_key != self.editor.key:
            raise ValueError('Move a mapped track control in this arrangement first.')
        if self.editor.recording:
            raise ValueError('Stop recording before applying track volumes.')
        self.editor.mutate('track_volumes', volumes=self.preview)
        self.preview.clear()
        self.panel_detail.config(text='Track volumes saved to the arrangement.')

    def apply_visual(self, control, value, profile=None):
        target, label = control['target'], control['label']
        if target in EFFECT_TARGETS:
            self.editor.effect_test.set_control(target, value)
            self.panel_detail.config(text=f'{label} → {target} • {value:.0%}. Use Hear processed to audition.')
        elif target.startswith('effect:'):
            if self.editor.queue_midi_effect(target, value):
                self.panel_detail.config(text=f'{label} → arrangement effect • {value:.0%}')
            else:
                self.panel_detail.config(text=f'{label} is mapped to an effect outside this arrangement.')
        else:
            track = next((track for track in self.editor.state['tracks'] if track['id'] == target), None)
            if not track:
                self.panel_detail.config(text=f'{label} is mapped to a track outside this arrangement.')
                return
            if self.preview_key != self.editor.key:
                self.preview.clear()
                self.preview_key = self.editor.key
            self.preview[target] = value
            self.panel_detail.config(text=f'{label} → {track["name"]} • {value:.0%}. Apply to save.')
        port = control['midi'][0]
        if hasattr(self, 'visual_values'):
            self.visual_values[self.panel_key(label, port, profile)] = value
        indicator = self.indicators.get(label) if port == self.active_port and profile == self.profile.get() else None
        if indicator:
            kind, x, y, item = indicator
            scale = self.panel_scale
            if kind == 'Fader':
                handle = y + (10 - 26 * value) * scale
                self.panel.coords(item, x-10*scale, handle-3, x+10*scale, handle+3)
            else:
                angle = math.radians(135 + 270 * value)
                radius = 9 * scale
                self.panel.coords(item, x, y, x+radius*math.cos(angle), y+radius*math.sin(angle))

    def diagram(self):
        webbrowser.open(CHARTS[self.profile.get()][0])

    def scan(self):
        if self.midi is None:
            self.midi = MidiInput()
        self.ports = self.midi.devices()
        self.port['values'] = [name for _, name in self.ports]
        if self.ports and not self.port.get():
            self.port.current(0)
        self.status.config(text=f'{len(self.ports)} MIDI inputs found')

    def connect(self):
        choice = self.port.current()
        if choice < 0:
            raise ValueError('Scan MIDI and select a port')
        index, name = self.ports[choice]
        if sum(label == name for _, label in self.ports) > 1:
            raise ValueError('Windows reports duplicate port names. Connect one of those devices at a time.')
        if name not in self.connections:
            midi = MidiInput()
            midi.open(index)
            self.connections[name] = midi, self.profile.get()
        self.select_port()
        self.status.config(text='Connected: ' + ', '.join(self.connections))

    def disconnect(self, selected=False):
        names = [self.port.get()] if selected else list(self.connections)
        for name in names:
            if name in self.connections:
                self.connections[name][0].close()
                del self.connections[name]
        self.select_port()
        self.previous.clear()
        self.status.config(text='Connected: ' + ', '.join(self.connections) if self.connections else 'MIDI disconnected')

    def learn(self):
        if self.active_port:
            self.visual_pending = self.selector_pending = None
            self.pending = self.action.get()
            self.status.config(text=f'Waiting for a control for {self.pending}')
        else:
            self.status.config(text='Connect a MIDI port first')

    def clear(self):
        self.bindings.pop(self.action.get(), None)
        self.save()

    def show_bindings(self):
        self.saved.config(text='\n'.join(f'{action}: {binding[0]} / {binding[1]}, CH {binding[2]}, #{binding[3]}'
                                         for action, binding in self.bindings.items()))

    def poll(self):
        try:
            for name, (midi, profile) in self.connections.items():
                for message in midi.read():
                    self.handle_message(message, name, profile)
        finally:
            self.after(25, self.poll)

    def handle_message(self, message, port=None, profile=None):
        port = port or self.active_port
        profile = profile or self.profile.get()
        decoded = decode(message)
        if decoded is None:
            return
        identity, value, maximum = decoded
        kind, channel, number = identity
        source = port, identity
        previous = self.previous.get(source, 0)
        self.previous[source] = value
        self.status.config(text=f'{port} • {kind} #{number} • channel {channel} • value {value}')
        binding = [port, *identity]
        selectors = getattr(self, 'selector_bindings', {})
        selector = getattr(self, 'selector_pending', None)
        if profile == MININOVA and kind in ('CC', 'Note') and (kind == 'CC' or value):
            signal = json.dumps([port, *identity, value])
            if selector and selector[0] == port:
                row = selector[1]
                if signal in selectors and selectors[signal] != row:
                    self.selector_pending = None
                    self.panel_detail.config(text='That MIDI message already identifies another row. Select rows in the app if the device sends identical messages.')
                    return
                # Relearning a position replaces its previous signal on this port.
                selectors = {key: value for key, value in selectors.items()
                             if value != row or json.loads(key)[0] != port}
                selectors[signal] = row
                self.selector_bindings = selectors
                temporary = self.selector_path.with_suffix('.tmp')
                temporary.write_text(json.dumps(selectors), encoding='utf-8')
                temporary.replace(self.selector_path)
                self.selector_pending = None
                self.set_hardware_row(port, row)
                self.panel_detail.config(text=f'Selector position learned for {row}.')
                return
            if signal in selectors:
                if self.active_rows.get(port) != selectors[signal]:
                    self.visual_pending = None
                    self.set_hardware_row(port, selectors[signal])
                elif port == self.active_port and self.profile.get() == MININOVA:
                    self.row_status.config(text='Matched incoming MIDI')
                return
        if port == self.active_port and self.visual_pending:
            key, label, target = self.visual_pending
            if target in TRANSPORT:
                if kind == 'Pitch bend' or not value:
                    return
            elif kind not in ('CC', 'Pitch bend'):
                return
            fields = json.loads(key)
            row = fields[3] if len(fields) == 4 else None
            for slot, control in list(self.controls.items()):
                if control['midi'] == binding:
                    existing = json.loads(slot)
                    existing_row = existing[3] if len(existing) == 4 else (
                        FIRST_ROW if existing[0] == MININOVA and existing[2] in KNOBS else None)
                    if row is None or existing_row in (None, row):
                        del self.controls[slot]
            if row == FIRST_ROW:
                self.controls.pop(json.dumps(fields[:3]), None)
            self.controls[key] = {'midi': binding, 'target': target, 'label': label}
            self.visual_pending = None
            self.editor.safe(self.save_visual)
            self.panel_detail.config(text=f'{label} learned. Use the physical control again to test it.')
            return
        if port == self.active_port and self.pending:
            if not value or (kind == 'Pitch bend' and self.pending != 'Selected track volume'):
                return
            self.bindings = {action: existing for action, existing in self.bindings.items() if existing != binding}
            self.bindings[self.pending] = binding
            self.pending = None
            self.editor.safe(self.save)
            return
        for slot, control in self.controls.items():
            if control['midi'] == binding:
                fields = json.loads(slot)
                if fields[0] == MININOVA and fields[2] in KNOBS:
                    active = getattr(self, 'active_rows', {}).get(port, FIRST_ROW)
                    mapped_row = fields[3] if len(fields) == 4 else FIRST_ROW
                    if mapped_row != active:
                        continue
                target = control['target']
                if target in TRANSPORT:
                    if value and not previous:
                        self.editor.safe(lambda: self.editor.midi_transport(target))
                elif not self.editor.recording:
                    self.apply_visual(control, value / maximum, profile)
                return
        for action, saved in self.bindings.items():
            if saved == binding:
                if action == 'Selected track volume' and not self.editor.recording:
                    identity = self.editor.labels.get(self.editor.track.get())
                    if identity:
                        self.editor.set_lane_control(identity, volume=round(value / maximum, 3))
                elif action in TRANSPORT and value and not previous:
                    self.editor.safe(lambda: self.editor.midi_transport(action))
                return
        # Only named control-surface ports opt into automatic transport mapping.
        lowered = port.lower()
        surface = ((profile == 'Tascam Model 12' and 'midiin2' in lowered and 'model 12' in lowered)
                   or (profile == 'Arturia KeyLab 49' and 'keylab' in lowered
                       and ('daw' in lowered or 'midiin2' in lowered)))
        if surface and kind == 'Note' and channel == 1 and number in MCU and value and not previous:
            self.editor.safe(lambda: self.editor.midi_transport(MCU[number]))
