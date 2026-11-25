"""Offline experiment: mono PCM16 audio and immutable local snapshots."""
import hashlib
import io
import json
import os
import tempfile
import wave
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(samples, rate=48000):
    import struct
    stream = io.BytesIO()
    with wave.open(stream, 'wb') as w:
        w.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        w.writeframes(b''.join(struct.pack('<h', max(-32768, min(32767, round(x)))) for x in samples))
    return stream.getvalue()


def decode(data):
    import struct
    with wave.open(io.BytesIO(data), 'rb') as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getcomptype() != 'NONE':
            raise ValueError('only mono PCM16 supported')
        rate, frames = w.getframerate(), w.getnframes()
        raw = w.readframes(frames)
        if len(raw) != frames * 2:
            raise ValueError('truncated audio')
    return rate, [v[0] for v in struct.iter_unpack('<h', raw)]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, kind, data):
        key = digest(data)
        folder = self.root / kind
        folder.mkdir(exist_ok=True)
        path = folder / key
        if not path.exists():
            fd, name = tempfile.mkstemp(dir=folder)
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(name, path)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
        if self.get(kind, key) != data:
            raise ValueError('stored bytes mismatch')
        return key

    def get(self, kind, key):
        if len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
            raise ValueError('invalid digest')
        data = (self.root / kind / key).read_bytes()
        if digest(data) != key:
            raise ValueError('digest mismatch')
        return data

    def save(self, state):
        for clip in state['clips']:
            decode(self.get('media', clip['media']))
        return self.put('snapshots', canonical(state))

    def reopen(self, key):
        state = json.loads(self.get('snapshots', key))
        for clip in state['clips']:
            self.get('media', clip['media'])
        return state


def render(store, state, start, count):
    """Offline transport window, one sample rate, summed mono clips."""
    if start < 0 or count < 0:
        raise ValueError('invalid render range')
    out = [0.0] * count
    for clip in state['clips']:
        rate, samples = decode(store.get('media', clip['media']))
        if rate != state['rate']:
            raise ValueError('sample rate mismatch')
        pos, offset, length = clip['position'], clip['offset'], clip['length']
        if min(pos, offset, length) < 0 or offset + length > len(samples):
            raise ValueError('invalid clip range')
        for frame in range(max(start, pos), min(start + count, pos + length)):
            out[frame - start] += samples[offset + frame - pos] * clip['gain']
    return encode(out, state['rate'])


def open_sampler(store, snapshot, clip_id):
    state = store.reopen(snapshot)
    clip = next(c for c in state['clips'] if c['id'] == clip_id)
    return {'type': 'audio-sampler', 'origin': snapshot, 'clip': clip_id,
            'media': clip['media'], 'offset': clip['offset'], 'length': clip['length'], 'gain': 1.0}


def sample(store, instrument):
    if instrument['type'] != 'audio-sampler':
        raise ValueError('incompatible instrument')
    rate, samples = decode(store.get('media', instrument['media']))
    a, n = instrument['offset'], instrument['length']
    if min(a, n) < 0 or a + n > len(samples):
        raise ValueError('invalid sample range')
    return encode([v * instrument['gain'] for v in samples[a:a+n]], rate)
