"""Offline editor workflow increment: local session browser, drag and export."""
import argparse
import sys
import tkinter as tk
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from desktop import Editor
import workspace as ws
from workspace import ar

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'session-io'))
from bridge import Prepared


def catalog(store):
    """Discover valid branch tips from immutable files; never delete or rewrite history."""
    found, errors = {}, 0
    folder = store.root / ws.KIND
    if not folder.exists():
        return [], errors
    for path in folder.iterdir():
        key = path.name
        if not path.is_file() or len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
            continue
        try:
            state = ws.reopen(store, key)
            arrangement = ar.reopen(store, state['arrangement'])
            found[key] = (state, arrangement, path.stat().st_mtime)
        except (OSError, ValueError, TypeError, KeyError, EOFError):
            errors += 1
    parents = {state['parent'] for state, _, _ in found.values()}
    originals = {s['alternative']['base'] for s, _, _ in found.values() if 'alternative' in s}
    rows = [(key, a['session'], len(s['tracks']), len(a['clips']), mtime,
             s.get('alternative', {}).get('label', ''))
            for key, (s, a, mtime) in found.items() if key not in parents or key in originals]
    return sorted(rows, key=lambda row: (-row[4], row[0])), errors


class PeakCache:
    def __init__(self, store, capacity=128):
        self.store, self.capacity = store, capacity
        self.items = OrderedDict()

    def get(self, clip, bins):
        key = (clip['media'], clip.get('right_media'), clip['offset'], clip['length'], bins)
        if key not in self.items:
            self.items[key] = tuple(ws.waveform(self.store, clip, bins))
            if len(self.items) > self.capacity:
                self.items.popitem(last=False)
        self.items.move_to_end(key)
        return self.items[key]


class WorkflowEditor(Editor):
    def __init__(self, root, store, worker, key=None, transport_library=None, output=None):
        self.cache = PeakCache(store)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.drag = None
        self.transport_library = transport_library
        self.output_config = output
        self.transport = None
        self.transport_timer = None
        super().__init__(root, store, worker, key)
        if self.transport_library is not None:
            self.add_transport_controls()
        root.title('Music Project | Arrangement')
        if self.output_config:
            self.status.config(text='Ready')
        self.canvas.bind('<B1-Motion>', self.drag_motion)
        self.canvas.bind('<ButtonRelease-1>', lambda e: self.safe(lambda: self.drag_end(e)))
        root.protocol('WM_DELETE_WINDOW', self.close)

    def add_transport_controls(self):
        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill='x', before=self.canvas.master)
        for label, callback in [('Play', self.play), ('Stop', self.stop)]:
            ttk.Button(bar, text=label, command=lambda fn=callback: self.safe(fn)).pack(side='left', padx=3)
        ttk.Label(bar, text='Position (frames)').pack(side='left', padx=(8, 2))
        self.seek_frame = tk.StringVar(value='0')
        entry = ttk.Entry(bar, textvariable=self.seek_frame, width=10)
        entry.pack(side='left')
        entry.bind('<Return>', lambda _: self.safe(self.seek))
        ttk.Button(bar, text='Seek', command=lambda: self.safe(self.seek)).pack(side='left', padx=3)
        self.transport_status = ttk.Label(bar)
        self.show_transport({'position': 0, 'playing': False})
        self.transport_status.pack(side='left', padx=8)

    def prepare_transport(self):
        if self.transport is None:
            rate = self.output_config[3] if self.output_config and len(self.output_config) == 4 else ar.RATE
            session = Prepared(self.store, self.key, self.transport_library, capacity=1, rate=rate)
            if self.output_config:
                try:
                    session.open_output(*self.output_config[:3])
                except Exception:
                    session.close()
                    self.transport_status.config(text='Audio output unavailable')
                    raise
            self.transport = session
        return self.transport

    def show_transport(self, state):
        mode = 'Playing' if state['playing'] else 'Stopped'
        source = self.output_config[1] if self.output_config else 'Simulated audio'
        self.transport_status.config(text=f'{source} • {mode} • Frame {state["position"]}')

    def cancel_transport_timer(self):
        if self.transport_timer is not None:
            self.root.after_cancel(self.transport_timer)
            self.transport_timer = None

    def reset_transport(self):
        self.cancel_transport_timer()
        if self.transport is not None:
            self.transport.close()
            self.transport = None
        self.show_transport({'position': 0, 'playing': False})
        self.seek_frame.set('0')

    def refresh(self):
        if self.transport is not None and self.transport.key != self.key:
            self.reset_transport()
        super().refresh()

    def process_transport(self, frames):
        try:
            ok, left, right = self.transport.process(frames)
            if not ok:
                raise RuntimeError('Native transport processing failed')
            self.show_transport(self.transport.status())
        except Exception:
            self.reset_transport()
            raise
        return left, right

    def schedule_transport(self):
        if not self.output_config and not self.transport.status()['playing']:
            self.cancel_transport_timer()
        elif self.transport_timer is None:
            self.transport_timer = self.root.after(20, lambda: self.safe(self.transport_tick))

    def transport_tick(self):
        self.transport_timer = None
        if self.output_config:
            state = self.transport.status(retry_later=True)
            if not self.transport.output_active() or (state and state['failed']):
                self.reset_transport()
                self.transport_status.config(text='Audio output disconnected • Press Play to reconnect')
                return
            if state is not None:
                self.show_transport(state)
        else:
            self.process_transport(ar.RATE // 50)
        self.schedule_transport()

    def play(self):
        transport = self.prepare_transport()
        if self.output_config:
            transport.command('play')
        elif not transport.status()['playing']:
            transport.command('play')
            self.process_transport(1)
        self.schedule_transport()

    def stop(self):
        if self.transport is not None:
            self.transport.command('stop')
            if self.output_config:
                self.schedule_transport()
            else:
                self.cancel_transport_timer()
                self.process_transport(1)
        self.seek_frame.set('0')

    def seek(self):
        frame = ar.integer(int(self.seek_frame.get()), 0, ar.LIMIT)
        transport = self.prepare_transport()
        transport.command('seek', frame)
        if not self.output_config:
            self.process_transport(1)
        self.schedule_transport()

    def peaks(self, clip, bins):
        return self.cache.get(clip, bins)

    def bind_clip(self, tag, clip, scale):
        self.canvas.tag_bind(tag, '<Button-1>', lambda e: self.drag_start(e, clip, scale))

    def drag_start(self, event, clip, scale):
        self.select(clip['id'])
        self.drag = (self.key, clip['id'], clip['position'], clip['length'], event.x, scale)

    def drag_position(self, event):
        _, _, pos, length, x, scale = self.drag
        return max(0, min(ar.LIMIT-length, pos+round((event.x-x)/scale)))

    def drag_motion(self, event):
        if not self.drag:
            return
        pos = self.drag_position(event)
        self.status.config(text=f'Move preview: {pos/ar.RATE:.3f}s • release to save')

    def drag_end(self, event):
        if not self.drag:
            return
        key, cid, pos, _, _, _ = self.drag
        destination = self.drag_position(event)
        moved = abs(event.x-self.drag[4]) >= 3
        self.drag = None
        if key == self.key and moved and destination != pos:
            self.mutate('move', cid, position=destination)
        else:
            self.status.config(text='Selected clip '+cid[:8])

    def mutate(self, action, target=None, **values):
        if self.job is not None:
            raise ValueError('Finish the current export before editing')
        super().mutate(action, target, **values)

    def new(self):
        if self.job is not None:
            raise ValueError('Finish the current export before creating a session')
        super().new()

    def open(self):
        rows, errors = catalog(self.store)
        dialog = tk.Toplevel(self.root); dialog.title('Saved sessions and branches')
        dialog.geometry('680x340'); dialog.transient(self.root)
        ttk.Label(dialog, text=f'{len(rows)} saved versions • {errors} unreadable snapshots', padding=8).pack(fill='x')
        listing = tk.Listbox(dialog, height=10, exportselection=False); listing.pack(fill='both', expand=True, padx=8)
        for key, session, tracks, clips, _, alternative in rows:
            label = f'Alternative · {alternative}' if alternative else f'Session {session[:8]}'
            listing.insert('end', f'{label} | {tracks} tracks | {clips} clips | version {key[:12]}')
        def choose():
            selection = listing.curselection()
            if selection:
                self.open_key(rows[selection[0]][0]); dialog.destroy()
        ttk.Button(dialog, text='Open selected', command=lambda: self.safe(choose)).pack(pady=8)
        listing.bind('<Double-Button-1>', lambda _: self.safe(choose))

    def open_key(self, key):
        ws.reopen(self.store, key)
        self.key = key; self.forward.clear(); self.drag = None; self.refresh()

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension='.wav', filetypes=[('WAV','*.wav')], parent=self.root)
        if path:
            self.start_export(path)

    def start_export(self, path):
        if self.job is not None:
            raise ValueError('Export already running')
        key = self.key
        self.job = self.pool.submit(self.export_snapshot, key, path)
        self.status.config(text='Exporting saved version '+key[:12])
        self.root.after(30, self.poll_export)

    def export_snapshot(self, key, path):
        return ws.export(self.store, key, self.worker, path)

    def poll_export(self):
        if not self.job.done():
            self.root.after(30, self.poll_export); return
        job, self.job = self.job, None
        try:
            report = job.result()
            self.status.config(text=f'Exported {report["frames"]} frames from {report["workspace"][:12]}; clipped samples: {report["clipped_channel_samples"]}')
        except Exception as exc:
            self.status.config(text='Export failed: '+str(exc))

    def close(self):
        if self.job is not None:
            messagebox.showinfo('Export running','Wait for export completion before closing.',parent=self.root)
            return
        if self.transport is not None:
            self.reset_transport()
        self.pool.shutdown(wait=False)
        self.root.destroy()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--store', required=True)
    parser.add_argument('--worker', required=True)
    parser.add_argument('--snapshot')
    parser.add_argument('--transport-library', help='Enable transport with the native session library')
    parser.add_argument('--output-api', help='Exact native audio API name')
    parser.add_argument('--output-device', help='Exact native output device name')
    parser.add_argument('--output-buffer', type=int, default=256)
    args = parser.parse_args()
    if args.output_api or args.output_device:
        if not (args.output_api and args.output_device and args.transport_library):
            parser.error('native output requires --output-api, --output-device and --transport-library')
        if not 1 <= args.output_buffer <= 4096:
            parser.error('--output-buffer must be between 1 and 4096 frames')
        output = (args.output_api, args.output_device, args.output_buffer)
    else:
        output = None
    root = tk.Tk()
    WorkflowEditor(root, ar.Store(args.store), args.worker, args.snapshot, args.transport_library, output)
    root.mainloop()
