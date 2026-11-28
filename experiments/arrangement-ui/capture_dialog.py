"""Capture source picker used by Notes and Arrangement."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import threading
import tkinter as tk
from tkinter import ttk

from desktop_capture import audio_endpoints, record_audio, record_video, video_devices


class CaptureDialog:
    def __init__(self, editor, parent, mode, accept, limit=300):
        self.editor, self.mode, self.accept, self.limit = editor, mode, accept, limit
        self.window = tk.Toplevel(parent)
        self.window.title(mode)
        self.window.transient(parent)
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.discard = False
        self.stop = threading.Event()
        self.started = threading.Event()
        self.folder = tempfile.TemporaryDirectory(prefix='music-capture-')
        self.output = Path(self.folder.name) / ('capture.mp4' if mode == 'Record video' else 'capture.wav')
        self.source = ttk.Combobox(self.window, state='readonly', width=55)
        self.source.pack(fill='x', padx=14, pady=(14, 4))
        self.microphone = ttk.Combobox(self.window, state='readonly', width=55)
        if mode == 'Record video':
            ttk.Label(self.window, text='Camera microphone').pack(anchor='w', padx=14, pady=(6, 0))
            self.microphone.pack(fill='x', padx=14, pady=4)
        bar = ttk.Frame(self.window, padding=10)
        bar.pack(fill='x')
        self.scan_button = ttk.Button(bar, text='Scan', command=lambda: editor.safe(self.scan))
        self.scan_button.pack(side='left', padx=4)
        self.start_button = ttk.Button(bar, text='Start', command=lambda: editor.safe(self.record))
        self.start_button.pack(side='left', padx=4)
        self.stop_button = ttk.Button(bar, text='Stop', command=self.stop.set, state='disabled')
        self.stop_button.pack(side='left', padx=4)
        ttk.Button(bar, text='Cancel', command=self.close).pack(side='right', padx=4)
        self.status = ttk.Label(self.window, text='Select a source.', wraplength=420)
        self.status.pack(fill='x', padx=14, pady=(0, 10))
        self.window.grab_set()
        try:
            self.scan()
        except Exception as exc:
            self.status.config(text=str(exc))

    def scan(self):
        if self.mode == 'Record video':
            devices = video_devices(self.editor.assets / 'notes-camera.exe')
            self.sources = devices['video']
            self.microphones = [('', 'No microphone'), *devices['audio']]
            self.source['values'] = [name for _, name in self.sources]
            self.microphone['values'] = [name for _, name in self.microphones]
            self.microphone.current(1 if devices['audio'] else 0)
        else:
            self.sources = [endpoint for endpoint in audio_endpoints()
                            if endpoint.loopback == (self.mode == 'Record computer output')]
            self.source['values'] = [f'{input.name} · {input.channels} ch' for input in self.sources]
        if self.sources:
            self.source.current(0)
            self.status.config(text='Select a source and click Start.')
        else:
            self.source.set('')
            self.status.config(text='No matching source was found.')

    def record(self):
        index = self.source.current()
        if index < 0:
            raise ValueError('Select a source')
        if self.mode != 'Record computer output':
            self.editor.reset_transport()
        self.stop.clear()
        self.started.clear()
        if self.output.exists():
            self.output.unlink()
        source = self.sources[index]
        if self.mode == 'Record video':
            microphone = self.microphones[self.microphone.current()][0]
            task, args = record_video, (self.editor.assets / 'notes-camera.exe', self.output, source[0], microphone)
        else:
            task, args = record_audio, (source, self.output)
        self.job = self.pool.submit(task, *args, self.stop, self.started, self.limit)
        self.source.config(state='disabled')
        self.microphone.config(state='disabled')
        self.scan_button.config(state='disabled')
        self.start_button.config(state='disabled')
        self.stop_button.config(state='normal')
        self.status.config(text='Opening the selected device…')
        self.window.after(75, self.poll)

    def poll(self):
        if not self.job.done():
            if self.started.is_set():
                self.status.config(text='Saving…' if self.stop.is_set() else 'Recording · click Stop to save')
            self.window.after(75, self.poll)
            return
        result, self.job = self.job, None
        if self.discard:
            self.close()
            return
        try:
            report = result.result()
            # The consumer copies the finished file before the capture workspace is released.
            self.accept(self.output, report)
        except Exception as exc:
            self.status.config(text=str(exc))
            self.source.config(state='readonly')
            self.microphone.config(state='readonly')
            self.scan_button.config(state='normal')
            self.start_button.config(state='normal')
            self.stop_button.config(state='disabled')
        else:
            self.close()

    def close(self):
        if self.job is not None:
            self.discard = True
            self.stop.set()
            self.status.config(text='Finishing capture…')
            return
        self.pool.shutdown(wait=False)
        self.folder.cleanup()
        self.window.destroy()
