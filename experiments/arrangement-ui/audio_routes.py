"""Independent recording and playback settings for Windows Arrangement."""
import tkinter as tk
from tkinter import ttk

from sample_rate import DEVICE_RATES


def audio_devices(report):
    inputs, outputs = {}, {}
    api, devices = None, None
    for line in report.splitlines():
        if line.startswith('API: '):
            api = line[5:]
            devices = None
        elif line == 'Input devices':
            devices = inputs
        elif line == 'Output devices':
            devices = outputs
        elif line.startswith('  ') and ': ' in line and api and devices is not None:
            devices[api, line.split(': ', 1)[1]] = None
    # The current recording bridge requires a matching input and output on the interface.
    return {'input': [endpoint for endpoint in inputs if endpoint in outputs],
            'output': list(outputs)}


def audio_preferences(saved):
    if isinstance(saved, list):
        saved = {'input': saved, 'output': saved}
    if not isinstance(saved, dict):
        raise ValueError('Invalid audio settings')

    def route(value):
        if (isinstance(value, (tuple, list)) and len(value) == 4
                and all(isinstance(name, str) and name for name in value[:2])
                and type(value[2]) is int and 0 < value[2] <= 4096 and value[3] in DEVICE_RATES):
            return tuple(value)
        return None

    return {direction: route(saved.get(direction)) for direction in ('input', 'output')}


class RoutePicker:
    def __init__(self, parent, direction, inspect):
        title = 'Recording input' if direction == 'input' else 'Playback output'
        self.frame = ttk.LabelFrame(parent, text=title, padding=10)
        self.frame.pack(fill='x', pady=(0, 8))
        self.frame.columnconfigure(1, weight=1)
        self.device = ttk.Combobox(self.frame, state='readonly')
        self.rate = ttk.Combobox(self.frame, state='readonly', values=DEVICE_RATES)
        self.buffer = ttk.Combobox(self.frame, state='readonly', values=('Driver default',))
        for row, (label, widget) in enumerate(
                (('Device', self.device), ('Sample rate (Hz)', self.rate), ('Buffer (samples)', self.buffer))):
            ttk.Label(self.frame, text=label).grid(row=row, column=0, sticky='w', pady=2)
            widget.grid(row=row, column=1, sticky='ew', padx=(8, 0))
        self.detected = ttk.Label(self.frame, wraplength=650, justify=tk.LEFT)
        self.detected.grid(row=3, column=0, columnspan=2, sticky='w', pady=(6, 0))
        self.devices = []
        self.device.bind('<<ComboboxSelected>>', lambda _: inspect(direction))
        self.reset_format()

    def reset_format(self):
        self.rate.configure(values=DEVICE_RATES)
        self.rate.set(48000)
        self.buffer.configure(values=('Driver default',))
        self.buffer.set('Driver default')
        self.preferred = 256

    def show_devices(self, endpoints, config, *, initial=False):
        current = config[:2] if initial and config else self.selected_endpoint()
        if initial and config:
            self.rate.set(config[3])
            self.buffer.set(config[2])
        self.devices = list(endpoints)
        if config and config[:2] not in self.devices:
            self.devices.append(config[:2])
        self.device.configure(values=('None', *(f'{api} / {name}' for api, name in self.devices)))
        self.device.current(self.devices.index(current) + 1 if current in self.devices else 0)

    def selected_endpoint(self):
        index = self.device.current()
        return self.devices[index - 1] if index > 0 else None

    def apply(self):
        endpoint = self.selected_endpoint()
        if endpoint is None:
            return None
        buffer = self.preferred if self.buffer.get() == 'Driver default' else int(self.buffer.get())
        return *endpoint, buffer, int(self.rate.get())

    def show_format(self, report):
        values = dict(line.split(':', 1) for line in report.splitlines() if ': ' in line)

        def numbers(label):
            return [int(float(value)) for value in values.get(label, '').split()]

        rates = [rate for rate in numbers('Advertised rates') if rate in DEVICE_RATES]
        buffers = [size for size in numbers('Advertised buffer sizes') if 0 < size <= 4096]
        current = (numbers('Detected rate') or [0])[0]
        preferred = (numbers('Preferred buffer') or [0])[0]
        self.preferred = preferred if 0 < preferred <= 4096 else 256
        if current in DEVICE_RATES and current not in rates:
            rates.append(current)
        if not rates:
            rates = list(DEVICE_RATES)
        self.rate.configure(values=rates)
        self.rate.set(current if current in rates else (48000 if 48000 in rates else rates[0]))
        self.buffer.configure(values=('Driver default', *buffers))
        self.buffer.set('Driver default')
        self.detected.configure(text=f'Driver reports {current or "unknown"} Hz and a preferred buffer of '
                                     f'{preferred or "unknown"} samples.')
