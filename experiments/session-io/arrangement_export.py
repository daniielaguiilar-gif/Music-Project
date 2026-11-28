"""Render a saved arrangement to stereo PCM using the native playback graph."""
import io
import struct
import wave
from pathlib import Path

from bridge import Prepared, ws


def export(store, key, library, path):
    state = ws.reopen(store, key)
    arrangement = ws.validate(store, state)
    clips = arrangement['clips'] + state.get('midi_clips', [])
    count = max((clip['position'] + clip['length'] for clip in clips), default=0)
    limit = 32767 / 32768
    clipped = 0
    data = io.BytesIO()
    with Prepared(store, key, library, capacity=1) as player:
        if not player.live_graph or not hasattr(player.lib, 'mp_render_block'):
            raise RuntimeError('The installed audio engine cannot export the playback graph')
        with wave.open(data, 'wb') as wav:
            wav.setparams((2, 2, player.rate, 0, 'NONE', 'not compressed'))
            player.command('play')
            for position in range(0, count, 4096):
                frames = min(4096, count - position)
                pcm = bytearray(frames * 4)
                for index, channels in enumerate(player.render_block(frames)):
                    for channel, value in enumerate(channels):
                        clipped += value < -1 or value > limit
                        scaled = min(limit, max(-1, value)) * 32768
                        sample = int(scaled + .5 if scaled >= 0 else scaled - .5)
                        struct.pack_into('<h', pcm, index * 4 + channel * 2, sample)
                wav.writeframesraw(pcm)
    with Path(path).open('xb') as output:
        output.write(data.getbuffer())
    return {'workspace': key, 'frames': count, 'clipped_channel_samples': clipped}
