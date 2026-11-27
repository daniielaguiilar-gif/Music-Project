"""Portable Windows entry point for the Model 12 recording test."""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk

from workflow import WorkflowEditor, ar
from recording import Journal, Prepared, record, recover
from placement import attach, cs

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
            take = record(ar.Store(args['store']), args['workspace'], args['library'],
                          args['api'], args['device'], 256, 480000)
            print('Take ' + take, flush=True)
        except Exception as exc:
            print(str(exc), flush=True)
            return 1
    return 0


class WindowsEditor(WorkflowEditor):
    def __init__(self, root, store, assets):
        self.assets = assets
        self.recording = None
        super().__init__(root, store, assets / 'arrangement-worker.exe',
                         transport_library=assets / 'session_bridge.dll')
        self.root.title('Music Project')
        self.status.config(text='Select a Model 12 device to record or play.')
        bar = ttk.Frame(root, padding=8)
        bar.pack(fill='x', before=self.canvas.master)
        self.device = ttk.Combobox(bar, state='readonly', width=40)
        self.device.pack(side='left')
        self.device.bind('<<ComboboxSelected>>', lambda _: self.select_device())
        ttk.Button(bar, text='Scan audio devices', command=lambda: self.safe(self.scan)).pack(side='left', padx=4)
        self.record_button = ttk.Button(bar, text='Record input 1 • 10 s',
                                        command=lambda: self.safe(self.start_recording))
        self.record_button.pack(side='left', padx=4)
        self.devices = []

    def scan(self):
        self.reset_transport()
        result = subprocess.run([str(self.assets / 'music_device_diagnostic.exe'), 'list'],
                                capture_output=True, text=True, errors='replace', timeout=15,
                                creationflags=CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or 'Audio device scan failed')
        self.devices = duplex_devices(result.stdout)
        self.device['values'] = [f'{api} / {name}' for api, name in self.devices]
        self.device.set('')
        self.output_config = None
        self.select_device()
        self.status.config(text=f'{len(self.devices)} duplex devices found')

    def select_device(self):
        self.reset_transport()
        index = self.device.current()
        self.output_config = (*self.devices[index], 256) if index >= 0 else None
        self.show_transport({'position': 0, 'playing': False})

    def prepare_transport(self):
        if not self.output_config:
            raise ValueError('Scan for audio devices and select ASIO / Model Mixer ASIO')
        return super().prepare_transport()

    def start_recording(self):
        if not self.output_config:
            raise ValueError('Scan for audio devices and select ASIO / Model Mixer ASIO')
        if self.job or self.recording:
            raise ValueError('Wait for the current operation to finish')
        self.reset_transport()
        api, device, _ = self.output_config
        folder = tempfile.TemporaryDirectory()
        request, log = (Path(folder.name) / name for name in ('request.json', 'record.log'))
        try:
            request.write_text(json.dumps({'store': str(self.store.root), 'workspace': self.key,
                                           'library': str(self.transport_library), 'api': api,
                                           'device': device}), encoding='utf-8')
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
        ttk.Label(window, text='Recording input 1 for 10 seconds…', padding=24).pack()
        window.grab_set()
        self.recording = process, folder, log, window, self.key, self.labels[self.track.get()]
        self.root.after(100, lambda: self.safe(self.poll_recording))

    def poll_recording(self):
        process, folder, log, window, workspace, track = self.recording
        if process.poll() is None:
            self.root.after(100, lambda: self.safe(self.poll_recording))
            return
        self.recording = None
        window.destroy()
        try:
            lines = log.read_text(encoding='utf-8').splitlines() if log.exists() else []
            take = next((line[5:] for line in lines if line.startswith('Take ')), None)
            if process.returncode or not take:
                raise RuntimeError('\n'.join(lines) or 'The recorder exited before saving a take')
            state = cs.reopen(self.store, take)
            key, clip = attach(self.store, workspace, take, track, 0)
            self.open_key(key)
            self.select(clip)
            self.status.config(text=f'Take placed at frame 0 • {state["frames"] / 48000:.2f} s • {state["status"]}')
        finally:
            folder.cleanup()


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--record-worker':
        return record_worker(*sys.argv[2:])
    assets = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
    smoke = len(sys.argv) == 3 and sys.argv[1] == '--smoke-test'
    root = tk.Tk()
    if smoke:
        with tempfile.TemporaryDirectory() as directory:
            editor = WindowsEditor(root, ar.Store(directory), assets)
            root.update()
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
