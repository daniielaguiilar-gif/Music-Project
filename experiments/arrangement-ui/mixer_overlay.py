"""Arrangement mixer panel. The timeline remains packed underneath this overlay."""
import math
from time import monotonic
import tkinter as tk
from tkinter import ttk
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from arrangement_view import CHANNEL, RAIL, foreground, track_color


def db_value(text):
    try:
        number = Decimal(text.strip())
        if not number.is_finite() or not -120 <= number <= 0:
            raise ValueError
        return number.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise ValueError('Enter a fader level from −120.00 to 0.00 dB, or -inf for silence') from None


def volume_from_db(text):
    if text.strip().lower() == '-inf':
        return 0.0
    return 10 ** (float(db_value(text)) / 20)


def format_volume(volume):
    return f'{max(-120, 20 * math.log10(volume)):.2f}' if volume > 0 else '-inf'


def rail_position(fraction, width):
    edge = max(0, width - RAIL)
    start = min(CHANNEL, edge)
    return round(start + (edge - start) * fraction)


class PanKnob(tk.Canvas):
    def __init__(self, parent, value, save):
        super().__init__(parent, width=46, height=42, bg='#263344', highlightthickness=1,
                         highlightbackground='#41546a', takefocus=True)
        self.value, self.save, self.drag = value, save, None
        self.create_oval(9, 3, 37, 31, fill='#16212e', outline='#90a5ba')
        self.indicator = self.create_line(23, 17, 23, 6, fill='#e7f2ff', width=2)
        self.label = self.create_text(23, 36, fill='#e7f2ff')
        self.bind('<Button-1>', self.start)
        self.bind('<B1-Motion>', self.move)
        self.bind('<ButtonRelease-1>', lambda _: self.commit(self.value))
        self.bind('<Double-Button-1>', lambda _: self.commit(0))
        self.bind('<Left>', lambda _: self.commit(self.value - .05))
        self.bind('<Right>', lambda _: self.commit(self.value + .05))
        self.draw()

    def draw(self):
        angle = math.radians(self.value * 135 - 90)
        self.coords(self.indicator, 23, 17, 23 + 11 * math.cos(angle), 17 + 11 * math.sin(angle))
        text = 'C' if not self.value else f'{"L" if self.value < 0 else "R"} {abs(self.value):.0%}'
        self.itemconfigure(self.label, text=text)

    def start(self, event):
        self.focus_set()
        self.drag = event.y_root, self.value

    def move(self, event):
        if self.drag is not None:
            y, value = self.drag
            self.value = max(-1, min(1, value + (y - event.y_root) / 70))
            self.draw()

    def commit(self, value):
        self.drag = None
        self.value = round(max(-1, min(1, value)), 3)
        self.save(self.value)


class MixerOverlay:
    def __init__(self, editor):
        self.editor = editor
        self.host = editor.canvas.master
        self.fraction = 0.0
        self.expanded = False
        self.timer = None
        self.meters = {}
        self.cover = tk.Frame(self.host, bg='#172330')
        self.body = ttk.Frame(self.cover)
        self.scroll = tk.Canvas(self.body, bg='#1d2938', highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.body, orient='vertical', command=self.scroll.yview)
        self.scroll.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side='right', fill='y')
        self.scroll.pack(side='left', fill='both', expand=True)
        self.channels = ttk.Frame(self.scroll)
        self.channel_window = self.scroll.create_window(0, 0, anchor='nw', window=self.channels)
        self.channels.bind('<Configure>', self.measure)
        self.scroll.bind('<MouseWheel>', lambda event: self.scroll.yview_scroll(
            -int(event.delta / 120), 'units'))
        self.rail = tk.Frame(self.host, bg='#26374b')
        self.arrow = ttk.Button(self.rail, text='›', width=2, command=self.toggle)
        self.arrow.pack(fill='x', pady=(3, 0))
        self.editor.canvas.bind('<Configure>', lambda _: self.layout(), add='+')
        self.refresh()
        self.layout()

    def measure(self, _event=None):
        self.scroll.configure(scrollregion=(0, 0, self.channels.winfo_width(),
                                           self.channels.winfo_reqheight()))

    def layout(self):
        width = self.host.winfo_width()
        edge = rail_position(self.fraction, width)
        self.rail.place(x=edge, y=0, width=RAIL, relheight=1)
        if self.fraction > 0:
            full_width = max(1, width - RAIL)
            self.body.place(x=0, y=0, width=full_width, relheight=1)
            self.scroll.itemconfigure(self.channel_window, width=max(1, full_width - 19))
            self.cover.place(x=0, y=0, width=edge, relheight=1)
            self.cover.lift()
        else:
            self.cover.place_forget()
        self.rail.lift()

    def toggle(self):
        if self.timer is not None:
            self.host.after_cancel(self.timer)
        self.expanded = not self.expanded
        start, goal, began = self.fraction, float(self.expanded), monotonic()
        self.arrow.configure(text='‹' if self.expanded else '›')

        def tick():
            progress = min(1, (monotonic() - began) / .22)
            eased = progress * progress * (3 - 2 * progress)
            self.fraction = start + (goal - start) * eased
            self.layout()
            self.timer = self.host.after(15, tick) if progress < 1 else None
            if self.timer is None:
                if self.expanded:
                    self.update_meters()
                self.arrow.focus_set()

        tick()

    def refresh(self):
        view = self.scroll.yview()[0]
        for child in self.channels.winfo_children():
            child.destroy()
        self.meters.clear()
        tracks = self.editor.state['tracks']
        ttk.Label(self.channels, text='Mixer', font=('Segoe UI', 13, 'bold'),
                  padding=(10, 5)).pack(fill='x')
        for i, track in enumerate(tracks):
            self.channel(track, track_color(track, i))
        if not tracks:
            ttk.Label(self.channels, text='Use + to add a track', padding=10).pack(anchor='w')
        self.measure()
        self.scroll.yview_moveto(view)
        self.update_meters()

    def channel(self, track, color):
        identity = track['id']
        row = tk.Frame(self.channels, bg=color, padx=8, pady=5)
        row.pack(fill='x', pady=(0, 2))
        name = tk.Label(row, text=track['name'], bg=color, fg=foreground(color),
                        anchor='w', padx=6, width=15)
        name.grid(row=0, column=0, rowspan=2, sticky='nsew', padx=(0, 6))
        for column in range(1, 7):
            row.columnconfigure(column, weight=1, uniform='channel')

        def button(label, text, column, line, command, enabled=True):
            cell = ttk.Frame(row)
            cell.grid(row=line, column=column, sticky='ew', padx=3, pady=2)
            ttk.Label(cell, text=label).pack(anchor='w')
            ttk.Button(cell, text=text, width=10, command=command,
                       state='normal' if enabled else 'disabled').pack(fill='x')

        chain = track.get('devices', [])
        eq = next((node for node in chain if node["type"] in ("high_shelf", "model12_high_eq")), None)
        button('Channel settings', 'Edit', 1, 0, lambda: self.editor.open_channel(identity, 0))
        button('EQ', 'Edit EQ' if eq else 'Add EQ', 2, 0,
               lambda: self.editor.open_channel(identity, 1, eq=eq, add_eq=eq is None))
        button('Input', 'MIDI' if track.get('type') == 'midi' else 'Input 1', 3, 0,
               lambda: self.editor.open_audio(2 if track.get('type') == 'midi' else 0))
        button('Audio FX', f'{len(chain)} devices', 4, 0, lambda: self.editor.open_channel(identity, 1))
        button('Output', 'Main stereo', 5, 0, lambda: self.editor.open_audio(0))
        reduction = ttk.Frame(row)
        reduction.grid(row=0, column=6, sticky='ew', padx=3)
        ttk.Label(reduction, text='Gain reduction').pack(anchor='w')
        meter = ttk.Progressbar(reduction, maximum=24, length=65)
        meter.pack(fill='x')
        value = ttk.Label(reduction, text='0.00 dB')
        value.pack(anchor='w')
        self.meters[identity] = meter, value

        for column, label in ((1, 'Sends'), (2, 'Group'), (3, 'Automation')):
            button(label, 'Pending', column, 1, None, enabled=False)

        pan = ttk.Frame(row)
        pan.grid(row=1, column=4, sticky='w', padx=3)
        ttk.Label(pan, text='Pan').pack(anchor='w')
        PanKnob(pan, track['pan'], lambda value: self.editor.set_lane_control(identity, pan=value)).pack()

        fader = ttk.Frame(row)
        fader.grid(row=1, column=5, columnspan=2, sticky='w', padx=3)
        ttk.Label(fader, text='Fader (dB)').pack(anchor='w')
        entry = ttk.Entry(fader, width=9)
        entry.insert(0, format_volume(track['volume']))
        entry.pack(side='left')

        def apply(_event=None):
            def save():
                volume = volume_from_db(entry.get())
                entry.delete(0, 'end')
                entry.insert(0, format_volume(volume))
                self.editor.set_lane_control(identity, volume=volume)
            self.editor.safe(save)

        entry.bind('<Return>', apply)
        ttk.Button(fader, text='Set', width=4, command=apply).pack(side='left', padx=3)

        # Keep the familiar track-header controls available inside the revealed mixer.
        header = ttk.Frame(row)
        header.grid(row=0, column=0, rowspan=2, sticky='sew', padx=(0, 6), pady=(38, 2))
        ttk.Button(header, text='M', width=2,
                   command=lambda: self.editor.set_lane_control(identity, mute=not track['mute'])).pack(side='left')
        ttk.Button(header, text='S', width=2,
                   command=lambda: self.editor.set_lane_control(identity, solo=not track['solo'])).pack(side='left', padx=2)
        ttk.Button(header, text='Color', width=5,
                   command=lambda: self.editor.pick_track_color(identity, color)).pack(side='left')

    def update_meters(self):
        if not self.expanded:
            return
        transport = self.editor.transport
        for identity, (meter, value) in self.meters.items():
            db = transport.gain_reduction(identity) if transport else 0
            meter['value'] = min(24, db)
            value.configure(text=f'{db:.2f} dB')
