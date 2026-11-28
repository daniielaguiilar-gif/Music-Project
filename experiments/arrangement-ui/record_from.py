"""One explicit source chooser for Arrangement capture."""
import tkinter as tk
from tkinter import ttk


SOURCES = (
    ('interface-input', 'Audio interface input 1', 'Record the selected interface input to the selected audio track.'),
    ('microphone', 'Windows microphone', 'Choose a Windows microphone and record it to the selected audio track.'),
    ('computer-output', 'Computer output', 'Choose a Windows loopback endpoint and capture its stereo output.'),
    ('arrangement-mix', 'Internal arrangement mix', 'Render the saved arrangement into a new muted Internal Mix track.'),
)


def dispatch(editor, source):
    """Keep source routing in one place while preserving existing capture implementations."""
    if source == 'interface-input':
        return editor.midi_transport('Record')
    if source == 'microphone':
        return editor.open_arrangement_capture('Record audio')
    if source == 'computer-output':
        return editor.open_arrangement_capture('Record computer output')
    if source == 'arrangement-mix':
        return editor.capture_internal_mix()
    raise ValueError('Choose a recording source')


class RecordFromDialog:
    """Small source-first entry point; device-specific settings remain in their existing flows."""
    def __init__(self, editor, parent):
        self.editor = editor
        self.window = tk.Toplevel(parent)
        self.window.title('Record From')
        self.window.transient(parent)
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        self.choice = tk.StringVar(master=self.window, value=SOURCES[0][0])
        ttk.Label(self.window, text='Choose what you want to capture', font=('Segoe UI', 11, 'bold')).pack(
            anchor='w', padx=14, pady=(14, 4))
        ttk.Label(self.window, text='The next screen only asks for settings needed by that source.',
                  wraplength=440).pack(anchor='w', padx=14, pady=(0, 8))
        choices = ttk.Frame(self.window, padding=(8, 0))
        choices.pack(fill='x', padx=6)
        for identity, label, detail in SOURCES:
            item = ttk.Frame(choices, padding=(6, 5))
            item.pack(fill='x')
            ttk.Radiobutton(item, text=label, value=identity, variable=self.choice).pack(anchor='w')
            ttk.Label(item, text=detail, wraplength=410).pack(anchor='w', padx=(23, 0))
        bar = ttk.Frame(self.window, padding=10)
        bar.pack(fill='x')
        ttk.Button(bar, text='Cancel', command=self.close).pack(side='right')
        ttk.Button(bar, text='Continue', command=lambda: editor.safe(self.continue_capture)).pack(side='right', padx=6)
        self.window.grab_set()

    def continue_capture(self):
        source = self.choice.get()
        self.close()
        dispatch(self.editor, source)

    def close(self):
        if self.window.winfo_exists():
            self.window.destroy()
