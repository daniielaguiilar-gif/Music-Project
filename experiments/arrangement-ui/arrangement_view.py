"""Arrangement timeline drawing and its reversible display conversions."""
import math
import tkinter as tk
from tkinter import ttk

from workspace import ar, TRACK_COLORS

RAIL = 28
CHANNEL = 274
HEADER = CHANNEL + RAIL
RULER = 32
LANE = 88


def rgb(color):
    return tuple(int(color[i:i+2], 16) for i in (1, 3, 5))


def foreground(color):
    def linear(channel):
        value = channel / 255
        return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4

    luminance = sum(linear(channel) * weight
                    for channel, weight in zip(rgb(color), (.2126, .7152, .0722)))
    return '#000000' if luminance >= .179 else '#ffffff'


def lane_tint(color):
    return '#%02x%02x%02x' % tuple(
        round(base * .86 + accent * .14)
        for base, accent in zip(rgb('#202a35'), rgb(color)))


def track_color(track, index):
    return track.get('color', TRACK_COLORS[index % len(TRACK_COLORS)])


def clock_text(frame):
    minutes, seconds = divmod(max(0, frame) / ar.RATE, 60)
    return f'{int(minutes):02d}:{seconds:05.2f}'


def ruler_ticks(end, width, mode, bpm, beat_grid='Beats'):
    musical = mode == 'Beats'
    unit = ar.RATE * 60 / bpm if musical else ar.RATE
    requested = {'Bars': 4, 'Beats': 1, 'Half beats': .5, 'Quarter beats': .25}.get(beat_grid, 1)
    options = (requested,) if musical else (.5, 1, 2, 5, 10, 15, 30)
    spacing = next((step for step in options if step * unit * width / end >= 52), options[-1])
    for tick in range(math.ceil(end / (spacing * unit))):
        value = tick * spacing
        frame = value * unit
        whole = musical and value.is_integer()
        label = f'{int(value)//4+1}.{int(value)%4+1}' if whole else (f'{value:g}s' if not musical else '')
        yield frame, label, whole


def nearest_bar(frame, bpm, end):
    bar = ar.RATE * 240 / bpm
    last_bar = math.floor(end / bar)
    return round(bar * min(last_bar, max(0, math.floor(frame / bar + .5))))


def track_controls(editor, track, color):
    identity = track['id']
    row = tk.Frame(editor.canvas, bg=color, padx=4, pady=1)
    for column, (label, field, lo, hi) in enumerate(
            (('Volume', 'volume', 0, 1), ('Pan', 'pan', -1, 1))):
        group = tk.Frame(row, bg=color)
        group.grid(row=0, column=column, padx=3)
        tk.Label(group, text=label, bg=color, fg=foreground(color)).pack(anchor='w')
        scale = ttk.Scale(group, from_=lo, to=hi, length=56, value=track[field])
        scale.pack()
        def save(_event, name=field, control=scale):
            value = round(float(control.get()), 3)
            editor.root.after_idle(lambda: editor.set_lane_control(identity, **{name: value}))
        scale.bind('<ButtonRelease-1>', save)
        scale.bind('<KeyRelease>', save)
    for column, (label, field) in enumerate((('Mute', 'mute'), ('Solo', 'solo')), 2):
        state = tk.BooleanVar(master=row, value=track[field])
        button = ttk.Checkbutton(
            row, text=label, variable=state, style='Toolbutton',
            command=lambda name=field, value=state: editor.set_lane_control(identity, **{name: value.get()}))
        button.grid(row=0, column=column, padx=2, sticky='s')
        button.state(['!alternate'])
        button.track_variable = state
    swatch = tk.Button(row, text='Color', bg=color, activebackground=color, fg=foreground(color), width=4,
                       command=lambda: editor.pick_track_color(identity, color))
    swatch.grid(row=0, column=4, padx=3, sticky='s')
    return row


def draw(editor):
    canvas = editor.canvas
    canvas.delete('all')
    for widget in editor.lane_widgets:
        widget.destroy()
    editor.lane_widgets.clear()
    width = max(450, canvas.winfo_width())
    area = width - HEADER - 12
    tracks = editor.state['tracks']
    audio = editor.arrangement['clips']
    midi = editor.state.get('midi_clips', [])
    editor.content_end = max((clip['position'] + clip['length'] for clip in audio + midi), default=0)
    end = min(ar.LIMIT, max(8 * ar.RATE, editor.playhead, editor.content_end))
    scale = area / end
    editor.timeline_end = end
    editor.timeline_scale = scale
    height = RULER + LANE * len(tracks)
    canvas.create_rectangle(0, 0, width, RULER, fill='#17232f', outline='')
    canvas.create_rectangle(HEADER, 0, width, RULER, fill='#25374a', outline='', tags='ruler')
    canvas.create_text(16, 16, anchor='w', text='TRACKS', fill='#b9cde0')
    membership = editor.state['membership']
    if not tracks:
        canvas.create_text(16, RULER+27, text='Use + to add a track', anchor='w', fill='#dce8f4')
        height += LANE

    for i, track in enumerate(tracks):
        y = RULER + i * LANE
        identity = track['id']
        active = editor.labels.get(editor.track.get()) == identity
        color = track_color(track, i)
        heading = f'track-{i}'
        canvas.create_rectangle(0, y, HEADER, y+LANE-1, fill=color,
                                outline=foreground(color) if active else '', tags=heading)
        canvas.create_text(15, y+17, anchor='w', text=track['name'][:20], fill=foreground(color), tags=heading)
        canvas.create_text(235, y+17, anchor='e', text=track.get('type', 'audio').upper(),
                           fill=foreground(color), tags=heading)
        remove = ttk.Button(canvas, text='×', width=2,
                            command=lambda tid=identity: editor.safe(lambda: editor.remove_track(tid)))
        controls = track_controls(editor, track, color)
        editor.lane_widgets.extend((controls, remove))
        canvas.create_window(247, y+5, anchor='nw', window=remove)
        canvas.create_window(11, y+39, anchor='nw', window=controls)
        canvas.tag_bind(heading, '<Button-1>', lambda _, tid=identity: editor.select_track(tid))
        canvas.create_rectangle(HEADER, y, width, y+LANE-1, fill=lane_tint(color), outline='')

    for frame, label, whole in ruler_ticks(end, area, editor.ruler_mode.get(), editor.state.get('tempo', 120), editor.beat_grid.get()):
        x = HEADER + frame * scale
        canvas.create_line(x, RULER, x, height, fill='#35495e' if whole else '#2c3c4e')
        canvas.create_line(x, 23, x, RULER, fill='#8faac6' if whole else '#516b84', tags='ruler')
        if label:
            canvas.create_text(x+5, 12, anchor='w', text=label, fill='#e1ecf7', tags='ruler')
    canvas.tag_bind('ruler', '<Button-1>', lambda event: editor.safe(lambda: editor.click_ruler(event)))

    rows = {track['id']: i for i, track in enumerate(tracks)}
    for clip in audio + midi:
        identity = clip['id']
        is_audio = identity in membership
        i = rows[membership[identity] if is_audio else clip['track_id']]
        y = RULER + i * LANE
        x = HEADER + clip['position'] * scale
        w = max(4, clip['length'] * scale)
        color = track_color(tracks[i], i)
        tag = 'clip_' + identity
        canvas.create_rectangle(x, y+5, x+w, y+LANE-5, fill=color,
                                outline='#ffe194' if editor.selected == identity else '#9bb4c7', tags=tag)
        if w > 35:
            label = 'Audio' if is_audio else clip['name']
            canvas.create_text(x+5, y+15, anchor='w', text=label[:max(1, int((w-10)/8))],
                               fill=foreground(color), tags=tag)
        if is_audio:
            peaks = editor.peaks(clip, min(96, max(1, int(w))))
            for j, (lo, hi) in enumerate(peaks):
                xx = x+(j+.5)*w/len(peaks)
                canvas.create_line(xx, y+39-hi*17, xx, y+39-lo*17, fill=foreground(color), tags=tag)
        editor.bind_clip(tag, clip, scale)
    canvas.configure(scrollregion=(0, 0, width, height))
    draw_playhead(editor)


def draw_playhead(editor):
    canvas = editor.canvas
    canvas.delete('playhead')
    x = HEADER + editor.playhead * editor.timeline_scale
    canvas.create_line(x, 22, x, RULER+LANE*len(editor.state['tracks']), fill='#ffdc89', tags='playhead')
    canvas.create_polygon(x-5, 21, x+5, 21, x, 28, fill='#ffdc89', tags=('playhead', 'ruler'))
