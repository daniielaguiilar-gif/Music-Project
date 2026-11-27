"""Portable Windows entry point for the Model 12 recording test."""
import contextlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from workflow import WorkflowEditor, ar
import arrangement_view
from midi_regions import MAX_BYTES
from mininova_rows import PROFILE as MININOVA, ROWS
from workspace import TRACK_COLORS, COLOR_NAMES
from hardware import MappingPanel
from notes_desktop import DesktopNotes
from mix_workspace import MixWorkspace
from capture_dialog import CaptureDialog
from desktop_capture import timeline_audio
from panel_layouts import TRANSPORT
from effect_test import EffectTest
import updates
from recording import Journal, Prepared, record, recover
from placement import attach, cs
from sample_rate import DEVICE_RATES

CREATE_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def duplex_devices(report):
    devices = []
    api, inputs, outputs = None, set(), []
    section = None
    for line in report.splitlines() + ['API: ']:
        if line.startswith('API: '):
            if api:
                devices.extend((api, name) for name in outputs if name in inputs)
            api, inputs, outputs = line[5:], set(), []
        elif line in ('Input devices', 'Output devices'):
            section = line
        elif line.startswith('  ') and ': ' in line and api:
            name = line.split(': ', 1)[1]
            if section == 'Input devices':
                inputs.add(name)
            elif section == 'Output devices':
                outputs.append(name)
    return devices


def record_worker(request, log):
    args = json.loads(Path(request).read_text(encoding='utf-8'))
    with Path(log).open('w', encoding='utf-8') as stream, contextlib.redirect_stdout(stream):
        try:
            rate = args['rate']
            def progress(phase, frames):
                print(f'Progress {phase} {frames}', flush=True)

            stop_file = Path(request).with_name('stop')
            def report(info):
                print('Hardware ' + json.dumps(info), flush=True)

            take = record(ar.Store(args['store']), args['workspace'], args['library'],
                          args['api'], args['device'], args['buffer'], rate * (30 if args['manual'] else 10),
                          rate=rate, report=report, progress=progress,
                          stop_requested=stop_file.exists if args['manual'] else None)
            print('Take ' + take, flush=True)
        except Exception as exc:
            print(str(exc), flush=True)
            return 1
    return 0


class WindowsEditor(WorkflowEditor):
    def __init__(self, root, store, assets):
        self.ruler_mode = tk.StringVar(master=root, value='Time')
        self.playhead = 0
        self.timeline_scale = 1
        self.timeline_end = 0
        self.assets = assets
        self.recording = None
        self.record_stop_file = None
        self.last_note_audio = None
        self.notes_window = None
        self.mix_window = None
        self.capture_window = None
        self.update_job = None
        self.update_pool = ThreadPoolExecutor(max_workers=1)
        super().__init__(root, store, assets / 'arrangement-worker.exe',
                         transport_library=assets / 'session_bridge.dll')
        self.root.title('Music Project | Arrangement')
        self.info.pack_forget()
        self.snapshot.pack_forget()
        ttk.Button(self.session_bar, text='Import MIDI', command=lambda: self.safe(self.import_midi)).pack(side='left', padx=3)
        colors = ttk.Menubutton(self.track_bar, text='Track color')
        palette = tk.Menu(colors, tearoff=False)
        for name, color in zip(COLOR_NAMES, TRACK_COLORS):
            palette.add_command(label=name, command=lambda value=color: self.safe(lambda: self.set_color(value)))
        colors.config(menu=palette)
        colors.pack(side='left', padx=6)
        self.tracks.bind('<<ComboboxSelected>>', lambda _: self.change_track_selection())
        self.root.minsize(920, 500)
        self.status.config(text='Choose an audio device in Audio Settings.')
        self.devices = []
        self.audio_window = None
        self.audio_preferences = self.store.root / 'audio-settings.json'
        if self.audio_preferences.exists():
            try:
                saved = json.loads(self.audio_preferences.read_text(encoding='utf-8'))
                api, device, buffer, rate = saved
                if isinstance(api, str) and isinstance(device, str) and rate in DEVICE_RATES and 0 < buffer <= 4096:
                    self.output_config = (api, device, buffer, rate)
                    self.devices = [(api, device)]
                    self.show_transport({'position': 0, 'playing': False})
                    self.status.config(text=f'Audio ready • {rate} Hz • requested {buffer} samples')
            except (OSError, ValueError, TypeError):
                pass
        self.reports_dir = self.store.root / 'diagnostics'
        self.reports_dir.mkdir(exist_ok=True)
        revision = assets.parent / 'BUILD-REVISION.txt'
        self.revision = revision.read_text(encoding='utf-8-sig').strip() if revision.exists() else 'source'
        nav = ttk.Frame(root, padding=(8, 6))
        nav.pack(fill='x', before=root.winfo_children()[0])
        ttk.Label(nav, text='Arrangement', font=('Segoe UI', 13, 'bold')).pack(side='left', padx=(4, 12))
        ttk.Button(nav, text='Mixer', command=lambda: self.open_mix(0)).pack(side='left', padx=3)
        ttk.Button(nav, text='Devices', command=lambda: self.open_mix(1)).pack(side='left', padx=3)
        ttk.Button(nav, text='Audio Settings', command=lambda: self.open_audio(0)).pack(side='left', padx=4)
        ttk.Button(nav, text='Diagnostics', command=lambda: self.open_audio(1)).pack(side='left', padx=4)
        ttk.Button(nav, text='Hardware Settings', command=lambda: self.open_audio(2)).pack(side='left', padx=4)
        ttk.Button(nav, text='Notes', command=self.open_notes).pack(side='left', padx=4)
        transport = ttk.Menubutton(nav, text='Transport')
        menu = tk.Menu(transport, tearoff=False)
        for action in TRANSPORT:
            menu.add_command(label=action, command=lambda command=action: self.safe(lambda: self.midi_transport(command)))
        menu.add_separator()
        menu.add_command(label='Copy snapshot ID', command=self.copy_snapshot)
        menu.add_command(label='Capture microphone…', command=lambda: self.safe(lambda: self.open_arrangement_capture('Record audio')))
        menu.add_command(label='Capture computer output…', command=lambda: self.safe(lambda: self.open_arrangement_capture('Record computer output')))
        transport.config(menu=menu)
        transport.pack(side='left', padx=4)
        ttk.Button(nav, text='Scan for updates', command=lambda: self.scan_updates(interactive=True)).pack(side='left', padx=4)
        if getattr(sys, 'frozen', False) and self.revision != 'source':
            self.update_timer = self.root.after(5000, self.scan_updates)
        else:
            self.update_timer = None

    def copy_snapshot(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.key)
        self.status.config(text='Snapshot ID copied')

    def add_transport_controls(self):
        bar = ttk.Frame(self.root, padding=(8, 8))
        bar.pack(fill='x', before=self.canvas.master)
        for action in ('Return to start', 'Play', 'Pause', 'Stop', 'Record'):
            label = {'Return to start': 'To start', 'Record': 'Record input 1'}.get(action, action)
            ttk.Button(bar, text=label, width=14 if action == 'Record' else 8,
                       command=lambda name=action: self.safe(lambda: self.midi_transport(name))).pack(side='left', padx=3)
        self.seek_frame = tk.StringVar(value='0')
        self.transport_status = ttk.Label(bar, width=21)
        self.transport_status.pack(side='left', padx=10)
        self.tempo_button = ttk.Button(bar, command=lambda: self.safe(self.set_tempo))
        self.tempo_button.pack(side='right', padx=4)
        for mode in ('Beats', 'Time'):
            ttk.Radiobutton(bar, text=mode, value=mode, variable=self.ruler_mode,
                            command=self.draw).pack(side='right', padx=4)
        self.tempo_button.config(text=f'{self.state.get("tempo", 120)} BPM')
        self.show_transport({'position': 0, 'playing': False})

    def set_tempo(self):
        bpm = simpledialog.askinteger('Project tempo', 'BPM for the Beats ruler', parent=self.root,
                                     initialvalue=self.state.get('tempo', 120), minvalue=30, maxvalue=300)
        if bpm is not None and bpm != self.state.get('tempo', 120):
            self.mutate('tempo', bpm=bpm)

    def set_color(self, color):
        self.mutate('track_controls', self.labels[self.track.get()], color=color)

    def select_track(self, identity):
        self.track.set(next(label for label, tid in self.labels.items() if tid == identity))
        self.change_track_selection()

    def change_track_selection(self):
        self.load_controls()
        self.draw()

    def import_midi(self):
        path = filedialog.askopenfilename(parent=self.root,
                                         filetypes=[('Standard MIDI files', '*.mid *.midi')])
        if path:
            with Path(path).open('rb') as stream:
                data = stream.read(MAX_BYTES+1)
            self.mutate('import_midi', track_id=self.labels[self.track.get()], position=self.playhead,
                        name=Path(path).name, data=data)
            self.status.config(text='MIDI region added • MIDI playback is pending')

    def draw(self):
        if hasattr(self, 'arrangement'):
            arrangement_view.draw(self)

    def show_transport(self, state):
        self.playhead = state['position']
        mode = 'Playing' if state['playing'] else 'Stopped'
        self.transport_status.config(text=f'{arrangement_view.clock_text(self.playhead)}   {mode}')
        arrangement_view.draw_playhead(self)

    def click_ruler(self, event):
        location = self.canvas.canvasx(event.x) - arrangement_view.HEADER
        self.seek_frame.set(str(max(0, min(self.timeline_end, round(location / self.timeline_scale)))))
        self.seek()

    def seek(self):
        if self.transport is None:
            self.show_transport({'position': int(self.seek_frame.get()), 'playing': False})
        else:
            super().seek()

    def play(self):
        start = self.playhead
        if self.transport is None and start:
            self.seek_frame.set(str(start))
            self.prepare_transport()
            super().seek()
        super().play()

    def stop(self):
        super().stop()
        if self.transport is None:
            self.show_transport({'position': 0, 'playing': False})

    def refresh(self):
        super().refresh()
        if hasattr(self, 'tempo_button'):
            self.tempo_button.config(text=f'{self.state.get("tempo", 120)} BPM')
        if self.mix_window and self.mix_window.window.winfo_exists():
            self.mix_window.refresh()

    def open_mix(self, tab):
        if not self.mix_window or not self.mix_window.window.winfo_exists():
            self.mix_window = MixWorkspace(self)
        self.mix_window.open(tab)

    def open_notes(self):
        if self.notes_window and self.notes_window.window.winfo_exists():
            self.notes_window.window.lift()
            return
        self.notes_window = DesktopNotes(self)

    def open_arrangement_capture(self, mode):
        if self.recording or self.job:
            raise ValueError('Finish the current operation first')
        if self.capture_window and self.capture_window.window.winfo_exists():
            self.capture_window.window.lift()
            return
        workspace, track = self.key, self.labels[self.track.get()]
        self.capture_window = CaptureDialog(self, self.root, mode,
            lambda path, report: self.import_capture(path, report, workspace, track), limit=30)

    def import_capture(self, path, report, workspace, track):
        if self.key != workspace:
            raise ValueError('Return to the original arrangement to import this capture')
        converted = timeline_audio(path)
        original = self.store.put('source-captures', path.read_bytes())
        self.mutate('import', track_id=track, data=converted, capture=original)
        self.status.config(text='Capture added to arrangement · ' + report)

    def scan_updates(self, interactive=False):
        if self.update_job or self.recording:
            if not interactive:
                self.update_timer = self.root.after(60000, self.scan_updates)
            return
        if self.update_timer is not None:
            self.root.after_cancel(self.update_timer)
            self.update_timer = None
        self.update_job = self.update_pool.submit(updates.latest, self.revision)
        self.root.after(100, lambda: self.poll_updates(interactive))

    def poll_updates(self, interactive, installing=False):
        if not self.update_job.done():
            self.root.after(100, lambda: self.poll_updates(interactive, installing))
            return
        future, self.update_job = self.update_job, None
        try:
            result = future.result()
        except Exception as exc:
            if interactive:
                messagebox.showerror('Music Project update', str(exc), parent=self.root)
        else:
            if installing:
                subprocess.Popen([str(result)], cwd=result.parent)
                self.close()
                return
            if result and not self.recording and not self.job:
                if messagebox.askyesno('Update available', 'Download and open the latest Windows build?', parent=self.root):
                    self.update_job = self.update_pool.submit(updates.install, result, self.store.root.parent / 'builds')
                    self.root.after(100, lambda: self.poll_updates(True, installing=True))
                    return
            elif interactive and not result:
                messagebox.showinfo('Music Project update', 'You have the latest available build.', parent=self.root)
        if getattr(sys, 'frozen', False):
            self.update_timer = self.root.after(3600000, self.scan_updates)

    def open_audio(self, tab):
        if self.audio_window and self.audio_window.winfo_exists():
            self.audio_window.deiconify()
            self.audio_window.lift()
            self.audio_tabs.select(tab)
            return
        self.audio_window = tk.Toplevel(self.root)
        self.audio_window.title('Music Project | Hardware Settings')
        self.audio_window.geometry('960x630')
        self.audio_window.minsize(740, 440)
        self.audio_window.protocol('WM_DELETE_WINDOW', self.audio_window.withdraw)
        self.audio_window.transient(self.root)
        self.audio_tabs = ttk.Notebook(self.audio_window)
        self.audio_tabs.pack(fill='both', expand=True, padx=12, pady=12)
        settings = ttk.Frame(self.audio_tabs, padding=16)
        diagnostics = ttk.Frame(self.audio_tabs, padding=16)
        self.audio_tabs.add(settings, text='Audio Settings')
        self.audio_tabs.add(diagnostics, text='Diagnostics')
        self.mapping = MappingPanel(self.audio_tabs, self)
        self.audio_tabs.add(self.mapping, text='Control mapping')
        microphone = ttk.Frame(self.audio_tabs, padding=16)
        self.audio_tabs.add(microphone, text='Microphones')
        ttk.Label(microphone, text='Microphone signal test', font=('Segoe UI', 13, 'bold')).pack(anchor='w')
        ttk.Label(microphone, wraplength=630, justify='left',
                  text='Connect the microphone to input 1 on the selected audio interface. '
                       'Wait for Recording, leave a short quiet gap, then speak at a normal level.').pack(anchor='w', pady=8)
        ttk.Button(microphone, text='Test microphone input 1 • 10 s',
                   command=lambda: self.safe(lambda: self.start_recording(place=False, microphone=True))).pack(anchor='w')
        self.microphone_result = ttk.Label(microphone, justify='left', wraplength=700,
                                           text='Results include peak level, RMS level and near-full-scale samples.')
        self.microphone_result.pack(anchor='w', pady=14)
        self.effect_test = EffectTest(self.audio_tabs, self)
        self.audio_tabs.add(self.effect_test, text='Effects test')
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text='Audio device').grid(row=0, column=0, sticky='w', pady=8)
        self.device = ttk.Combobox(settings, state='readonly', width=38)
        self.device.grid(row=0, column=1, sticky='ew', padx=8)
        self.device.bind('<<ComboboxSelected>>', lambda _: self.safe(self.inspect))
        ttk.Button(settings, text='Scan devices', command=lambda: self.safe(self.scan)).grid(row=0, column=2)
        ttk.Label(settings, text='Sample rate (Hz)').grid(row=1, column=0, sticky='w', pady=8)
        self.rate = ttk.Combobox(settings, state='readonly', values=DEVICE_RATES)
        self.rate.grid(row=1, column=1, sticky='ew', padx=8)
        ttk.Label(settings, text='Buffer (samples)').grid(row=2, column=0, sticky='w', pady=8)
        self.buffer = ttk.Combobox(settings, state='readonly', values=('Driver default',))
        self.buffer.grid(row=2, column=1, sticky='ew', padx=8)
        ttk.Button(settings, text='Apply', command=lambda: self.safe(self.apply_audio)).grid(row=3, column=1, sticky='e', padx=8, pady=12)
        self.detected = ttk.Label(settings, wraplength=620, justify='left')
        self.detected.grid(row=4, column=0, columnspan=3, sticky='w', pady=10)
        self.rate.set(48000)
        self.buffer.set('Driver default')
        self.preferred_buffer = 256
        self.set_devices()
        if self.output_config:
            if self.output_config[:2] not in self.devices:
                self.devices.append(self.output_config[:2])
                self.set_devices()
            self.device.current(self.devices.index(self.output_config[:2]))
            self.rate.set(self.output_config[3])
            self.buffer.set(self.output_config[2])
            self.detected.config(text='Applied settings shown. Reselect the device to refresh detection.')
        else:
            self.detected.config(text='Scan for devices, select your interface, then apply its settings.')
        ttk.Button(diagnostics, text='Run input test • 10 s',
                   command=lambda: self.safe(lambda: self.start_recording(place=False))).pack(anchor='w')
        self.history = ttk.Combobox(diagnostics, state='readonly')
        self.history.pack(fill='x', pady=(12, 4))
        self.history.bind('<<ComboboxSelected>>', lambda _: self.show_report())
        self.report_text = tk.Text(diagnostics, height=11, wrap='word', state='disabled')
        self.report_text.pack(fill='both', expand=True)
        buttons = ttk.Frame(diagnostics)
        buttons.pack(fill='x', pady=(8, 0))
        ttk.Button(buttons, text='Copy report', command=self.copy_report).pack(side='left')
        ttk.Button(buttons, text='Run selected settings again', command=lambda: self.safe(self.rerun)).pack(side='left', padx=8)
        self.refresh_reports()
        self.audio_tabs.select(tab)

    def diagnostic_command(self, *args):
        result = subprocess.run([str(self.assets / 'music_device_diagnostic.exe'), *args],
                                capture_output=True, encoding='utf-8', errors='replace', timeout=15,
                                creationflags=CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or 'Audio device scan failed')
        return result.stdout

    def set_devices(self):
        self.device['values'] = [f'{api} / {name}' for api, name in self.devices]

    def scan(self):
        self.reset_transport()
        self.devices = duplex_devices(self.diagnostic_command('list'))
        self.device.set('')
        self.output_config = None
        self.set_devices()
        self.detected.config(text=f'{len(self.devices)} duplex devices found. Select an interface to detect its settings.')

    def inspect(self):
        self.reset_transport()
        index = self.device.current()
        if index < 0:
            raise ValueError('Select an audio device')
        api, name = self.devices[index]
        report = self.diagnostic_command('inspect', api, name, name)
        values = dict(line.split(':', 1) for line in report.splitlines() if ': ' in line)
        def numbers(label):
            return [int(float(value)) for value in values.get(label, '').split()]

        rates = [rate for rate in numbers('Advertised rates') if rate in DEVICE_RATES]
        buffers = [size for size in numbers('Advertised buffer sizes') if 0 < size <= 4096]
        current = (numbers('Detected rate') or [0])[0]
        preferred = (numbers('Preferred buffer') or [0])[0]
        self.preferred_buffer = preferred if 0 < preferred <= 4096 else 256
        if current in DEVICE_RATES and current not in rates:
            rates.append(current)
        self.rate['values'] = rates or DEVICE_RATES
        self.rate.set(current if current in (rates or DEVICE_RATES) else (rates or DEVICE_RATES)[0])
        self.buffer['values'] = ('Driver default', *buffers)
        self.buffer.set('Driver default')
        self.detected.config(text=f'Driver reports {current or "unknown"} Hz and a preferred buffer of '
                                  f'{preferred or "unknown"} samples. Run Diagnostics to measure the actual callback.')

    def apply_audio(self):
        index = self.device.current()
        if index < 0:
            raise ValueError('Scan and select an audio device')
        self.reset_transport()
        rate = int(self.rate.get())
        buffer = self.preferred_buffer if self.buffer.get() == 'Driver default' else int(self.buffer.get())
        self.output_config = (*self.devices[index], buffer, rate)
        temporary = self.audio_preferences.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.output_config), encoding='utf-8')
        temporary.replace(self.audio_preferences)
        self.show_transport({'position': 0, 'playing': False})
        self.status.config(text=f'Audio ready • {rate} Hz • requested {buffer} samples')

    def refresh_reports(self):
        if not self.audio_window or not self.audio_window.winfo_exists():
            return
        self.history_paths = sorted(self.reports_dir.glob('*.json'), reverse=True)
        self.history['values'] = [path.stem.split('_')[0].replace('T', ' ') for path in self.history_paths]
        if self.history_paths:
            self.history.current(0)
        self.show_report()

    def selected_report(self):
        index = self.history.current()
        return json.loads(self.history_paths[index].read_text(encoding='utf-8')) if index >= 0 else None

    def show_report(self):
        report = self.selected_report()
        text = 'Run a test to measure the stream and save a report.'
        if report:
            actual = report['actual'] or {}
            text = (f'{report["device"]} ({report["api"]})\n'
                    f'Requested: {report["rate"]} Hz, {report["buffer"]} samples\n'
                    f'Opened: {actual.get("rate", "—")} Hz, {actual.get("buffer", "—")} samples\n'
                    f'Last callback: {actual.get("callback_frames") or "—"} samples per channel\n'
                    f'Total input frames: {report["frames"]}\n'
                    f'Result: {report["result"]}\n'
                    + (report['signal'] + '\n' if report.get('signal') else '') +
                    f'Build: {report["build"]}')
        self.report_text.config(state='normal')
        self.report_text.delete('1.0', 'end')
        self.report_text.insert('1.0', text)
        self.report_text.config(state='disabled')

    def copy_report(self):
        if self.selected_report():
            self.root.clipboard_clear()
            self.root.clipboard_append(self.report_text.get('1.0', 'end-1c'))

    def rerun(self):
        report = self.selected_report()
        if report:
            self.reset_transport()
            self.output_config = (report['api'], report['device'], report['buffer'], report['rate'])
            self.start_recording(place=False, microphone=report.get('microphone', False))

    def midi_transport(self, action):
        if self.recording:
            if action in ('Record', 'Stop') and self.record_stop_file is not None:
                self.request_recording_stop(self.record_stop_file)
            return
        if action == 'Record':
            self.start_recording()
        elif action == 'Stop':
            self.stop()
        elif action == 'Play':
            self.play()
        elif action in ('Pause', 'Play / Pause'):
            state = self.transport.status() if self.transport is not None else None
            if state and state['playing']:
                self.transport.command('pause')
                self.schedule_transport()
            elif action == 'Play / Pause':
                self.play()
        else:
            offsets = {'Rewind': -5 * ar.RATE, 'Fast-forward': 5 * ar.RATE}
            current = self.transport.status()['position'] if self.transport else self.playhead
            end = self.timeline_end
            frame = 0 if action == 'Return to start' else max(0, min(end, current + offsets[action]))
            self.seek_frame.set(str(frame))
            self.seek()

    def prepare_transport(self):
        if self.audio_window and self.audio_window.winfo_exists():
            self.effect_test.stop()
        if not self.output_config:
            raise ValueError('Scan for audio devices and select ASIO / Model Mixer ASIO')
        return super().prepare_transport()

    def start_recording(self, *, place=True, microphone=False, note_receiver=None):
        if not self.output_config:
            raise ValueError('Scan for audio devices and select ASIO / Model Mixer ASIO')
        if self.job or self.recording or self.update_job:
            raise ValueError('Wait for the current operation to finish')
        if self.audio_window and self.audio_window.winfo_exists():
            self.effect_test.stop()
        self.reset_transport()
        api, device, buffer, rate = self.output_config
        folder = tempfile.TemporaryDirectory()
        request, log = (Path(folder.name) / name for name in ('request.json', 'record.log'))
        manual = place or note_receiver is not None
        try:
            request.write_text(json.dumps({'store': str(self.store.root), 'workspace': self.key,
                                           'library': str(self.transport_library), 'api': api,
                                           'device': device, 'buffer': buffer, 'rate': rate, 'manual': manual}), encoding='utf-8')
            command = [sys.executable]
            if not getattr(sys, 'frozen', False):
                command.append(__file__)
            process = subprocess.Popen([*command, '--record-worker', str(request), str(log)],
                                       creationflags=CREATE_NO_WINDOW)
        except BaseException:
            folder.cleanup()
            raise
        window = tk.Toplevel(self.root)
        window.title('Recording input 1')
        window.transient(self.root)
        window.protocol('WM_DELETE_WINDOW', lambda: None)
        self.recording_status = ttk.Label(window, text='Opening audio device…', padding=24, width=48)
        self.recording_status.pack()
        self.stop_recording_button = None
        stop_file = request.with_name('stop')
        self.record_stop_file = stop_file if manual else None
        if manual:
            self.stop_recording_button = ttk.Button(window, text='Stop recording', state='disabled',
                command=lambda: self.safe(lambda: self.request_recording_stop(stop_file)))
            self.stop_recording_button.pack(pady=(0, 14))
        window.grab_set()
        self.recording = process, folder, log, window, self.key, self.labels[self.track.get()], place, self.output_config, microphone, note_receiver
        self.root.after(100, lambda: self.safe(self.poll_recording))

    def request_recording_stop(self, stop_file):
        stop_file.touch()
        self.stop_recording_button.config(state='disabled')
        self.recording_status.config(text='Stopping capture…')

    def poll_recording(self):
        process, folder, log, window, workspace, track, place_take, configuration, microphone, note_receiver = self.recording
        lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.exists() else []
        if process.poll() is None:
            progress = next((line.split() for line in reversed(lines)
                             if line.startswith('Progress ') and len(line.split()) == 3
                             and line.split()[-1].isdigit()), None)
            if progress:
                _, phase, count = progress
                seconds = int(count) / configuration[3]
                if phase == 'recording' and seconds > 0:
                    if not log.with_name('stop').exists():
                        limit = 30 if self.record_stop_file is not None else 10
                        self.recording_status.config(text=f'Recording input 1   {seconds:.1f} / {limit} s')
                        if self.stop_recording_button:
                            self.stop_recording_button.config(state='normal')
                elif phase in ('saving', 'finished', 'full', 'interrupted'):
                    self.recording_status.config(text=f'Saving {seconds:.1f} s of audio…')
                    if self.stop_recording_button:
                        self.stop_recording_button.config(state='disabled')
            self.root.after(50, lambda: self.safe(self.poll_recording))
            return
        self.recording = None
        self.record_stop_file = None
        window.destroy()
        try:
            # The worker may have exited and flushed another line after the live read.
            lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.exists() else []
            take = next((line[5:] for line in lines if line.startswith('Take ')), None)
            info = next((json.loads(line[9:]) for line in lines if line.startswith('Hardware ')), None)
            error = '\n'.join(line for line in lines if not line.startswith(('Hardware ', 'Journal ', 'Progress ')))
            failed = bool(process.returncode or not take)
            state = cs.reopen(self.store, take) if take and not failed else None
            api, device, buffer, rate = configuration
            now = datetime.now(timezone.utc)
            report = {'api': api, 'device': device, 'buffer': buffer, 'rate': rate, 'actual': info,
                      'frames': state['frames'] if state else 0, 'build': self.revision,
                      'result': (error or 'Recorder exited before saving a take') if failed else state['status']}
            if microphone and state:
                report['signal'] = self.measure_microphone(state)
            report['microphone'] = microphone
            path = self.reports_dir / f'{now:%Y-%m-%dT%H-%M-%S}_{uuid.uuid4().hex}.json'
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(report), encoding='utf-8')
            temporary.replace(path)
            self.refresh_reports()
            if failed:
                if note_receiver is None:
                    self.open_audio(1)
                raise RuntimeError(report['result'])
            if note_receiver is not None:
                raw = self.store.get('capture-originals', state['original'])
                values = cs.samples(raw)
                note_receiver(raw, {'route': device, 'channel': 1, 'rate': state['rate'],
                    'expectedBuffer': (info or {}).get('buffer', buffer),
                    'callbackFrames': (info or {}).get('callback_frames', 0),
                    'frames': state['frames'], 'peak': max(map(abs, values), default=0),
                    'rms': math.sqrt(math.fsum(value * value for value in values) / max(1, len(values))),
                    'nearClip': sum(abs(value) >= .999 for value in values), 'status': state['status']})
            elif place_take:
                raw = self.store.get('capture-originals', state['original'])
                self.last_note_audio = (raw, None)
                key, clip = attach(self.store, workspace, take, track, 0)
                self.open_key(key)
                self.select(clip)
                self.status.config(text=f'Take placed at frame 0 • {state["frames"] / state["rate"]:.2f} s')
            elif microphone:
                self.open_audio(3)
                self.microphone_result.config(text=report['signal'])
            else:
                self.open_audio(1)
        finally:
            if note_receiver is not None:
                note_receiver()
            folder.cleanup()

    def measure_microphone(self, state):
        values = cs.samples(self.store.get('capture-originals', state['original']))
        peak = max(map(abs, values), default=0)
        rms = math.sqrt(math.fsum(value * value for value in values) / len(values)) if values else 0
        near_clip = sum(abs(value) >= .999 for value in values)
        def level(value):
            return f'{20 * math.log10(value):.1f} dBFS' if value > 0 else 'silence'
        result = ('No signal received' if peak == 0 else
                  'Signal near full scale' if near_clip else
                  'Low-level signal received' if peak < .01 else 'Signal received')
        return (f'{result}\nPeak: {level(peak)} | RMS: {level(rms)}\n'
                f'Near-full-scale samples: {near_clip:,} / {len(values):,} • input 1')

    def close(self):
        active_notes = self.notes_window and self.notes_window.window.winfo_exists()
        if self.capture_window and self.capture_window.window.winfo_exists() or (
                active_notes and self.notes_window.capture and self.notes_window.capture.window.winfo_exists()):
            messagebox.showinfo('Capture in progress', 'Finish or close the capture first.', parent=self.root)
            return
        if self.update_job:
            messagebox.showinfo('Update in progress', 'Wait for the update check or download to finish.', parent=self.root)
            return
        if not self.job and not self.recording and self.update_timer is not None:
            self.root.after_cancel(self.update_timer)
            self.update_timer = None
        if not self.job and not self.recording:
            self.update_pool.shutdown(wait=False)
        if not self.job and not self.recording and self.audio_window and self.audio_window.winfo_exists():
            self.mapping.disconnect()
            self.effect_test.stop()
        if not self.recording:
            super().close()


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--record-worker':
        return record_worker(*sys.argv[2:])
    assets = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
    smoke = len(sys.argv) == 3 and sys.argv[1] == '--smoke-test'
    root = tk.Tk()
    if smoke:
        with tempfile.TemporaryDirectory() as directory:
            editor = WindowsEditor(root, ar.Store(directory), assets)
            root.update_idletasks()
            editor.ruler_mode.set('Beats')
            editor.draw()
            if not editor.canvas.find_withtag('ruler') or not editor.canvas.find_withtag('playhead'):
                raise RuntimeError('Arrangement ruler or playhead did not render')
            editor.set_color(TRACK_COLORS[2])
            editor.open_mix(0)
            root.update_idletasks()
            if not editor.mix_window.mix_list.get_children():
                raise RuntimeError('Mixer workspace did not load')
            editor.open_mix(1)
            editor.mix_window.kind.current(1)
            editor.mix_window.add()
            if len(editor.mix_window.chain.get_children()) != 1:
                raise RuntimeError('Device chain did not save')
            editor.mix_window.window.destroy()
            editor.open_notes()
            root.update_idletasks()
            import pyaudiowpatch
            if not (editor.assets / 'notes-camera.exe').is_file() or not hasattr(pyaudiowpatch, 'paWASAPI'):
                raise RuntimeError('Windows capture components did not load')
            if editor.notes_window.window.title() != 'Music Project | Notes':
                raise RuntimeError('Notes window did not open')
            editor.notes_window.close()
            editor.open_audio(1)
            root.update()
            if editor.audio_tabs.index('current') != 1:
                raise RuntimeError('Diagnostics navigation failed')
            editor.open_audio(2)
            root.update_idletasks()
            if not editor.mapping.chart.get_children() or not editor.mapping.panel.find_all():
                raise RuntimeError('Hardware mapping panel did not load')
            for profile in editor.mapping.profile['values']:
                editor.mapping.profile.set(profile)
                editor.mapping.profile_changed()
                expected = set(editor.mapping.controls_on_panel())
                if profile == MININOVA:
                    expected.remove('Perform Row')
                    if set(editor.mapping.row_tags.values()) != set(ROWS):
                        raise RuntimeError('MiniNova matrix did not render')
                if set(editor.mapping.control_tags.values()) != expected:
                    raise RuntimeError(f'Front-panel controls did not render for {profile}')
            editor.open_audio(3)
            if editor.audio_tabs.index('current') != 3:
                raise RuntimeError('Microphone navigation failed')
            editor.open_audio(4)
            if editor.audio_tabs.index('current') != 4:
                raise RuntimeError('Effects navigation failed')
            editor.audio_window.destroy()
            with Prepared(editor.store, editor.key, editor.transport_library, capacity=2) as session:
                with Journal(editor.store, editor.key) as journal:
                    session.command('record')
                    session.process(2, [.25, -.5])
                    journal.drain(session)
                    journal.finish(session.status()['take'])
            take = recover(editor.store, journal.key)
            key, _ = attach(editor.store, editor.key, take, editor.labels[editor.track.get()], 0)
            editor.open_key(key)
            with Prepared(editor.store, key, editor.transport_library) as session:
                session.command('play')
                if session.process(2) != (True, [.25, -.5], [.25, -.5]):
                    raise RuntimeError('Bundled bridge failed recovered take playback')
            from workspace import export
            wav = Path(directory) / 'test.wav'
            if export(editor.store, key, editor.worker, wav)['frames'] != 2:
                raise RuntimeError('Bundled arrangement worker failed export')
            editor.close()
        Path(sys.argv[2]).write_text('ok', encoding='utf-8')
    else:
        local = Path(os.environ.get('LOCALAPPDATA', Path.home()))
        WindowsEditor(root, ar.Store(local / 'MusicProject' / 'sessions'), assets)
        root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
