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


CATALOG = {
    'gain': DeviceSpec('Gain', 'gain_db', 'Gain', -18, 12, 0),
    'high_shelf': DeviceSpec('High-shelf EQ', 'shelf_db', 'High shelf', -12, 12, 0),
    'compressor': DeviceSpec('Compressor', 'threshold_db', 'Threshold', -36, 0, 0),
}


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
            raise ValueError(f'{spec.label} must be between {spec.low} and {spec.high} dB')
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


STAGES = {'gain': gain_stage, 'high_shelf': shelf_stage, 'compressor': compressor_stage}


def process_chain(samples, chain):
    validate_chain(chain)
    output = samples
    for device in chain:
        if not device['bypassed']:
            spec = CATALOG[device['type']]
            output = STAGES[device['type']](output, device['parameters'][spec.parameter])
    return list(output)
