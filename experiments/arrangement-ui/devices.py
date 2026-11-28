"""Versioned device instances and the initial offline processing contract."""
from dataclasses import dataclass
import math
from uuid import uuid4


@dataclass(frozen=True)
class DeviceSpec:
    name: str
    parameter: str
    label: str
    low: float
    high: float
    default: float
    unit: str = 'dB'
    family: str = 'Built-in'


CATALOG = {
    'gain': DeviceSpec('Gain', 'gain_db', 'Gain', -18, 12, 0),
    'high_shelf': DeviceSpec('High-shelf EQ', 'shelf_db', 'High shelf', -12, 12, 0),
    'compressor': DeviceSpec('Compressor', 'threshold_db', 'Threshold', -36, 0, 0),
}


# Versioned control definitions for future audio and instrument implementations.
# KeyLab encoders address instrument parameters; KeyLab does not process audio.
MODEL_12 = 'Model 12'
MININOVA = 'MiniNova'
KEYLAB = 'KeyLab / instrument'
CATALOG.update({
    'model12_gain': DeviceSpec('Input gain', 'gain_db', 'Gain', -18, 12, 0, 'dB', MODEL_12),
    'model12_compressor': DeviceSpec('Channel compressor', 'threshold_db', 'Threshold',
                                    -36, 0, 0, 'dB', MODEL_12),
    'model12_high_eq': DeviceSpec('High-shelf EQ', 'shelf_db', 'High shelf', -12, 12, 0, 'dB', MODEL_12),
    'model12_low_cut': DeviceSpec('Low-cut filter', 'cutoff_hz', 'Cutoff', 20, 400, 100, 'Hz', MODEL_12),
    'model12_low_eq': DeviceSpec('Low-shelf EQ', 'gain_db', 'Low shelf', -15, 15, 0, 'dB', MODEL_12),
    'model12_mid_eq': DeviceSpec('Mid EQ', 'gain_db', 'Mid gain', -15, 15, 0, 'dB', MODEL_12),
    'model12_mid_frequency': DeviceSpec('Mid EQ frequency', 'frequency_hz', 'Mid frequency',
                                     100, 8000, 1000, 'Hz', MODEL_12),
    'model12_aux_send': DeviceSpec('Aux and FX send', 'level', 'Send level', 0, 100, 0, '%', MODEL_12),
    'model12_reverb': DeviceSpec('Reverb', 'mix', 'Wet mix', 0, 100, 0, '%', MODEL_12),
    'model12_delay': DeviceSpec('Delay 1', 'time_ms', 'Delay time', 1, 2000, 250, 'ms', MODEL_12),
    'model12_delay_2': DeviceSpec('Delay 2', 'time_ms', 'Delay time', 1, 2000, 250, 'ms', MODEL_12),
    'model12_chorus': DeviceSpec('Chorus', 'depth', 'Depth', 0, 100, 0, '%', MODEL_12),
    'model12_flanger': DeviceSpec('Flanger', 'depth', 'Depth', 0, 100, 0, '%', MODEL_12),
    'model12_ping_pong': DeviceSpec('Ping-pong delay', 'time_ms', 'Delay time', 1, 2000, 250, 'ms', MODEL_12),
    'mininova_cutoff': DeviceSpec('Filter cutoff', 'cutoff_hz', 'Cutoff', 20, 20000, 1500, 'Hz', MININOVA),
    'mininova_tracking': DeviceSpec('Filter tracking', 'tracking', 'Key tracking', 0, 100, 0, '%', MININOVA),
    'mininova_type': DeviceSpec('Filter type', 'mode', 'Mode index', 0, 3, 0, '', MININOVA),
    'mininova_resonance': DeviceSpec('Filter resonance', 'resonance', 'Resonance', 0, 100, 0, '%', MININOVA),
    'mininova_drive': DeviceSpec('Filter drive', 'drive_db', 'Drive', 0, 24, 0, 'dB', MININOVA),
    'mininova_tweak': DeviceSpec('Patch tweak', 'amount', 'Amount', 0, 100, 0, '%', MININOVA),
    'mininova_fx': DeviceSpec('FX level', 'mix', 'Wet mix', 0, 100, 0, '%', MININOVA),
    'mininova_filter_amount': DeviceSpec('Filter envelope amount', 'amount', 'Amount', -100, 100, 0, '%', MININOVA),
    'keylab_lfo_amount': DeviceSpec('LFO amount', 'amount', 'Amount', 0, 100, 0, '%', KEYLAB),
    'keylab_patch_parameter': DeviceSpec('Patch parameter', 'amount', 'Amount', 0, 100, 0, '%', KEYLAB),
    'keylab_lfo': DeviceSpec('LFO rate', 'rate_hz', 'Rate', .05, 40, 1, 'Hz', KEYLAB),
    'keylab_pan': DeviceSpec('Pan', 'pan', 'Pan', -100, 100, 0, '%', KEYLAB),
    'keylab_volume': DeviceSpec('Instrument volume', 'level', 'Level', 0, 100, 100, '%', KEYLAB),
})

for key, name in (
    ('hall_1', 'Hall 1'), ('hall_2', 'Hall 2'), ('room_1', 'Room 1'), ('room_2', 'Room 2'),
    ('plate', 'Plate'), ('studio', 'Studio'), ('live', 'Live'),
    ('delay_hall_1', 'Delay + Hall 1'), ('delay_hall_2', 'Delay + Hall 2'),
    ('chorus_hall_1', 'Chorus + Hall 1'), ('chorus_hall_2', 'Chorus + Hall 2'),
):
    CATALOG[f'model12_{key}'] = DeviceSpec(name, 'mix', 'Wet mix', 0, 100, 0, '%', MODEL_12)

for oscillator in (1, 2):
    CATALOG[f'mininova_osc{oscillator}_sync'] = DeviceSpec(
        f'Osc {oscillator} virtual sync', 'amount', 'Sync', 0, 100, 0, '%', MININOVA)
    CATALOG[f'mininova_osc{oscillator}_density'] = DeviceSpec(
        f'Osc {oscillator} density', 'density', 'Density', 0, 100, 0, '%', MININOVA)

for family, prefix, envelope, parameters in (
    (MININOVA, 'mininova_filter', 'Filter', ('Attack', 'Decay', 'Sustain')),
    (MININOVA, 'mininova_amp', 'Amp', ('Attack', 'Decay', 'Sustain', 'Release')),
    (KEYLAB, 'keylab_envelope', 'Instrument', ('Attack', 'Decay', 'Sustain', 'Release')),
):
    for label in parameters:
        key = label.lower()
        spec = (DeviceSpec(f'{envelope} sustain', key, label, 0, 100, 80, '%', family)
                if label == 'Sustain' else
                DeviceSpec(f'{envelope} {key}', key + '_ms', label, 0, 10000, 100, 'ms', family))
        CATALOG[f'{prefix}_{key}'] = spec
CATALOG.update({
    'keylab_cutoff': DeviceSpec('Filter cutoff', 'cutoff_hz', 'Cutoff', 20, 20000, 1500, 'Hz', KEYLAB),
    'keylab_resonance': DeviceSpec('Filter resonance', 'resonance', 'Resonance', 0, 100, 0, '%', KEYLAB),
})
FAMILIES = tuple(dict.fromkeys(spec.family for spec in CATALOG.values()))


def create(kind):
    spec = CATALOG.get(kind)
    if spec is None:
        raise ValueError('Unknown device type')
    return {'id': uuid4().hex, 'type': kind, 'version': 1, 'bypassed': False,
            'parameters': {spec.parameter: spec.default}}


def validate_chain(chain):
    if not isinstance(chain, list) or len(chain) > 16:
        raise ValueError('A track can contain up to 16 devices')
    ids = set()
    for device in chain:
        identity = device.get('id')
        if not isinstance(identity, str) or len(identity) != 32 or any(c not in '0123456789abcdef' for c in identity) or identity in ids:
            raise ValueError('Invalid or duplicate device ID')
        ids.add(identity)
        spec = CATALOG.get(device.get('type'))
        if not spec or type(device.get('version')) is not int or device['version'] != 1:
            raise ValueError('Unsupported device type or state version')
        if type(device.get('bypassed')) is not bool:
            raise ValueError('Invalid device bypass')
        parameters = device.get('parameters')
        if not isinstance(parameters, dict) or set(parameters) != {spec.parameter}:
            raise ValueError('Invalid device parameters')
        value = parameters[spec.parameter]
        if type(value) not in (int, float) or not math.isfinite(value) or not spec.low <= value <= spec.high:
            raise ValueError(f'{spec.label} must be between {spec.low} and {spec.high} {spec.unit}'.rstrip())
    return ids


def edit_chain(chain, operation, device_id=None, **fields):
    if operation == 'add':
        chain.append(create(fields['kind']))
    else:
        index = next((i for i, device in enumerate(chain) if device['id'] == device_id), None)
        if index is None:
            raise ValueError('Select a device in this track')
        device = chain[index]
        if operation == 'remove':
            del chain[index]
        elif operation == 'update':
            device['parameters'] = fields['parameters']
            device['bypassed'] = fields['bypassed']
        elif operation == 'move':
            position = fields['index']
            if type(position) is not int or not 0 <= position < len(chain):
                raise ValueError('Invalid device position')
            chain.insert(position, chain.pop(index))
        else:
            raise ValueError('Unknown device operation')
    validate_chain(chain)


def gain_stage(samples, db):
    multiplier = 10 ** (db / 20)
    return (sample * multiplier for sample in samples)


def shelf_stage(samples, db):
    multiplier = 10 ** (db / 20)
    low = 0.0
    for sample in samples:
        low += .09 * (sample - low)
        yield low + (sample - low) * multiplier


def compressor_stage(samples, db):
    threshold = 10 ** (db / 20)
    envelope = 0.0
    for sample in samples:
        level = abs(sample)
        coefficient = .08 if level > envelope else .002
        envelope += coefficient * (level - envelope)
        yield sample * (threshold / envelope) ** .75 if envelope > threshold else sample


STAGES = {'gain': gain_stage, 'high_shelf': shelf_stage, 'compressor': compressor_stage,
          'model12_gain': gain_stage, 'model12_high_eq': shelf_stage, 'model12_compressor': compressor_stage}


def process_chain(samples, chain):
    validate_chain(chain)
    output = samples
    for device in chain:
        stage = STAGES.get(device['type'])
        if stage and not device['bypassed']:
            spec = CATALOG[device['type']]
            output = stage(output, device['parameters'][spec.parameter])
    return list(output)
