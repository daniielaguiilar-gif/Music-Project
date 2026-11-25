"""Offline editor workflow increment: local session browser, drag and export."""
import argparse
import tkinter as tk
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk, filedialog, messagebox
from desktop import Editor
import workspace as ws
from workspace import ar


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
    rows = [(key, a['session'], len(s['tracks']), len(a['clips']), mtime)
            for key, (s, a, mtime) in found.items() if key not in parents]
    return sorted(rows, key=lambda row: (-row[4], row[0])), errors


class PeakCache:
    def __init__(self, store, capacity=128):
        self.store, self.capacity = store, capacity
        self.items = OrderedDict()

    def get(self, clip, bins):
        key = (clip['media'], clip['offset'], clip['length'], bins)
        if key not in self.items:
            self.items[key] = tuple(ws.waveform(self.store, clip, bins))
            if len(self.items) > self.capacity:
                self.items.popitem(last=False)
        self.items.move_to_end(key)
        return self.items[key]


class WorkflowEditor(Editor):
    def __init__(self, root, store, worker, key=None):
        self.cache = PeakCache(store)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.drag = None
        super().__init__(root, store, worker, key)
        root.title('Music Project | Offline arrangement')
        self.canvas.bind('<B1-Motion>', self.drag_motion)
        self.canvas.bind('<ButtonRelease-1>', lambda e: self.safe(lambda: self.drag_end(e)))
        root.protocol('WM_DELETE_WINDOW', self.close)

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
        ttk.Label(dialog, text=f'{len(rows)} saved branch tips • {errors} unreadable snapshots', padding=8).pack(fill='x')
        listing = tk.Listbox(dialog, height=10, exportselection=False); listing.pack(fill='both', expand=True, padx=8)
        for key, session, tracks, clips, _ in rows:
            listing.insert('end', f'Session {session[:8]} | {tracks} tracks | {clips} clips | version {key[:12]}')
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
        self.job = self.pool.submit(ws.export, self.store, key, self.worker, path)
        self.status.config(text='Exporting saved version '+key[:12])
        self.root.after(30, self.poll_export)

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
        self.pool.shutdown(wait=False)
        self.root.destroy()


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--store',required=True); p.add_argument('--worker',required=True); p.add_argument('--snapshot'); a=p.parse_args()
    root=tk.Tk(); WorkflowEditor(root,ar.Store(a.store),a.worker,a.snapshot); root.mainloop()
