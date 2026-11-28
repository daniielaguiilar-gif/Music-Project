"""Small, portable step-pattern source used by the Playground transfer action."""

from midi_regions import length_in_frames

STEPS_PER_BAR = 16
ROWS = (
    ('Sample', (36,)),
    ('Notes', (60,)),
    ('Chord', (60, 64, 67)),
)
TICKS_PER_QUARTER = 480
TICKS_PER_STEP = TICKS_PER_QUARTER // 4
NOTE_LENGTH = TICKS_PER_STEP * 3 // 4


def normalized_steps(steps):
    """Return a stable, validated pattern without changing the editable draft."""
    result = set()
    for step in steps:
        if not isinstance(step, tuple) or len(step) != 2:
            raise ValueError('A step must identify a row and a column')
        row, column = step
        if type(row) is not int or type(column) is not int:
            raise ValueError('A step position must use whole numbers')
        if not 1 <= row <= len(ROWS) or not 1 <= column <= STEPS_PER_BAR:
            raise ValueError('A step is outside the 16-step pattern')
        result.add((row, column))
    return tuple(sorted(result, key=lambda step: (step[1], step[0])))


def pattern_origin(steps, bpm):
    if type(bpm) is not int or not 30 <= bpm <= 300:
        raise ValueError('Tempo must be between 30 and 300 BPM')
    return {
        'kind': 'playground-step-sketch',
        'tempo': bpm,
        'steps': [list(step) for step in normalized_steps(steps)],
    }


def _variable(value):
    if type(value) is not int or value < 0:
        raise ValueError('MIDI delta values must be non-negative whole numbers')
    output = [value & 127]
    value >>= 7
    while value:
        output.append(128 | (value & 127))
        value >>= 7
    return bytes(reversed(output))


def midi_data(steps, bpm):
    """Build a self-contained format-0 MIDI source for the editable draft."""
    origin = pattern_origin(steps, bpm)
    events = [(0, 0, b'\xff\x51\x03' + round(60_000_000 / bpm).to_bytes(3, 'big'))]
    for row, column in origin['steps']:
        tick = (column - 1) * TICKS_PER_STEP
        for note in ROWS[row - 1][1]:
            events.append((tick, 1, bytes((0x90, note, 96))))
            events.append((tick + NOTE_LENGTH, 0, bytes((0x80, note, 0))))
    end_tick = STEPS_PER_BAR * TICKS_PER_STEP
    events.append((end_tick, 2, b'\xff\x2f\x00'))
    track = bytearray()
    previous = 0
    for tick, _, event in sorted(events):
        track.extend(_variable(tick - previous))
        track.extend(event)
        previous = tick
    header = b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big')
    header += (1).to_bytes(2, 'big') + TICKS_PER_QUARTER.to_bytes(2, 'big')
    source = header + b'MTrk' + len(track).to_bytes(4, 'big') + bytes(track)
    # Exercise the same reader used by imported MIDI before returning a source.
    length_in_frames(source, 48000)
    return source
