"""Inspect Standard MIDI Files off the audio thread, retaining their original bytes."""
from fractions import Fraction

MAX_BYTES = 4 * 1024 * 1024


def length_in_frames(data, rate):
    """Return the file duration using its embedded tempo events."""
    try:
        return _duration(data, rate)
    except (IndexError, ValueError):
        raise ValueError('Expected a complete PPQN MIDI file (format 0 or 1)') from None


def _duration(data, rate):
    def number(part):
        return int.from_bytes(part, 'big')

    header = number(data[4:8])
    kind, tracks, division = (number(data[i:i+2]) for i in (8, 10, 12))
    if (len(data) > MAX_BYTES or data[:4] != b'MThd' or header < 6
            or kind not in (0, 1) or not tracks or (kind == 0 and tracks != 1)
            or not 0 < division < 32768):
        raise ValueError
    end_tick, tempos = 0, {0: 500000}
    offset = 8 + header

    def variable(chunk, pos):
        value = 0
        for _ in range(4):
            byte = chunk[pos]
            pos += 1
            value = (value << 7) | (byte & 127)
            if byte < 128:
                return value, pos
        raise ValueError

    for _ in range(tracks):
        size = number(data[offset+4:offset+8])
        if data[offset:offset+4] != b'MTrk' or offset + 8 + size > len(data):
            raise ValueError
        chunk = data[offset+8:offset+8+size]
        offset += 8 + size
        pos = tick = running = 0
        while True:
            delta, pos = variable(chunk, pos)
            tick += delta
            event = chunk[pos]
            if event >= 128:
                pos += 1
            else:
                event = running
            if event == 255:
                meta = chunk[pos]
                size, pos = variable(chunk, pos+1)
                payload = chunk[pos:pos+size]
                if len(payload) != size:
                    raise ValueError
                pos += size
                if meta == 47:
                    if size or pos != len(chunk):
                        raise ValueError
                    end_tick = max(end_tick, tick)
                    break
                if meta == 81 and size == 3 and number(payload):
                    tempos[tick] = number(payload)
            elif event in (240, 247):
                size, pos = variable(chunk, pos)
                pos += size
                running = 0
            elif 128 <= event < 240:
                running = event
                count = 1 if event >> 4 in (12, 13) else 2
                if len(chunk[pos:pos+count]) != count or any(byte >= 128 for byte in chunk[pos:pos+count]):
                    raise ValueError
                pos += count
            else:
                raise ValueError

    elapsed = last = 0
    tempo = 500000
    for tick, updated in sorted(tempos.items()):
        elapsed += (tick - last) * tempo
        last, tempo = tick, updated
    elapsed += (end_tick - last) * tempo
    return max(1, round(Fraction(elapsed * rate, division * 1000000)))
