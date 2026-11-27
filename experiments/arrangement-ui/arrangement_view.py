"""Arrangement timeline drawing and its reversible display conversions."""
import math

from workspace import ar, TRACK_COLORS

HEADER = 164
RULER = 32
LANE = 67


def clock_text(frame):
    minutes, seconds = divmod(max(0, frame) / ar.RATE, 60)
    return f'{int(minutes):02d}:{seconds:05.2f}'


def ruler_ticks(end, width, mode, bpm):
    musical = mode == 'Beats'
    unit = ar.RATE * 60 / bpm if musical else ar.RATE
    options = (1, 2, 4, 8, 16, 32, 64) if musical else (.5, 1, 2, 5, 10, 15, 30)
    spacing = next((step for step in options if step * unit * width / end >= 52), options[-1])
    for tick in range(math.ceil(end / (spacing * unit))):
        value = tick * spacing
        frame = value * unit
        label = f'{int(value)//4+1}.{int(value)%4+1}' if musical else f'{value:g}s'
        yield frame, label


def draw(editor):
    canvas = editor.canvas
    canvas.delete('all')
    width = max(300, canvas.winfo_width())
    area = width - HEADER - 12
    tracks = editor.state['tracks']
    audio = editor.arrangement['clips']
    midi = editor.state.get('midi_clips', [])
    end = min(ar.LIMIT, max(8 * ar.RATE, editor.playhead,
                            *(clip['position'] + clip['length'] for clip in audio + midi)))
    scale = area / end
    editor.timeline_end = end
    editor.timeline_scale = scale
    height = RULER + LANE * len(tracks)
    canvas.create_rectangle(0, 0, width, RULER, fill='#17232f', outline='')
    canvas.create_rectangle(HEADER, 0, width, RULER, fill='#25374a', outline='', tags='ruler')
    canvas.create_text(16, 16, anchor='w', text='TRACKS', fill='#b9cde0')
    membership = editor.state['membership']

    for i, track in enumerate(tracks):
        y = RULER + i * LANE
        identity = track['id']
        active = editor.labels[editor.track.get()] == identity
        color = track.get('color', TRACK_COLORS[i % len(TRACK_COLORS)])
        heading = f'track-{i}'
        canvas.create_rectangle(0, y, HEADER, y+LANE-1, fill='#30475e' if active else '#243447',
                                outline='', tags=heading)
        canvas.create_rectangle(0, y, 5, y+LANE-1, fill=color, outline='', tags=heading)
        canvas.create_text(15, y+21, anchor='w', text=track['name'][:20], fill='#f5f8fc', tags=heading)
        flags = ('  MUTE' if track['mute'] else '') + ('  SOLO' if track['solo'] else '')
        canvas.create_text(15, y+43, anchor='w', text=f'{track["volume"]:.0%}{flags}',
                           fill='#c8d7e7', tags=heading)
        canvas.tag_bind(heading, '<Button-1>', lambda _, tid=identity: editor.select_track(tid))
        canvas.create_rectangle(HEADER, y, width, y+LANE-1, fill=('#202d3b', '#233243')[i % 2], outline='')

    for frame, label in ruler_ticks(end, area, editor.ruler_mode.get(), editor.state.get('tempo', 120)):
        x = HEADER + frame * scale
        canvas.create_line(x, RULER, x, height, fill='#35495e')
        canvas.create_line(x, 23, x, RULER, fill='#8faac6', tags='ruler')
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
        color = tracks[i].get('color', TRACK_COLORS[i % len(TRACK_COLORS)])
        tag = 'clip_' + identity
        canvas.create_rectangle(x, y+5, x+w, y+LANE-5, fill=color,
                                outline='#ffe194' if editor.selected == identity else '#9bb4c7', tags=tag)
        if w > 35:
            label = 'Audio' if is_audio else clip['name']
            canvas.create_text(x+5, y+15, anchor='w', text=label[:max(1, int((w-10)/8))],
                               fill='#ffffff', tags=tag)
        if is_audio:
            peaks = editor.peaks(clip, min(96, max(1, int(w))))
            for j, (lo, hi) in enumerate(peaks):
                xx = x+(j+.5)*w/len(peaks)
                canvas.create_line(xx, y+39-hi*17, xx, y+39-lo*17, fill='#ebf5ff', tags=tag)
        editor.bind_clip(tag, clip, scale)
    canvas.configure(scrollregion=(0, 0, width, height))
    draw_playhead(editor)


def draw_playhead(editor):
    canvas = editor.canvas
    canvas.delete('playhead')
    x = HEADER + editor.playhead * editor.timeline_scale
    canvas.create_line(x, 22, x, RULER+LANE*len(editor.state['tracks']), fill='#ffdc89', tags='playhead')
    canvas.create_polygon(x-5, 21, x+5, 21, x, 28, fill='#ffdc89', tags=('playhead', 'ruler'))
