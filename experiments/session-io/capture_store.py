"""Off-callback take persistence. Accept only the experiment's float WAV layout."""
import json
import math
import struct
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'session-slice'))
from slice import Store, canonical, encode

RATE = 48000


def samples(data):
    if not 56 <= len(data) <= 56 + RATE * 30 * 4:
        raise ValueError('invalid capture size')
    header = struct.unpack('<4sI4s4sIHHIIHH4sII4sI', data[:56])
    size = len(data) - 56
    expected = (b'RIFF', len(data)-8, b'WAVE', b'fmt ', 16, 3, 1, RATE, RATE*4,
                4, 32, b'fact', 4, size//4, b'data', size)
    if header != expected or size % 4:
        raise ValueError('unsupported float WAV')
    result = [x[0] for x in struct.iter_unpack('<f', data[56:])]
    if any(not math.isfinite(x) or abs(x) > 1 for x in result):
        raise ValueError('invalid capture samples')
    return result


def metadata(context, channel, status):
    if not isinstance(context, str) or not context or len(context) > 256:
        raise ValueError('invalid context')
    if type(channel) is not int or not 0 <= channel < 64:
        raise ValueError('invalid channel')
    if status not in ('finished', 'interrupted', 'full'):
        raise ValueError('take not finalized')


def save(store, data, context, channel, status, *, take_id=None):
    metadata(context, channel, status)
    values = samples(data)
    original = store.put('capture-originals', data)
    derivative = store.put('media', encode([v * 32768 for v in values], RATE))
    take = {'schema': 1, 'id': take_id or uuid.uuid4().hex, 'context': context, 'channel': channel,
            'status': status, 'rate': RATE, 'frames': len(values), 'original': original,
            'pcm16': derivative}
    return store.put('takes', canonical(take))


def reopen(store, key):
    take = json.loads(store.get('takes', key))
    metadata(take['context'], take['channel'], take['status'])
    values = samples(store.get('capture-originals', take['original']))
    if take['schema'] != 1 or take['rate'] != RATE or take['frames'] != len(values):
        raise ValueError('take metadata mismatch')
    if store.get('media', take['pcm16']) != encode([v * 32768 for v in values], RATE):
        raise ValueError('derived audio mismatch')
    return take
