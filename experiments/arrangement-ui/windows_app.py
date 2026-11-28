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
import time
import uuid
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox, simpledialog

from workflow import WorkflowEditor, ar, ws
import arrangement_view
from mixer_overlay import MixerOverlay
from creative_dock import CreativeDock
from midi_regions import MAX_BYTES
from mininova_rows import PROFILE as MININOVA, ROWS
from devices import CATALOG
from bridge import EFFECT_KINDS
from arrangement_export import export
from wav_import import read_wav
from audio_routes import RoutePicker, audio_devices, audio_preferences
from hardware import MappingPanel
from notes_desktop import DesktopNotes
from mix_workspace import MixWorkspace
from capture_dialog import CaptureDialog
from desktop_capture import timeline_audio
from internal_capture import place_mix, render_mix
from record_from import RecordFromDialog
from panel_layouts import TRANSPORT
from effect_test import EffectTest
import updates
from recording import Journal, Prepared, record, recover
from placement import attach, cs
from sample_rate import DEVICE_RATES

CREATE_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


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
        self.beat_grid = tk.StringVar(master=root, value='Beats')
        self.playhead = 0
        self.lane_widgets = []
        self.midi_effects = {}
        self.midi_effect_timer = None
        self.eq_audition = None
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
        self.mixer_overlay = MixerOverlay(self)
        self.creative_dock = CreativeDock(self)
        self.root.title('Music Project | Arrangement')
        for widget in (self.info, self.snapshot, self.session_bar, self.track_bar, self.edit_bar):
            widget.pack_forget()
        self.build_menu()
        ttk.Button(self.arrangement_heading, text='Creative Dock',
                   command=self.creative_dock.toggle).pack(side='right')
        self.root.minsize(810, 500)
        self.status.config(text='Choose an audio device in Audio Settings.')
        self.devices = {'input': [], 'output': []}
        self.input_config = None
        self.audio_window = None
        self.audio_preferences = self.store.root / 'audio-settings.json'
        if self.audio_preferences.exists():
            try:
                routes = audio_preferences(json.loads(self.audio_preferences.read_text(encoding='utf-8')))
                self.input_config, self.output_config = routes['input'], routes['output']
                self.show_transport({'position': 0, 'playing': False})
                self.show_audio_settings()
            except (OSError, ValueError, TypeError):
                pass
        self.reports_dir = self.store.root / 'diagnostics'
        self.reports_dir.mkdir(exist_ok=True)
        revision = assets.parent / 'BUILD-REVISION.txt'
        self.revision = revision.read_text(encoding='utf-8-sig').strip() if revision.exists() else 'source'
        if getattr(sys, 'frozen', False) and self.revision != 'source':
            self.update_timer = self.root.after(5000, self.scan_updates)
        else:
            self.update_timer = None

    def build_menu(self):
        bar = tk.Menu(self.root)
        self.root.configure(menu=bar)
        groups = {
            'File': [('New arrangement', self.new), ('Open snapshot…', self.open),
                     ('Copy snapshot ID', self.copy_snapshot), None,
                     ('Import WAV…', self.import_audio), ('Import MIDI…', self.import_midi),
                     ('Export WAV…', self.export)],
            'Edit': [('Undo', self.back), ('Redo', self.next), None,
                     *((label, lambda name=action: self.edit(name)) for label, action in (
                         ('Move clip…', 'move'), ('Trim clip…', 'trim'), ('Split clip…', 'split'),
                         ('Duplicate clip…', 'duplicate'), ('Remove clip', 'remove'),
                         ('Assign clip to selected track', 'assign')))],
            'View': [('Mixer', self.mixer_overlay.toggle), ('Devices', lambda: self.open_mix(1)),
                     ('Notes', self.open_notes), ('Creative Dock', self.creative_dock.toggle)],
            'Transport': [(action, lambda name=action: self.midi_transport(name))
                          for action in (*TRANSPORT, 'Nearest bar', 'Go to end')],
            'Capture': [('Record From…', self.open_record_from)],
            'Settings': [('Audio Settings', lambda: self.open_audio(0)),
                         ('Hardware Settings', lambda: self.open_audio(2)),
                         ('Diagnostics', lambda: self.open_audio(1)),
                         ('Microphones', lambda: self.open_audio(3)),
                         ('Effects test', lambda: self.open_audio(4))],
            'Help': [('Find command…', self.open_commands), ('Scan for updates', lambda: self.scan_updates(interactive=True))],
        }
        self.menu_actions = groups
        self.root.bind('<Control-Shift-P>', lambda _: self.open_commands())
        for title, actions in groups.items():
            menu = tk.Menu(bar, tearoff=False)
            for action in actions:
                if action is None:
                    menu.add_separator()
                else:
                    label, callback = action
                    menu.add_command(label=label, command=lambda fn=callback: self.safe(fn),
                                     accelerator='Ctrl+Shift+P' if label == 'Find command…' else '')
            bar.add_cascade(label=title, menu=menu)

    def open_commands(self):
        if getattr(self, 'command_window', None) and self.command_window.winfo_exists():
            self.command_window.lift()
            return
        window = self.command_window = tk.Toplevel(self.root)
        window.title('Music Project | Find command')
        window.geometry('450x320')
        window.transient(self.root)
        query = tk.StringVar(master=window)
        entry = ttk.Entry(window, textvariable=query)
        entry.pack(fill='x', padx=10, pady=10)
        results = tk.Listbox(window, exportselection=False)
        results.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        commands = [(group, label, callback) for group, actions in self.menu_actions.items()
                    for action in actions if action for label, callback in (action,)
                    if label != 'Find command…']
        matches = []

        def update(*_):
            words = query.get().lower().split()
            matches[:] = [(label, callback) for group, label, callback in commands
                          if all(word in f'{group} {label}'.lower() for word in words)]
            results.delete(0, 'end')
            for label, _ in matches:
                results.insert('end', label)
            if matches:
                results.selection_set(0)

        def run(_event=None):
            selected = results.curselection()
            if selected:
                callback = matches[selected[0]][1]
                window.destroy()
                self.safe(callback)

        query.trace_add('write', update)
        entry.bind('<Return>', run)
        entry.bind('<Down>', lambda _: results.focus_set())
        results.bind('<Return>', run)
        results.bind('<Double-Button-1>', run)
        window.bind('<Escape>', lambda _: window.destroy())
        update()
        entry.focus_set()

    def copy_snapshot(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.key)
        self.status.config(text='Snapshot ID copied')

    def add_transport_controls(self):
        bar = ttk.LabelFrame(self.root, text='Transport', padding=(10, 8))
        bar.pack(fill='x', before=self.canvas.master, padx=8, pady=8)
        buttons = (('Return to start', '│◀  Start'), ('Record', '●  Record'),
                   ('Play / Pause', '▶  Play'), ('Stop', '■  Stop'),
                   ('Nearest bar', '│  Nearest bar'), ('Go to end', '▶│  End'))
        for action, label in buttons:
            button = ttk.Button(bar, text=label, width=13 if action == 'Nearest bar' else 9,
                                command=lambda name=action: self.safe(lambda: self.midi_transport(name)))
            button.pack(side='left', padx=(0, 4))
            if action == 'Play / Pause':
                self.play_button = button
        heading = self.arrangement_heading = ttk.Frame(self.root, padding=(8, 1))
        heading.pack(fill='x', before=self.canvas.master)
        ttk.Label(heading, text='Arrangement', font=('Segoe UI', 13, 'bold')).pack(side='left', padx=(0, 10))
        add_track = ttk.Menubutton(heading, text='＋', width=3)
        types = tk.Menu(add_track, tearoff=False)
        for kind in ('Audio', 'MIDI'):
            types.add_command(label=f'{kind} track', command=lambda name=kind: self.safe(lambda: self.add_typed(name)))
        add_track.configure(menu=types)
        add_track.pack(side='left')
        self.seek_frame = tk.StringVar(value='0')
        self.transport_status = ttk.Label(bar, width=21)
        self.transport_status.pack(side='left', padx=10)
        self.tempo_value = tk.StringVar(value=str(self.state.get('tempo', 120)))
        self.tempo_entry = ttk.Entry(bar, width=6, textvariable=self.tempo_value)
        self.tempo_entry.pack(side='right', padx=4)
        self.tempo_entry.bind('<Return>', lambda _: self.safe(self.set_tempo))
        self.tempo_entry.bind('<FocusOut>', lambda _: self.safe(self.set_tempo))
        ttk.Label(bar, text='BPM').pack(side='right')
        grid = ttk.Combobox(bar, width=12, state='readonly', textvariable=self.beat_grid,
                            values=('Bars', 'Beats', 'Half beats', 'Quarter beats'))
        grid.pack(side='right', padx=4)
        grid.bind('<<ComboboxSelected>>', lambda _: self.draw())
        for mode in ('Beats', 'Time'):
            ttk.Radiobutton(bar, text=mode, value=mode, variable=self.ruler_mode,
                            command=self.draw).pack(side='right', padx=4)
        self.show_transport({'position': 0, 'playing': False})

    def set_tempo(self):
        try:
            bpm = int(self.tempo_value.get())
        except ValueError:
            bpm = self.state.get('tempo', 120)
        if not 30 <= bpm <= 300:
            raise ValueError('Tempo must be between 30 and 300 BPM')
        if bpm != self.state.get('tempo', 120):
            self.mutate('tempo', bpm=bpm)

    def add_typed(self, label):
        used = {track['name'] for track in self.state['tracks']}
        number = next(i for i in range(1, 18) if f'{label} {i}' not in used)
        self.mutate('add_track', name=f'{label} {number}', kind=label.lower())
        self.select_track(self.state['tracks'][-1]['id'])

    def remove_track(self, identity):
        name = next(track['name'] for track in self.state['tracks'] if track['id'] == identity)
        occupied = identity in self.state['membership'].values() or any(
            clip['track_id'] == identity for clip in self.state.get('midi_clips', []))
        if occupied and not messagebox.askyesno(
                'Remove track', f'Remove {name} and its clips from this arrangement? Use Edit → Undo to restore them.',
                parent=self.root):
            return
        self.mutate('remove_track', identity)

    def set_lane_control(self, identity, **fields):
        track = next(track for track in self.state['tracks'] if track['id'] == identity)
        if any(track.get(key) != value for key, value in fields.items()):
            self.safe(lambda: self.mutate('track_controls', identity, **fields))

    def pick_track_color(self, identity, color):
        _, chosen = colorchooser.askcolor(color=color, title='Track color', parent=self.root)
        if chosen and any(track['id'] == identity for track in self.state['tracks']):
            self.set_lane_control(identity, color=chosen.lower())

    def selected_track_id(self):
        identity = self.labels.get(self.track.get())
        if identity is None:
            raise ValueError('Add a track first with the + button')
        return identity

    def export_snapshot(self, key, path):
        return export(self.store, key, self.transport_library, path)

    def import_audio(self):
        track = self.selected_track_id()
        path = filedialog.askopenfilename(filetypes=[('WAV', '*.wav')], parent=self.root)
        if path:
            original, channels = read_wav(path)
            fields = {'right_data': channels[1]} if len(channels) == 2 else {}
            self.mutate('import', track_id=track, data=channels[0], original=original, **fields)
            layout = 'Stereo' if len(channels) == 2 else 'Mono'
            self.status.configure(text=f'{layout} WAV imported · {Path(path).name}')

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
            self.mutate('import_midi', track_id=self.selected_track_id(), position=self.playhead,
                        name=Path(path).name, data=data)
            self.status.config(text='MIDI region added • MIDI playback is pending')

    def draw(self):
        if hasattr(self, 'arrangement'):
            arrangement_view.draw(self)

    def show_transport(self, state):
        self.playhead = state['position']
        self.play_button.configure(text='Ⅱ  Pause' if state['playing'] else '▶  Play')
        if self.mix_window and self.mix_window.window.winfo_exists():
            self.mix_window.update_meters()
        if hasattr(self, 'mixer_overlay'):
            self.mixer_overlay.update_meters()
        mode = 'Playing' if state['playing'] else 'Stopped'
        if self.eq_audition is not None:
            mode += ' · B'
        self.transport_status.config(text=f'{arrangement_view.clock_text(self.playhead)}   {mode}')
        arrangement_view.draw_playhead(self)

    def click_ruler(self, event):
        location = self.canvas.canvasx(event.x) - arrangement_view.HEADER
        self.seek_frame.set(str(max(0, min(self.content_end if self.transport else self.timeline_end, round(location / self.timeline_scale)))))
        self.seek()

    def seek(self):
        if self.transport is None:
            self.show_transport({'position': int(self.seek_frame.get()), 'playing': False})
        else:
            super().seek()

    def play(self):
        start = min(self.playhead, self.content_end)
        if self.transport is None and start:
            self.seek_frame.set(str(start))
            self.prepare_transport()
            super().seek()
        super().play()

    def stop(self):
        super().stop()
        if self.transport is None:
            self.show_transport({'position': 0, 'playing': False})

    def set_eq_audition(self, candidate):
        if candidate is not None:
            if candidate.base != self.key:
                raise ValueError('Stage the EQ again from the current arrangement')
            if self.recording or (self.capture_window and self.capture_window.window.winfo_exists()):
                raise ValueError('Finish recording before auditioning')
        previous = self.eq_audition
        if candidate is previous:
            return
        try:
            if self.transport is not None:
                if previous is not None:
                    previous.audition(self.transport, False)
                if candidate is not None:
                    candidate.audition(self.transport, True)
        except (RuntimeError, ValueError):
            self.eq_audition = None
            self.reset_transport()
            raise
        self.eq_audition = candidate
        if self.transport is not None:
            state = self.transport.status(retry_later=True)
            if state is not None:
                self.show_transport(state)

    def mutate(self, action, target=None, **values):
        if self.recording:
            raise ValueError('Finish recording before editing the arrangement')
        if self.eq_audition is not None:
            self.creative_dock.suspend_audition()
        updating_effect = action == 'track_devices' and values.get('operation') == 'update'
        live = self.transport and self.transport.live_graph
        if not live or not (action in ('track_controls', 'track_volumes', 'tempo') or updating_effect):
            return super().mutate(action, target, **values)
        if self.job is not None:
            raise ValueError('Finish the current export before editing')
        key = ws.change(self.store, self.key, action, target, **values)
        updated = ws.reopen(self.store, key)
        error = None
        try:
            if updating_effect:
                track = next(track for track in updated['tracks'] if track['id'] == target)
                slot, node = next((slot, node) for slot, node in enumerate(track['devices'])
                                  if node['id'] == values['device_id'])
                self.transport.update_effect(target, slot, node)
            else:
                self.transport.update_mix(updated, self.state)
            self.transport.key = key
        except RuntimeError as exc:
            error = exc
            self.reset_transport()
        self.key = key
        self.forward.clear()
        self.refresh()
        if error:
            self.status.config(text=f'{error}. Settings saved. Press Play to resume.')

    def effect_targets(self):
        for index, track in enumerate(self.state['tracks'], 1):
            for slot, node in enumerate(track.get('devices', []), 1):
                if node['type'] in EFFECT_KINDS:
                    spec = CATALOG[node['type']]
                    name = f'{index}. {track["name"]} • {slot}. {spec.name} / {spec.label}'
                    yield name, f'effect:{track["id"]}:{node["id"]}'

    def queue_midi_effect(self, target, value):
        if target not in dict(self.effect_targets()).values():
            return False
        self.midi_effects[target] = value
        if self.midi_effect_timer is None:
            self.midi_effect_timer = self.root.after(100, lambda: self.safe(self.apply_midi_effects))
        return True

    def apply_midi_effects(self):
        changes, self.midi_effects = self.midi_effects, {}
        self.midi_effect_timer = None
        if self.recording or self.job:
            return
        for target, amount in changes.items():
            _, identity, device = target.split(':')
            track = next((track for track in self.state['tracks'] if track['id'] == identity), None)
            node = next((node for node in (track or {}).get('devices', []) if node['id'] == device), None)
            if node and node['type'] in EFFECT_KINDS:
                spec = CATALOG[node['type']]
                value = round(spec.low + amount * (spec.high - spec.low), 2)
                if node['parameters'][spec.parameter] != value:
                    self.mutate('track_devices', identity, operation='update', device_id=device,
                                parameters={spec.parameter: value}, bypassed=node['bypassed'])

    def refresh(self):
        if self.eq_audition is not None and self.eq_audition.base != self.key:
            self.eq_audition = None
            self.reset_transport()
        super().refresh()
        if getattr(self, 'audio_window', None) and self.audio_window.winfo_exists():
            self.mapping.refresh_targets()
        if hasattr(self, 'mixer_overlay'):
            self.mixer_overlay.refresh()
        if hasattr(self, 'creative_dock'):
            self.creative_dock.refresh()
        if hasattr(self, 'tempo_value'):
            self.tempo_value.set(str(self.state.get('tempo', 120)))
        if self.mix_window and self.mix_window.window.winfo_exists():
            self.mix_window.refresh()

    def open_mix(self, tab):
        if not self.mix_window or not self.mix_window.window.winfo_exists():
            self.mix_window = MixWorkspace(self)
        self.mix_window.open(tab)

    def open_channel(self, identity, tab, *, eq=None, add_eq=False):
        def show():
            self.select_track(identity)
            if add_eq:
                self.mutate('track_devices', identity, operation='add', kind='high_shelf')
            self.open_mix(tab)
            mixer = self.mix_window
            mixer.mix_list.selection_set(identity)
            mixer.load_mix()
            if tab == 1:
                mixer.open_selected_devices()
                if eq is not None:
                    mixer.refresh_chain(eq['id'])
                elif add_eq:
                    mixer.refresh_chain(mixer.chain.get_children()[-1])
        self.safe(show)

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
        self.creative_dock.suspend_audition()
        workspace, track = self.key, self.selected_track_id()
        self.capture_window = CaptureDialog(self, self.root, mode,
            lambda path, report: self.import_capture(path, report, workspace, track), limit=30)

    def open_record_from(self):
        if self.recording or self.job or self.update_job:
            raise ValueError('Finish the current operation first')
        if getattr(self, 'record_from_window', None) and self.record_from_window.window.winfo_exists():
            self.record_from_window.window.lift()
            return
        self.creative_dock.suspend_audition()
        self.record_from_window = RecordFromDialog(self, self.root)

    def import_capture(self, path, report, workspace, track):
        if self.key != workspace:
            raise ValueError('Return to the original arrangement to import this capture')
        converted = timeline_audio(path)
        original = self.store.put('source-captures', path.read_bytes())
        self.mutate('import', track_id=track, data=converted, capture=original)
        self.status.config(text='Capture added to arrangement · ' + report)

    def capture_internal_mix(self):
        if self.recording or self.job or self.update_job:
            raise ValueError('Finish the current operation first')
        self.creative_dock.suspend_audition()
        workspace = self.key
        self.job = self.pool.submit(render_mix, self.store, workspace, self.transport_library)
        self.status.config(text='Capturing the saved arrangement mix…')
        self.root.after(50, lambda: self.safe(lambda: self.poll_internal_mix(workspace)))

    def poll_internal_mix(self, workspace):
        if not self.job.done():
            self.root.after(50, lambda: self.safe(lambda: self.poll_internal_mix(workspace)))
            return
        task, self.job = self.job, None
        capture = task.result()
        key, track, clip = place_mix(self.store, capture)
        self.open_key(key)
        self.select_track(track)
        self.select(clip)
        self.status.config(text=(f'Internal mix captured to muted track · '
                                 f'{capture.frames / ar.RATE:.2f} s · '
                                 f'{capture.clipped_channel_samples} clipped samples'))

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
        bar = ttk.Frame(settings)
        bar.pack(fill='x', pady=(0, 8))
        self.device_count = ttk.Label(bar, text='Scan to find recording interfaces and playback outputs.')
        self.device_count.pack(side='left')
        ttk.Button(bar, text='Scan devices', command=lambda: self.safe(self.scan)).pack(side='right')
        self.route_pickers = {
            direction: RoutePicker(settings, direction, lambda name: self.safe(lambda: self.inspect(name)))
            for direction in ('input', 'output')
        }
        self.set_devices(initial=True)
        ttk.Button(settings, text='Apply', command=lambda: self.safe(self.apply_audio)).pack(anchor='e')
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

    def set_devices(self, *, initial=False):
        configs = {'input': self.input_config, 'output': self.output_config}
        for direction, picker in self.route_pickers.items():
            picker.show_devices(self.devices[direction], configs[direction], initial=initial)

    def scan(self):
        self.devices = audio_devices(self.diagnostic_command('list'))
        self.set_devices()
        self.device_count.configure(text=f'{len(self.devices["input"])} recording interfaces · '
                                         f'{len(self.devices["output"])} playback outputs')

    def inspect(self, direction):
        picker = self.route_pickers[direction]
        selected = picker.selected_endpoint()
        picker.reset_format()
        picker.detected.configure(text='')
        if selected:
            api, name = selected
            picker.show_format(self.diagnostic_command('inspect', api, name if direction == 'input' else '-', name))

    def show_audio_settings(self):
        input_name = self.input_config[1] if self.input_config else 'None'
        output_name = self.output_config[1] if self.output_config else 'None'
        self.status.configure(text=f'Input · {input_name}   |   Output · {output_name}')

    def apply_audio(self):
        if self.recording:
            raise ValueError('Finish recording before changing audio settings')
        routes = {direction: picker.apply() for direction, picker in self.route_pickers.items()}
        temporary = self.audio_preferences.with_suffix('.tmp')
        temporary.write_text(json.dumps(routes), encoding='utf-8')
        temporary.replace(self.audio_preferences)
        if routes['output'] != self.output_config:
            self.reset_transport()
        self.input_config, self.output_config = routes['input'], routes['output']
        self.show_audio_settings()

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
            config = (report['api'], report['device'], report['buffer'], report['rate'])
            self.start_recording(place=False, microphone=report.get('microphone', False), config=config)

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
            end = self.content_end
            if action == 'Return to start':
                frame = 0
            elif action == 'Go to end':
                frame = end
            elif action == 'Nearest bar':
                frame = arrangement_view.nearest_bar(current, self.state.get('tempo', 120), end)
            else:
                frame = max(0, min(end, current + offsets[action]))
            self.seek_frame.set(str(frame))
            self.seek()

    def prepare_transport(self):
        if self.audio_window and self.audio_window.winfo_exists():
            self.effect_test.stop()
        if not self.output_config:
            raise ValueError('Select a playback output in Audio Settings')
        new_transport = self.transport is None
        session = super().prepare_transport()
        if new_transport and self.eq_audition is not None:
            try:
                self.eq_audition.audition(session, True)
            except (RuntimeError, ValueError):
                self.eq_audition = None
                self.reset_transport()
                raise
        return session

    def start_recording(self, *, place=True, microphone=False, note_receiver=None, config=None):
        track = self.selected_track_id() if place else self.labels.get(self.track.get())
        config = config or self.input_config
        if not config:
            raise ValueError('Select a recording input in Audio Settings')
        if self.job or self.recording or self.update_job:
            raise ValueError('Wait for the current operation to finish')
        if self.audio_window and self.audio_window.winfo_exists():
            self.effect_test.stop()
        self.creative_dock.suspend_audition()
        self.reset_transport()
        api, device, buffer, rate = config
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
        self.recording = process, folder, log, window, self.key, track, place, config, microphone, note_receiver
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
        if not self.job and not self.recording and self.midi_effect_timer is not None:
            self.root.after_cancel(self.midi_effect_timer)
            self.apply_midi_effects()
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
        def fail_callback(error, value, trace):
            import traceback
            Path(sys.argv[2]).write_text(''.join(traceback.format_exception(error, value, trace)),
                                         encoding='utf-8')
            root.destroy()

        root.report_callback_exception = fail_callback
        with tempfile.TemporaryDirectory() as directory:
            editor = WindowsEditor(root, ar.Store(directory), assets)
            root.update_idletasks()
            editor.ruler_mode.set('Beats')
            editor.draw()
            if not editor.canvas.find_withtag('ruler') or not editor.canvas.find_withtag('playhead'):
                raise RuntimeError('Arrangement ruler or playhead did not render')
            editor.set_lane_control(editor.selected_track_id(), color='#ee2222')
            header = editor.canvas.find_withtag('track-0')[0]
            if editor.canvas.itemcget(header, 'fill') != '#ee2222':
                raise RuntimeError('Track color did not fill the header')
            # Process pending Windows geometry and theme events before sampling the viewport.
            root.update()
            canvas = editor.canvas

            def timeline_position():
                return canvas.winfo_x(), canvas.canvasx(0), canvas.canvasy(0), canvas.winfo_manager()

            timeline = timeline_position()
            overlay = editor.mixer_overlay
            for opened in (True, False):
                finished = tk.BooleanVar(root)
                overlay.arrow.invoke()
                root.after(330, lambda: finished.set(True))
                root.wait_variable(finished)
                if overlay.fraction != float(opened) or (overlay.cover.winfo_manager() == 'place') != opened:
                    raise RuntimeError('Mixer overlay did not complete its animation')
                # Fractions returned by yview depend on window height. The origin is
                # the scroll position and remains meaningful across native resize events.
                current = timeline_position()
                if current != timeline:
                    raise RuntimeError(f'Mixer overlay changed the timeline origin from {timeline} to {current}')
            editor.add_typed('MIDI')
            midi = editor.selected_track_id()
            if editor.state['tracks'][-1]['type'] != 'midi' or len(editor.lane_widgets) != 4:
                raise RuntimeError('Track controls or MIDI track creation did not load')
            editor.remove_track(midi)
            if len(editor.state['tracks']) != 1:
                raise RuntimeError('Track removal failed')
            editor.back()
            if len(editor.state['tracks']) != 2:
                raise RuntimeError('Track removal was not reversible')
            editor.next()
            editor.open_mix(0)
            root.update_idletasks()
            if not editor.mix_window.mix_list.get_children():
                raise RuntimeError('Mixer workspace did not load')
            editor.remove_track(editor.selected_track_id())
            if editor.mix_window.mix_list.get_children() or editor.lane_widgets:
                raise RuntimeError('Empty arrangement did not clear track controls')
            editor.back()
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
            editor.open_audio(0)
            editor.devices = {'input': [('ASIO', 'Model Mixer ASIO')],
                              'output': [('Windows Audio', 'Display (NVIDIA High Definition Audio)')]}
            editor.set_devices()
            editor.route_pickers['input'].device.current(1)
            editor.route_pickers['input'].rate.set(44100)
            editor.route_pickers['input'].buffer.set(64)
            editor.route_pickers['output'].device.current(1)
            editor.apply_audio()
            restored = audio_preferences(json.loads(editor.audio_preferences.read_text(encoding='utf-8')))
            if (restored['input'] != ('ASIO', 'Model Mixer ASIO', 64, 44100)
                    or restored['output'] != ('Windows Audio', 'Display (NVIDIA High Definition Audio)', 256, 48000)):
                raise RuntimeError('Independent input and output did not persist')
            editor.input_config = editor.output_config = None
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
            key, clip = attach(editor.store, editor.key, take, editor.labels[editor.track.get()], 0)
            editor.open_key(key)
            region = editor.canvas.find_withtag(f'clip_{clip}')[0]
            if editor.canvas.itemcget(region, 'fill') != '#ee2222':
                raise RuntimeError('Audio region did not match the track fill')
            with Prepared(editor.store, key, editor.transport_library) as session:
                session.command('play')
                if session.process(2) != (True, [.25, -.5], [.25, -.5]):
                    raise RuntimeError('Bundled bridge failed recovered take playback')
            dock = editor.creative_dock
            dock.toggle()
            root.update()
            if clip not in dock.rows:
                raise RuntimeError('Creative Dock did not expose the current audio region')
            library = dock.sections['Library']
            compare = dock.sections['Compare']
            compare[0].invoke()
            if library[2].winfo_manager() != 'pack' or compare[2].winfo_manager() != 'pack':
                raise RuntimeError('Creative Dock cannot expand tools independently')
            library[0].invoke()
            if library[2].winfo_manager() or compare[2].winfo_manager() != 'pack':
                raise RuntimeError('Closing Library changed the Compare section')
            library[0].invoke()
            dock.context.set('Playground')
            dock.change_context()
            dock.toggle_step(1, 1)
            editor.add_typed('MIDI')
            dock.transfer_steps()
            transferred = editor.state['midi_clips'][0]
            if (dock.context.get() != 'Project' or editor.state['tracks'][-1]['type'] != 'midi'
                    or transferred.get('origin', {}).get('steps') != [[1, 1]]):
                raise RuntimeError('Playground transfer did not create a focused MIDI region')
            editor.add_typed('Audio')
            key = editor.key
            source = next(identity for identity, (_, _, spec, device) in dock.rows.items()
                          if spec is not None and device['type'] == 'high_shelf')
            dock.assets.selection_set(source)
            root.update()
            dock.stage_selected_eq()
            dock.compare_mode.set('B')
            dock.change_comparison()
            if editor.eq_audition is not dock.candidate:
                raise RuntimeError('Compare did not arm the staged EQ')
            dock.remember('clipboard')
            dock.context.set('Playground')
            dock.change_context()
            if dock.rows or any(not button.instate(['disabled']) for button in dock.capture_actions):
                raise RuntimeError('Playground exposed Project recording or items')
            dock.sections['Sequencer'][0].invoke()
            root.update()
            if dock.viewport.yview()[1] >= 1.0:
                raise RuntimeError('Expanded dock sections did not create a scrolling area')
            expected_sections = {'Library', 'Compare', 'Sequencer'}
            for detached in (True, False):
                dock.detach()
                root.update()
                visible = {name for name, (_, _, body, _) in dock.sections.items()
                           if body.winfo_manager() == 'pack'}
                if ((dock.window is not None) != detached or visible != expected_sections
                        or dock.context.get() != 'Playground' or dock.compare_mode.get() != 'A'
                        or (1, 1) not in dock.steps):
                    raise RuntimeError('Moving the dock lost its expanded sections or context')
            if editor.eq_audition is not None:
                raise RuntimeError('Playground did not return the mix to A')
            dock.context.set('Project')
            dock.change_context()
            dock.save_eq()
            alternative = dock.saved_alternative[1]
            dock.open_saved_eq()
            if editor.key != alternative or ws.reopen(editor.store, alternative)['parent'] != key:
                raise RuntimeError('Saved EQ alternative could not reopen')
            editor.open_key(key)
            dock.close()
            if editor.key != key or dock.window is not None:
                raise RuntimeError('Dock changed the saved arrangement or did not close')
            expected_frames = max(2, transferred['position'] + transferred['length'])
            editor.capture_internal_mix()
            deadline = time.monotonic() + 10
            while editor.job is not None and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            if editor.job is not None:
                raise RuntimeError('Internal arrangement mix capture did not finish')
            captured = next(track for track in editor.state['tracks'] if track['name'] == 'Internal Mix 1')
            captured_clip = next(item for item in ws.validate(editor.store, editor.state)['clips']
                                 if editor.state['membership'][item['id']] == captured['id'])
            provenance = captured_clip.get('internal_capture', {})
            if (not captured['mute'] or provenance.get('workspace') != key
                    or provenance.get('frames') != expected_frames):
                raise RuntimeError('Internal arrangement mix capture lost its provenance')
            editor.open_key(key)
            editor.open_commands()
            if not editor.command_window.winfo_exists():
                raise RuntimeError('Command search did not open')
            editor.command_window.destroy()
            wav = Path(directory) / 'test.wav'
            if editor.export_snapshot(key, wav)['frames'] != expected_frames:
                raise RuntimeError('Bundled audio graph failed export')
            editor.close()
        Path(sys.argv[2]).write_text('ok', encoding='utf-8')
    else:
        local = Path(os.environ.get('LOCALAPPDATA', Path.home()))
        WindowsEditor(root, ar.Store(local / 'MusicProject' / 'sessions'), assets)
        root.mainloop()
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        if len(sys.argv) == 3 and sys.argv[1] == '--smoke-test':
            import traceback
            result = Path(sys.argv[2])
            if not result.exists():
                result.write_text(traceback.format_exc(), encoding='utf-8')
            raise SystemExit(1) from None
        raise
