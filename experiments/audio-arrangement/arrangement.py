"""Audio-only session experiment: immutable edits and native offline stereo export."""
import copy
import io
import json
import math
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'session-slice'))
from slice import Store, canonical, decode

RATE = 48000
LIMIT = RATE * 30
MAX_SOURCES = 16
KIND = 'audio-arrangements'


def new(store):
    return commit(store, {'schema': 1, 'session': uuid.uuid4().hex, 'project': None,
                          'parent': None, 'clips': []})


def integer(n, low, high):
    if type(n) is not int or not low <= n <= high:
        raise ValueError('integer outside supported range')
    return n


def audio(data):
    if len(data) > 4 * 1024 * 1024:
        raise ValueError('source too large')
    rate, samples = decode(data)
    if rate != RATE or not 0 < len(samples) <= LIMIT:
        raise ValueError('requires mono PCM16 48 kHz, up to 30 seconds')
    return samples


def validate(store, state):
    if state['schema'] != 1 or state['project'] is not None or not state['session']:
        raise ValueError('unsupported session')
    if len(state['clips']) > 64:
        raise ValueError('too many clips')
    ids, pairs, sources = set(), set(), {}
    for c in state['clips']:
        if not c['id'] or c['id'] in ids:
            raise ValueError('duplicate or missing clip ID')
        ids.add(c['id'])
        pair = c['media'], c.get('right_media')
        pairs.add(pair)
        if len(pairs) > MAX_SOURCES:
            raise ValueError('too many sources')
        for media in pair:
            if media is not None and media not in sources:
                sources[media] = audio(store.get('media', media))
        frames = len(sources[c['media']])
        if pair[1] is not None and len(sources[pair[1]]) != frames:
            raise ValueError('stereo channels must have the same number of frames')
        offset = integer(c['offset'], 0, frames - 1)
        length = integer(c['length'], 1, frames - offset)
        integer(c['position'], 0, LIMIT - length)
        if 'internal_capture' in c:
            capture = c['internal_capture']
            if (not isinstance(capture, dict) or capture.get('kind') != 'arrangement-mix'
                    or set(capture) != {'kind', 'workspace', 'original', 'frames'}
                    or not isinstance(capture['workspace'], str)
                    or len(capture['workspace']) != 64
                    or any(char not in '0123456789abcdef' for char in capture['workspace'])
                    or not isinstance(capture['original'], str)
                    or len(capture['original']) != 64
                    or any(char not in '0123456789abcdef' for char in capture['original'])
                    or type(capture['frames']) is not int or capture['frames'] != frames):
                raise ValueError('invalid internal capture provenance')
            store.get('internal-captures', capture['original'])
        for channel in ('left', 'right'):
            gain = c[channel]
            if type(gain) not in (int, float) or not math.isfinite(gain) or not 0 <= gain <= 2:
                raise ValueError('invalid gain')
    return sources


def commit(store, state):
    validate(store, state)
    return store.put(KIND, canonical(state))


def reopen(store, key):
    state = json.loads(store.get(KIND, key))
    validate(store, state)
    return state


def edit(store, key, operation, clip_id=None, **values):
    state = copy.deepcopy(reopen(store, key))
    state['parent'] = key
    clips = state['clips']
    if operation == 'import':
        data = values['data']
        samples = audio(data)
        media = store.put('media', data)
        clips.append({'id': uuid.uuid4().hex, 'media': media, 'offset': 0,
                      'length': len(samples), 'position': values.get('position', 0),
                      'left': 1.0, 'right': 1.0})
        if 'right_data' in values:
            right = values['right_data']
            if len(audio(right)) != len(samples):
                raise ValueError('stereo channels must have the same number of frames')
            clips[-1]['right_media'] = store.put('media', right)
        if 'original' in values:
            clips[-1]['source_import'] = store.put('source-imports', values['original'])
        if 'capture' in values:
            capture = values['capture']
            store.get('source-captures', capture)
            clips[-1]['capture'] = capture
        if 'internal_capture' in values:
            clips[-1]['internal_capture'] = copy.deepcopy(values['internal_capture'])
    else:
        index = next((i for i, c in enumerate(clips) if c['id'] == clip_id), None)
        if index is None:
            raise ValueError('clip not found')
        c = clips[index]
        if operation == 'move':
            c['position'] = values['position']
        elif operation == 'gain':
            c['left'], c['right'] = values['left'], values['right']
        elif operation == 'trim':
            start = integer(values['start'], 0, c['length'] - 1)
            length = integer(values['length'], 1, c['length'] - start)
            c['offset'] += start
            c['position'] += start
            c['length'] = length
        elif operation == 'split':
            cut = integer(values['cut'], 1, c['length'] - 1)
            right = dict(c, id=uuid.uuid4().hex, offset=c['offset'] + cut,
                         position=c['position'] + cut, length=c['length'] - cut)
            c['length'] = cut
            clips.insert(index + 1, right)
        elif operation == 'duplicate':
            clips.append(dict(c, id=uuid.uuid4().hex, position=values['position']))
        elif operation == 'remove':
            clips.pop(index)
        else:
            raise ValueError('unsupported edit')
    return commit(store, state)


def channel_placements(clips):
    """Expose mono or the two routed stereo channels to the native mixer."""
    for clip in clips:
        if 'right_media' in clip:
            yield {**clip, 'right': 0.0}
            yield {**clip, 'media': clip['right_media'], 'left': 0.0}
        else:
            yield clip


def render(store, key, worker, output):
    state = reopen(store, key)
    sources = validate(store, state)
    indices = {k: i for i, k in enumerate(sources)}
    placements = list(channel_placements(state['clips']))
    count = max((c['position'] + c['length'] for c in state['clips']), default=0)
    with tempfile.TemporaryDirectory() as folder:
        manifest, raw = Path(folder) / 'mix.txt', Path(folder) / 'mix.pcm'
        with manifest.open('w', encoding='ascii') as f:
            f.write(f'{RATE} {len(sources)} {len(placements)} {count}\n')
            for samples in sources.values():
                f.write(f'{len(samples)}\n')
                for i in range(0, len(samples), 4096):
                    f.write(' '.join(map(str, samples[i:i+4096])) + '\n')
            for c in placements:
                f.write(f'{indices[c["media"]]} {c["offset"]} {c["length"]} {c["position"]} {c["left"]} {c["right"]}\n')
        result = subprocess.run([str(Path(worker).resolve()), str(manifest), str(raw)],
                                check=True, capture_output=True, text=True, timeout=45)
        clipped = int(result.stdout.strip())
        pcm = raw.read_bytes()
        if len(pcm) != count * 4 or not 0 <= clipped <= count * 2:
            raise ValueError('invalid rendered data')
        data = io.BytesIO()
        with wave.open(data, 'wb') as wav:
            wav.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
            wav.writeframes(pcm)
        # Exclusive create: do not replace an existing user export.
        with Path(output).open('xb') as f:
            f.write(data.getvalue())
        return {'snapshot': key, 'frames': count, 'clipped_channel_samples': clipped}
