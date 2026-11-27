"""Small audition processors and a dry/processed hardware-control test."""
import math
import tempfile
from tkinter import ttk

from bridge import Prepared, ws
from slice import encode

EFFECT_TARGETS = ('Test input gain', 'Test EQ high shelf', 'Test compressor threshold')
RATE = 48000


def fixture():
    return [(.4 if index // 6000 % 2 else .09)
            * (math.sin(math.tau * 180 * index / RATE) + .45 * math.sin(math.tau * 3200 * index / RATE))
            for index in range(RATE // 2)]


def process(samples, gain, high, threshold):
    """Apply gain, a simple shelving split, and downward compression."""
    gain, high, threshold = (10 ** (db / 20) for db in (gain, high, threshold))
    low, envelope = 0.0, 0.0
    output = []
    for sample in samples:
        sample *= gain
        low += .09 * (sample - low)
        sample = low + (sample - low) * high
        level = abs(sample)
        coefficient = .08 if level > envelope else .002
        envelope += coefficient * (level - envelope)
        if envelope > threshold:
            sample *= (threshold / envelope) ** .75
        output.append(max(-1.0, min(1.0, sample)))
    return output


class EffectTest(ttk.Frame):
    limits = ((-18, 12, 0), (-12, 12, 0), (-36, 0, 0))

    def __init__(self, parent, editor):
        super().__init__(parent, padding=16)
        self.editor = editor
        self.session = self.folder = self.timer = self.redraw = None
        self.dry = fixture()
        self.values = {}
        self.labels = {}
        row = ttk.Frame(self)
        row.pack(fill='x')
        ttk.Button(row, text='Hear dry', command=lambda: editor.safe(lambda: self.play(self.dry))).pack(side='left')
        ttk.Button(row, text='Hear processed', command=lambda: editor.safe(self.play_processed)).pack(side='left', padx=5)
        ttk.Button(row, text='Stop', command=self.stop).pack(side='left')
        for index, target in enumerate(EFFECT_TARGETS):
            low, high, initial = self.limits[index]
            line = ttk.Frame(self)
            line.pack(fill='x', pady=(10, 0))
            ttk.Label(line, text=target, width=27).pack(side='left')
            slider = ttk.Scale(line, from_=low, to=high, command=lambda value, key=target: self.change(key, float(value)))
            slider.set(initial)
            slider.pack(side='left', fill='x', expand=True)
            self.values[target] = slider
            label = ttk.Label(line, width=12, text=f'{initial:+.1f} dB')
            label.pack(side='left', padx=8)
            self.labels[target] = label
        meters = ttk.Frame(self)
        meters.pack(fill='x', pady=(10, 0))
        self.meters = []
        for name in ('Dry peak', 'Processed peak'):
            row = ttk.Frame(meters)
            row.pack(fill='x')
            ttk.Label(row, text=name, width=16).pack(side='left')
            meter = ttk.Progressbar(row, maximum=100)
            meter.pack(side='left', fill='x', expand=True)
            self.meters.append(meter)
        self.plot = ttk.Label(self, justify='left')
        self.plot.pack(anchor='w', pady=12)
        self.refresh()
        ttk.Separator(self).pack(fill='x', pady=8)
        ttk.Label(self, text='Model 12 hardware audio', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        ttk.Label(self, wraplength=710, justify='left',
                  text='Record the same source twice on input 1, once before and once after the hardware change. '
                       'Use PRE COMP for the baseline, POST COMP to hear compression, or POST EQ to capture EQ and compression. '
                       'Compare the saved reports in Diagnostics and audition the arrangement takes.').pack(anchor='w', pady=6)
        ttk.Button(self, text='Measure hardware input 1', command=lambda: editor.safe(
            lambda: editor.start_recording(place=False, microphone=True))).pack(anchor='w')

    def change(self, target, value):
        if target in self.labels:
            self.labels[target].config(text=f'{value:+.1f} dB')
        if self.redraw is None and len(self.labels) == len(EFFECT_TARGETS):
            self.redraw = self.after(70, self.refresh)

    def set_control(self, target, value):
        index = EFFECT_TARGETS.index(target)
        low, high, _ = self.limits[index]
        actual = low + (high - low) * value
        self.values[target].set(actual)
        self.change(target, actual)

    def processed(self):
        return process(self.dry, *(self.values[target].get() for target in EFFECT_TARGETS))

    def refresh(self):
        self.redraw = None
        wet = self.processed()
        def level(samples):
            peak = max(map(abs, samples))
            rms = math.sqrt(math.fsum(sample * sample for sample in samples) / len(samples))
            return f'peak {20 * math.log10(peak):.1f} dBFS   RMS {20 * math.log10(rms):.1f} dBFS'
        for meter, samples in zip(self.meters, (self.dry, wet)):
            meter['value'] = max(map(abs, samples)) * 100
        self.plot.config(text=f'Dry        {level(self.dry)}\nProcessed   {level(wet)}')

    def play_processed(self):
        self.play(self.processed())

    def play(self, samples):
        if self.editor.recording or not self.editor.output_config:
            raise RuntimeError('Apply audio settings and finish recording before auditioning.')
        self.stop()
        self.editor.reset_transport()
        api, name, buffer, rate = self.editor.output_config
        self.folder = tempfile.TemporaryDirectory()
        try:
            store = ws.ar.Store(self.folder.name)
            key = ws.new(store)
            track = ws.reopen(store, key)['tracks'][0]['id']
            key = ws.change(store, key, 'import', track_id=track,
                            data=encode([sample * 32768 for sample in samples]))
            self.session = Prepared(store, key, self.editor.transport_library, capacity=1, rate=rate)
            self.session.open_output(api, name, buffer)
            self.session.command('play')
            self.timer = self.after(850, self.stop)
        except BaseException:
            self.stop()
            raise

    def stop(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        if self.session:
            self.session.close()
            self.session = None
        if self.folder:
            self.folder.cleanup()
            self.folder = None
