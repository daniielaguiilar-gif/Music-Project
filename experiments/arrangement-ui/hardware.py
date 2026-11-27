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

ACTIONS = ('Play', 'Stop', 'Selected track volume')
PANEL_CONTROLS = {
    'Tascam Model 12': ('Fader', ('1', '2', '3', '4', '5', '6', '7/8', '9/10', 'FX', 'SUB', 'MAIN')),
    'Arturia KeyLab 49': ('Fader', tuple(str(n) for n in range(1, 10))),
    'Novation MiniNova': ('Knob', ('Tweak 1', 'Tweak 2', 'Tweak 3', 'Tweak 4', 'Filter', 'Mod wheel')),
}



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
        self.ports = []
        self.active_port = None
        self.pending = None
        self.previous = {}
        self.path = editor.store.root / 'midi-mappings.json'
        self.bindings = self.load()
        self.panel_path = self.path.with_name('visual-mappings.json')
        self.controls = json.loads(self.panel_path.read_text(encoding='utf-8')) if self.panel_path.exists() else {}
        self.visual_pending = None
        self.selected_control = None
        self.preview_key = None
        self.preview = {}
        self.indicators = {}
        header = ttk.Frame(self)
        header.pack(fill='x')
        self.profile = ttk.Combobox(header, state='readonly', values=list(CHARTS), width=24)
        self.profile.current(0)
        self.profile.pack(side='left')
        self.profile.bind('<<ComboboxSelected>>', lambda _: self.profile_changed())
        ttk.Button(header, text='Manufacturer diagram', command=self.diagram).pack(side='left', padx=6)
        self.chart = ttk.Treeview(self, columns=('group', 'controls'), show='headings', height=3)
        self.chart.heading('group', text='Panel area')
        self.chart.heading('controls', text='Controls')
        self.chart.column('group', width=160)
        self.chart.column('controls', width=570)
        self.chart.pack(fill='x', pady=8)
        self.show_chart()
        ports = ttk.Frame(self)
        ports.pack(fill='x')
        self.port = ttk.Combobox(ports, state='readonly', width=33)
        self.port.pack(side='left')
        ttk.Button(ports, text='Scan MIDI', command=lambda: editor.safe(self.scan)).pack(side='left', padx=4)
        ttk.Button(ports, text='Connect', command=lambda: editor.safe(self.connect)).pack(side='left', padx=4)
        ttk.Button(ports, text='Disconnect', command=lambda: editor.safe(self.disconnect)).pack(side='left')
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
        self.panel = tk.Canvas(self, height=106, background='#18202a', highlightthickness=0, takefocus=True)
        self.panel.pack(fill='x', pady=6)
        self.panel.bind('<Configure>', lambda _: self.draw_panel())
        self.panel.bind('<Left>', lambda _: self.move_selection(-1))
        self.panel.bind('<Right>', lambda _: self.move_selection(1))
        self.panel.bind('<Return>', lambda _: self.arm_visual(self.selected_control))
        self.panel.bind('<space>', lambda _: self.arm_visual(self.selected_control))
        self.panel_detail = ttk.Label(self, text='Choose a target, click a control, then move it on the hardware.')
        self.panel_detail.pack(anchor='w')
        self.refresh_targets()
        self.status = ttk.Label(self, text='Connect a MIDI port and move a control.')
        self.status.pack(anchor='w', pady=6)
        self.saved = ttk.Label(self, justify='left')
        self.saved.pack(anchor='w')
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
        self.visual_pending = None
        self.selected_control = None
        self.show_chart()
        self.draw_panel()

    def panel_key(self, label):
        return json.dumps([self.profile.get(), self.active_port, label])

    def draw_panel(self):
        kind, labels = PANEL_CONTROLS[self.profile.get()]
        self.panel.delete('all')
        self.indicators.clear()
        width = self.panel.winfo_width()
        if width < 100:
            return
        cell = width / len(labels)
        for index, label in enumerate(labels):
            x = cell * (index + .5)
            tag = f'control{index}'
            bound = self.panel_key(label) in self.controls
            color = '#65d9bb' if bound else '#cbd5e1'
            self.panel.create_rectangle(x-cell/2+3, 4, x+cell/2-3, 102, fill='#233041',
                outline='#65d9bb' if self.selected_control == label else '', tags=tag)
            if kind == 'Fader':
                self.panel.create_line(x, 19, x, 66, fill='#0d131b', width=5, tags=tag)
                indicator = self.panel.create_rectangle(x-10, 39, x+10, 47, fill=color, outline='', tags=tag)
            else:
                self.panel.create_oval(x-16, 26, x+16, 58, fill='#101923', outline=color, tags=tag)
                indicator = self.panel.create_line(x, 42, x, 30, fill=color, width=2, tags=tag)
            self.indicators[label] = (kind, x, indicator)
            self.panel.create_text(x, 79, text=label, fill='#ffffff', tags=tag)
            self.panel.create_text(x, 94, text='Mapped' if bound else 'Learn', fill=color, tags=tag)
            self.panel.tag_bind(tag, '<Button-1>', lambda _, name=label: self.arm_visual(name))

    def move_selection(self, delta):
        labels = PANEL_CONTROLS[self.profile.get()][1]
        current = labels.index(self.selected_control) if self.selected_control in labels else 0
        self.selected_control = labels[(current + delta) % len(labels)]
        self.draw_panel()

    def refresh_targets(self):
        self.targets = dict(self.editor.labels)
        choices = (*self.targets, *EFFECT_TARGETS)
        self.target['values'] = choices
        if self.target.get() not in choices:
            self.target.set(self.editor.track.get())

    def arm_visual(self, label):
        if not label:
            return
        self.panel.focus_set()
        self.selected_control = label
        self.draw_panel()
        if not self.active_port:
            self.panel_detail.config(text='Connect your MIDI port before learning.')
            return
        self.refresh_targets()
        name = self.target.get()
        self.pending = None
        self.visual_pending = self.panel_key(label), label, self.targets.get(name, name)
        self.panel_detail.config(text=f'Move {label} on the hardware to map it to {name}.')

    def save_visual(self):
        temporary = self.panel_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.controls), encoding='utf-8')
        temporary.replace(self.panel_path)
        self.draw_panel()

    def clear_visual(self):
        if self.selected_control:
            self.visual_pending = None
            self.controls.pop(self.panel_key(self.selected_control), None)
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

    def apply_visual(self, control, value):
        target, label = control['target'], control['label']
        if target in EFFECT_TARGETS:
            self.editor.effect_test.set_control(target, value)
            self.panel_detail.config(text=f'{label} → {target} • {value:.0%}. Use Hear processed to audition.')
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
        indicator = self.indicators.get(label)
        if indicator:
            kind, x, item = indicator
            if kind == 'Fader':
                y = 64 - 42 * value
                self.panel.coords(item, x - 10, y - 4, x + 10, y + 4)
            else:
                angle = math.radians(135 + 270 * value)
                self.panel.coords(item, x, 42, x + 12 * math.cos(angle), 42 + 12 * math.sin(angle))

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
        self.midi.open(index)
        self.active_port = name
        self.pending = None
        self.visual_pending = None
        self.previous.clear()
        self.draw_panel()
        self.status.config(text=f'Listening to {name}')

    def disconnect(self):
        if self.midi:
            self.midi.close()
        self.active_port = None
        self.pending = None
        self.visual_pending = None
        self.previous.clear()
        self.draw_panel()
        self.status.config(text='MIDI disconnected')

    def learn(self):
        if self.active_port:
            self.visual_pending = None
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
            if self.active_port:
                for message in self.midi.read():
                    self.handle_message(message)
        finally:
            self.after(25, self.poll)

    def handle_message(self, message):
        decoded = decode(message)
        if decoded is None:
            self.status.config(text=f'MIDI received • 0x{message & 0xffffff:06X}')
            return
        identity, value, maximum = decoded
        kind, channel, number = identity
        previous = self.previous.get(identity, 0)
        self.previous[identity] = value
        description = f'{kind} #{number} • channel {channel} • value {value}'
        self.status.config(text=description)
        binding = [self.active_port, *identity]
        if self.visual_pending:
            if kind not in ('CC', 'Pitch bend'):
                return
            key, label, target = self.visual_pending
            self.controls = {slot: control for slot, control in self.controls.items() if control['midi'] != binding}
            self.controls[key] = {'midi': binding, 'target': target, 'label': label}
            self.visual_pending = None
            self.editor.safe(self.save_visual)
            self.panel_detail.config(text=f'{label} learned. Move it again to test its target.')
            return
        if self.pending:
            # Ignore release messages and centered pitch-bend on learn.
            if not value or (kind == 'Pitch bend' and value == 8192):
                return
            if self.pending != 'Selected track volume' and kind == 'Pitch bend':
                return
            for action in [action for action, existing in self.bindings.items() if existing == binding]:
                del self.bindings[action]
            self.bindings[self.pending] = binding
            self.pending = None
            self.editor.safe(self.save)
            return
        if self.editor.recording:
            return
        for key, control in self.controls.items():
            if key == self.panel_key(control['label']) and control['midi'] == binding:
                self.apply_visual(control, value / maximum)
                return
        for action, saved in self.bindings.items():
            if saved == binding:
                if action == 'Selected track volume':
                    self.editor.volume.set(value / maximum)
                    self.editor.status.config(text='MIDI volume set. Click Apply track to save.')
                elif value and not previous:
                    self.editor.safe(self.editor.play if action == 'Play' else self.editor.stop)
                break
