"""Decode imported mono/stereo WAV files into 48 kHz arrangement channels."""
import math
import struct
from pathlib import Path

from sample_rate import TIMELINE_RATE, resample
from slice import encode

MAX_BYTES = 96 * 1024 * 1024
SUBFORMAT_SUFFIX = bytes.fromhex('0000 1000 8000 00aa00389b71')


def read_wav(path):
    with Path(path).open('rb') as stream:
        original = stream.read(MAX_BYTES + 1)
    return original, wav_channels(original)


def wav_channels(original):
    if len(original) > MAX_BYTES:
        raise ValueError('WAV source exceeds the 96 MiB import limit')
    if len(original) < 12 or original[:4] != b'RIFF' or original[8:12] != b'WAVE':
        raise ValueError('Choose an uncompressed RIFF WAV file')
    end = 8 + struct.unpack_from('<I', original, 4)[0]
    if not 12 <= end <= len(original):
        raise ValueError('The WAV file is incomplete')
    fmt = payload = None
    view = memoryview(original)
    offset = 12
    while offset + 8 <= end:
        name, size = struct.unpack_from('<4sI', original, offset)
        start = offset + 8
        if start + size > end:
            raise ValueError('The WAV file contains an incomplete chunk')
        if name == b'fmt ' and fmt is None:
            fmt = view[start:start + size]
        elif name == b'data' and payload is None:
            payload = view[start:start + size]
        offset = start + size + (size & 1)
    if fmt is None or len(fmt) < 16 or payload is None:
        raise ValueError('The WAV file is missing its audio format or samples')
    kind, channels, rate, _, alignment, bits = struct.unpack_from('<HHIIHH', fmt)
    if kind == 0xfffe:
        if len(fmt) < 40 or struct.unpack_from('<H', fmt, 16)[0] < 22 or fmt[28:40] != SUBFORMAT_SUFFIX:
            raise ValueError('Unsupported extensible WAV format')
        kind = struct.unpack_from('<I', fmt, 24)[0]
    if channels not in (1, 2):
        raise ValueError('Import supports mono and stereo WAV files')
    if not 8000 <= rate <= 192000:
        raise ValueError('Import supports WAV sample rates from 8 kHz to 192 kHz')
    if not ((kind == 1 and bits in (8, 16, 24, 32)) or (kind == 3 and bits in (32, 64))):
        raise ValueError('Import supports uncompressed PCM or IEEE float WAV audio')
    width = bits // 8
    if alignment != channels * width or len(payload) % alignment:
        raise ValueError('The WAV file contains an incomplete audio frame')
    frames = len(payload) // alignment
    if not 0 < frames <= 30 * rate:
        raise ValueError('Import requires a WAV file with audio up to 30 seconds')
    fmt_code = {8: 'B', 16: 'h', 32: 'i'}.get(bits) if kind == 1 else {32: 'f', 64: 'd'}[bits]
    if fmt_code is None:
        values = (int.from_bytes(payload[i:i+width], 'little', signed=True) for i in range(0, len(payload), width))
    else:
        values = (value for (value,) in struct.iter_unpack('<' + fmt_code, payload))
    channels_pcm = [[] for _ in range(channels)]
    for index, value in enumerate(values):
        if kind == 3:
            if not math.isfinite(value):
                raise ValueError('The WAV file contains non-finite float audio')
            value = max(-1, min(1, value)) * 32768
        elif bits == 8:
            value = (value - 128) * 256
        elif bits > 16:
            value /= 2 ** (bits - 16)
        channels_pcm[index % channels].append(value)
    return tuple(encode(resample(samples, rate, TIMELINE_RATE), TIMELINE_RATE) for samples in channels_pcm)
