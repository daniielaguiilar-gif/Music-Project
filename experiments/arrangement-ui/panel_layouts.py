"""Interactive schematics for the three supplied front panels."""
STRIPS = ('1', '2', '3', '4', '5', '6', '7/8', '9/10')
TRANSPORT = ('Play', 'Play / Pause', 'Pause', 'Stop', 'Rewind', 'Fast-forward', 'Record', 'Return to start')
MCU = {91: 'Rewind', 92: 'Fast-forward', 93: 'Stop', 94: 'Play / Pause', 95: 'Record'}


def row(title, kind, *names, local=False):
    return title, tuple((name, kind, local) for name in names)


def strips(name, kind, *, local=False, channels=STRIPS):
    return row(name, kind, *(f'{name} {channel}' for channel in channels), local=local)


def numbered(prefix, length):
    return tuple(f'{prefix}{n}' for n in range(1, length + 1))


def keys(length):
    names = numbered('Key ', length)
    return tuple(row('Keys', 'Button', *names[i:i+12]) for i in range(0, length, 12))


LAYOUTS = {
    'Tascam Model 12': (
        row('Recorder / DAW', 'Button', 'F1', 'F2', 'F3', 'F4', 'Menu', 'Rewind', 'Fast-forward', 'Stop', 'Play / Pause', 'Record', 'Multi Jog press'),
        strips('Gain', 'Knob', local=True), strips('Low cut', 'Switch', local=True),
        strips('INST', 'Switch', local=True, channels=('1', '2')),
        strips('Mode', 'Switch', local=True), strips('Compressor', 'Knob', local=True),
        *(strips(name, 'Knob', local=True) for name in ('EQ high', 'EQ mid frequency', 'EQ mid level', 'EQ low', 'Aux 1', 'Aux 2 / FX')),
        strips('Pan / balance', 'Knob'), strips('REC', 'Button'), strips('Mute', 'Button'),
        strips('Main assign', 'Switch', local=True), strips('Sub assign', 'Switch', local=True), strips('Solo', 'Button'),
        row('Channel faders', 'Fader', *STRIPS, 'FX', 'SUB', 'MAIN'),
        row('Locate', 'Knob', 'Multi Jog'),
        row('Master EQ', 'Knob', 'Master EQ high', 'Master EQ mid frequency', 'Master EQ mid level', 'Master EQ low', local=True),
        row('Master EQ switches', 'Switch', 'EQ 3-band / M-EQ', 'EQ Aux 1/2 / Main', 'EQ in / bypass', local=True),
        row('Monitor and FX', 'Knob', 'Aux 1 master', 'Aux 2 master', 'PFL/AFL master', 'Phones 1 level', 'Phones 2 level', 'FX to Aux 1', local=True),
        row('Monitor routing', 'Switch', 'Aux 1 mute', 'Aux 1 AFL', 'Aux 2 mute', 'Aux 2 AFL', 'Phones 1 source', 'Phones 2 source', 'Main mute', local=True),
        row('FX and sub routing', 'Switch', 'FX mute', 'FX Aux 1', 'FX Main', 'FX Sub', 'FX AFL', 'Sub mute', 'Sub Main', local=True),
        row('Mixer controls', 'Button', 'FX select', 'Bluetooth pairing', 'Bluetooth assign', 'Click tap', 'Click start / stop', 'Post Rec', 'SD Main Mix Return', 'Phantom power', local=True),
    ),
    'Novation MiniNova': (
        row('Performance', 'Knob', 'Tweak 1', 'Tweak 2', 'Tweak 3', 'Tweak 4', 'Filter', 'Mod wheel', 'Pitch wheel', 'Arp tempo', 'Data', 'Type / Genre'),
        row('Output', 'Knob', 'Master volume', local=True),
        row('Selectors', 'Switch', 'Sort', 'Perform Row', 'Animate / Arpeggiate'),
        row('Pads', 'Button', *numbered('Pad ', 8)),
        row('Performance buttons', 'Button', 'Arp On', 'Latch', 'Hold', 'Favorite', 'Octave −', 'Octave +'),
        row('Patch and menu', 'Button', 'Page left', 'Page right', 'Menu / Back', 'OK', 'Save', 'Patch left', 'Patch right'),
        *keys(37),
    ),
    'Arturia KeyLab 49': (
        row('DAW Command Center', 'Button', 'Save', 'In', 'Punch', 'Metro', 'Loop', 'Rewind', 'Fast-forward', 'Stop', 'Play / Pause', 'Record'),
        row('Encoders', 'Knob', *numbered('Encoder ', 9)),
        row('Faders', 'Fader', *numbered('', 9)),
        row('Pads', 'Button', *numbered('Pad ', 8)),
        row('Preset and part', 'Button', 'Map Select', 'MIDI Ch', 'Cat / Char', 'Preset', 'Previous', 'Next', 'Part 1 / Next', 'Part 2 / Prev', 'Live / Bank'),
        row('Navigation wheels', 'Knob', 'Browse encoder', 'Pitch wheel', 'Mod wheel'),
        row('Performance buttons', 'Button', 'Browse press', 'Chord', 'Transpose', 'Octave −', 'Octave +'),
        *keys(49),
    ),
}
