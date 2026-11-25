"""Offline command and transport experiment; not a realtime audio callback."""
import math
from slice import decode, encode, render


class Transport:
    def __init__(self, store, snapshot):
        self.store, self.snapshot = store, snapshot
        state = store.reopen(snapshot)
        length = max((c['position'] + c['length'] for c in state['clips']), default=0)
        self.rate, self.frames = decode(render(store, state, 0, length))
        self.position, self.playing = 0, False

    def command(self, action, value=None):
        if action == 'transport.play':
            if self.position == len(self.frames):
                self.position = 0
            self.playing = bool(self.frames)
        elif action == 'transport.pause':
            self.playing = False
        elif action == 'transport.stop':
            self.position, self.playing = 0, False
        elif action == 'transport.seek':
            if type(value) is not int or not 0 <= value <= len(self.frames):
                raise ValueError('invalid seek')
            self.position = value
            if value == len(self.frames):
                self.playing = False
        else:
            raise ValueError('unknown action')

    def pull(self, count):
        if type(count) is not int or count < 0:
            raise ValueError('invalid block length')
        if not self.playing:
            return [0] * count
        block = self.frames[self.position:self.position + count]
        self.position += len(block)
        if self.position == len(self.frames):
            self.playing = False
        return block + [0] * (count - len(block))


def pitched_sample(store, instrument, note, root=60):
    if instrument['type'] != 'audio-sampler':
        raise ValueError('incompatible instrument')
    if any(type(n) is not int or not 0 <= n <= 127 for n in (note, root)):
        raise ValueError('invalid MIDI note')
    rate, source = decode(store.get('media', instrument['media']))
    a, n = instrument['offset'], instrument['length']
    if min(a, n) < 0 or a + n > len(source):
        raise ValueError('invalid sample range')
    ratio = 2 ** ((note - root) / 12)
    frames = source[a:a+n]
    result = []
    for i in range(math.ceil(n / ratio)):
        x = i * ratio
        k = min(int(x), n - 1)
        frac = x - k
        result.append((frames[k] * (1-frac) + frames[min(k+1, n-1)] * frac) * instrument['gain'])
    return encode(result, rate)
