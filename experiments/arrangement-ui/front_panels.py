"""Original device outlines and approximate control positions."""
from dataclasses import dataclass

from panel_layouts import STRIPS


@dataclass(frozen=True)
class FrontPanel:
    width: int
    height: int
    areas: tuple
    controls: dict


def positions():
    controls = {}

    def line(x, y, step, *names):
        for index, name in enumerate(names):
            controls[name] = x + index * step, y, name

    def put(name, x, y, label):
        controls[name] = x, y, label

    return controls, line, put


def mixer():
    controls, line, put = positions()
    for index, strip in enumerate(STRIPS):
        x = 67 + index * 78
        for name, label, y in (
            ('Gain', 'GAIN', 88), ('Low cut', 'LOW CUT', 137), ('Mode', 'MODE', 181),
            ('Compressor', 'COMP', 231), ('EQ high', 'HIGH', 288), ('EQ mid frequency', 'MID FREQ', 337),
            ('EQ mid level', 'MID LEVEL', 386), ('EQ low', 'LOW', 435), ('Aux 1', 'AUX 1', 492),
            ('Aux 2 / FX', 'AUX 2 / FX', 546), ('Pan / balance', 'PAN / BAL', 594),
            ('REC', 'REC', 643), ('Mute', 'MUTE', 685), ('Main assign', 'MAIN', 798),
            ('Sub assign', 'SUB', 839), ('Solo', 'SOLO', 880),
        ):
            put(f'{name} {strip}', x - 17 if name == 'Low cut' and index < 2 else x, y, label)
        if index < 2:
            put(f'INST {strip}', x + 20, 137, 'INST')
        put(strip, x, 740, 'FADER')

    line(700, 88, 80, 'Master EQ high', 'Master EQ mid frequency')
    line(700, 141, 80, 'Master EQ low', 'Master EQ mid level')
    line(700, 194, 80, 'EQ Aux 1/2 / Main', 'EQ in / bypass')
    put('EQ 3-band / M-EQ', 863, 88, 'EQ TYPE')
    put('Phantom power', 974, 88, '+48V')
    line(700, 315, 75, 'F1', 'F2', 'F3', 'F4')
    put('Multi Jog', 702, 366, 'JOG')
    put('Multi Jog press', 702, 413, 'JOG PRESS')
    put('Menu', 779, 366, 'MENU')
    line(860, 366, 85, 'Rewind', 'Fast-forward')
    line(779, 413, 85, 'Stop', 'Play / Pause', 'Record')
    line(699, 487, 76, 'Aux 1 master', 'Aux 1 mute', 'Aux 1 AFL')
    line(699, 536, 76, 'Aux 2 master', 'Aux 2 mute', 'Aux 2 AFL')
    line(699, 585, 76, 'PFL/AFL master', 'Phones 1 level', 'Phones 2 level')
    line(775, 630, 76, 'Phones 1 source', 'Phones 2 source')
    put('Bluetooth pairing', 933, 487, 'BT PAIR')
    put('Bluetooth assign', 1010, 487, 'BT ASSIGN')
    put('SD Main Mix Return', 971, 536, 'SD RETURN')
    put('Click tap', 933, 585, 'CLICK TAP')
    put('Click start / stop', 1010, 585, 'CLICK ON/OFF')
    put('Post Rec', 971, 630, 'POST REC')
    put('FX to Aux 1', 678, 686, 'FX → AUX')
    put('FX select', 678, 741, 'FX SELECT')
    for index, name in enumerate(('FX', 'SUB', 'MAIN')):
        x = 776 + 104 * index
        put(name, x, 742, 'FADER')
        put(('FX mute' if name == 'FX' else f'{name.title()} mute'), x, 686, 'MUTE')
    for name, y in [('FX Aux 1', 794), ('FX Main', 831), ('FX Sub', 866), ('FX AFL', 900)]:
        put(name, 776, y, name.removeprefix('FX '))
    put('Sub Main', 880, 794, 'MAIN')
    for name, label in (
        ('Master EQ high', 'HIGH'), ('Master EQ mid frequency', 'MID FREQ'),
        ('Master EQ low', 'LOW'), ('Master EQ mid level', 'MID LEVEL'),
    ):
        x, y, _ = controls[name]
        put(name, x, y, label)
    areas = [
        *((30 + 78 * i, 38, 103 + 78 * i, 919, label) for i, label in enumerate(STRIPS)),
        (660, 38, 1055, 215, 'Master EQ and power'),
        (660, 224, 1055, 446, 'Display and transport'),
        (660, 453, 1055, 650, 'Aux, monitors and click'),
        (660, 657, 1055, 919, 'FX, SUB and MAIN'),
    ]
    return FrontPanel(1082, 942, tuple(areas), controls)


def mininova():
    controls, line, put = positions()
    put('Master volume', 73, 81, 'VOLUME')
    put('Arp tempo', 55, 145, 'TEMPO')
    put('Arp On', 124, 128, 'ARP ON')
    put('Latch', 124, 164, 'LATCH')
    line(53, 209, 70, 'Octave −', 'Octave +')
    line(53, 276, 70, 'Pitch wheel', 'Mod wheel')
    line(223, 131, 85, 'Page left', 'Page right')
    line(206, 179, 60, 'Menu / Back', 'OK', 'Save')
    put('Sort', 375, 62, 'SORT')
    put('Data', 375, 113, 'DATA')
    put('Type / Genre', 456, 63, 'TYPE / GENRE')
    line(387, 179, 66, 'Patch left', 'Patch right')
    put('Filter', 543, 99, 'FILTER')
    line(656, 189, 83, 'Tweak 1', 'Tweak 2', 'Tweak 3', 'Tweak 4')
    put('Perform Row', 1002, 114, 'PERFORM ROW')
    put('Favorite', 525, 263, 'FAVORITE')
    put('Animate / Arpeggiate', 525, 305, 'ANIMATE / ARP')
    put('Hold', 798, 235, 'HOLD')
    line(604, 287, 58, *(f'Pad {index}' for index in range(1, 9)))
    areas = ((24, 35, 157, 302, 'Output, arp and wheels'), (173, 35, 492, 302, 'Select / edit'),
             (506, 35, 1054, 218, 'Perform'), (506, 222, 1054, 335, 'Pads'))
    return FrontPanel(1080, 351, areas, controls)


def keylab():
    controls, line, put = positions()
    line(53, 111, 58, 'Chord', 'Transpose')
    line(53, 160, 58, 'Octave −', 'Octave +')
    line(53, 237, 58, 'Pitch wheel', 'Mod wheel')
    line(186, 127, 58, 'Map Select', 'MIDI Ch')
    line(171, 177, 57, 'Pad 1', 'Pad 2', 'Pad 3', 'Pad 4')
    line(171, 226, 57, 'Pad 5', 'Pad 6', 'Pad 7', 'Pad 8')
    line(387, 77, 58, 'Save', 'In')
    line(387, 116, 58, 'Punch', 'Metro')
    line(386, 164, 57, 'Loop', 'Rewind', 'Fast-forward')
    line(386, 213, 57, 'Stop', 'Play / Pause', 'Record')
    line(564, 97, 102, 'Cat / Char', 'Preset')
    put('Browse encoder', 614, 142, 'BROWSE')
    put('Browse press', 614, 187, 'BROWSE PRESS')
    line(555, 230, 115, 'Previous', 'Next')
    for name, y in [('Part 1 / Next', 87), ('Part 2 / Prev', 139), ('Live / Bank', 191)]:
        put(name, 736, y, name)
    for i in range(9):
        x = 808 + i * 49
        put(f'Encoder {i+1}', x, 100, f'E{i+1}')
        put(str(i+1), x, 205, f'F{i+1}')
    areas = ((22, 36, 139, 270, 'Performance'), (145, 36, 365, 270, 'Pads'),
             (372, 36, 520, 270, 'DAW transport'), (528, 36, 692, 270, 'Preset browser'),
             (700, 36, 767, 270, 'Part / bank'), (775, 36, 1229, 270, 'Encoders and faders'))
    return FrontPanel(1252, 294, areas, controls)


PANELS = {'Tascam Model 12': mixer(), 'Novation MiniNova': mininova(), 'Arturia KeyLab 49': keylab()}
