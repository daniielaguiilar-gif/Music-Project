"""Offline integration CLI. No device access; snapshots are immutable SHA-256 keys."""
import argparse
import copy
import json
import struct
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'session-slice'))
from slice import Store, canonical, decode


def load(store, kind, key):
    return json.loads(store.get(kind, key))


def save(store, state):
    return store.put('sessions', canonical(state))


def open_state(store, key):
    state = load(store, 'sessions', key)
    if state['schema'] != 1 or state['rate'] != 48000:
        raise ValueError('unsupported session schema')
    return state


def audio(store, media):
    data = store.get('media', media)
    rate, samples = decode(data)
    if rate != 48000 or not 0 < len(samples) <= 48000 * 30:
        raise ValueError('requires 48 kHz mono PCM16, at most 30 seconds')
    return samples


def resolve(store, state):
    instrument = load(store, 'instruments', state['instrument'])
    if instrument['type'] != 'sampler-v1':
        raise ValueError('unsupported instrument')
    origin = open_state(store, instrument['origin'])
    if origin['clip'] != instrument['clip']:
        raise ValueError('origin clip mismatch')
    clip = instrument['clip']
    samples = audio(store, clip['media'])
    if not 0 <= clip['offset'] < len(samples) or not 0 < clip['length'] <= len(samples) - clip['offset']:
        raise ValueError('invalid source region')
    return instrument, samples


def child(state, parent):
    state = copy.deepcopy(state)
    state['parent'] = parent
    return state


def run_worker(worker, *args):
    subprocess.run([str(Path(worker).resolve()), *map(str, args)], check=True, timeout=45)


def execute(args):
    store = Store(args.store)
    if args.action == 'new':
        return save(store, {'schema': 1, 'rate': 48000, 'session': uuid.uuid4().hex,
                            'project': None, 'parent': None, 'clip': None, 'instrument': None, 'phrase': None})
    state = open_state(store, args.snapshot)
    if args.action == 'inspect':
        if state['instrument']:
            resolve(store, state)
        if state['phrase']:
            store.get('phrases', state['phrase'])
        return state
    if args.action == 'import':
        if state['clip'] is not None:
            raise ValueError('initial prototype supports one imported clip; start a new session')
        data = Path(args.wav).read_bytes()
        if len(data) > 4 * 1024 * 1024:
            raise ValueError('source file exceeds limit')
        media = store.put('media', data)
        samples = audio(store, media)
        clip = {'asset': uuid.uuid4().hex, 'media': media, 'offset': args.offset,
                'length': args.length if args.length is not None else len(samples) - args.offset}
        if not 0 <= clip['offset'] < len(samples) or not 0 < clip['length'] <= len(samples) - clip['offset']:
            raise ValueError('invalid source region')
        state = child(state, args.snapshot)
        state['clip'] = clip
        origin = save(store, state)
        state = child(state, origin)
        state['instrument'] = store.put('instruments', canonical({'type': 'sampler-v1', 'origin': origin, 'clip': clip}))
        return save(store, state)
    instrument, samples = resolve(store, state)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        doc = folder / 'phrase'
        result = folder / 'result'
        if args.action == 'capture':
            if state['phrase'] is not None:
                raise ValueError('phrase already exists; capture into a new session')
            run_worker(args.worker, 'capture', args.script, state['session'], uuid.uuid4().hex,
                       uuid.uuid4().hex, state['instrument'], args.length, args.bpm, result)
        else:
            doc.write_bytes(store.get('phrases', state['phrase']))
            if args.action == 'quantize':
                run_worker(args.worker, 'edit', doc, uuid.uuid4().hex, state['instrument'], args.grid, args.strength, result)
            elif args.action == 'render':
                raw = folder / 'source.pcm'
                raw.write_bytes(struct.pack('<' + 'h' * len(samples), *samples))
                clip = instrument['clip']
                run_worker(args.worker, 'render', doc, raw, instrument['origin'], state['instrument'],
                           clip['offset'], clip['length'], result)
                # Exclusive create: never overwrite an existing export.
                with Path(args.output).open('xb') as out:
                    with wave.open(out, 'wb') as wav:
                        wav.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
                        wav.writeframes(result.read_bytes())
                return {'output': args.output, 'snapshot': args.snapshot}
            else:
                raise ValueError('unsupported action')
        state = child(state, args.snapshot)
        state['phrase'] = store.put('phrases', result.read_bytes())
        return save(store, state)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--store', required=True)
    p.add_argument('--worker', required=True)
    commands = p.add_subparsers(dest='action', required=True)
    commands.add_parser('new')
    for name in ('import', 'capture', 'quantize', 'inspect', 'render'):
        c = commands.add_parser(name)
        c.add_argument('snapshot')
        if name == 'import':
            c.add_argument('wav'); c.add_argument('--offset', type=int, default=0); c.add_argument('--length', type=int)
        if name == 'capture':
            c.add_argument('script'); c.add_argument('--length', type=int, default=3840); c.add_argument('--bpm', type=int, default=120)
        if name == 'quantize':
            c.add_argument('--grid', type=int, default=240); c.add_argument('--strength', type=int, default=100)
        if name == 'render':
            c.add_argument('output')
    try:
        print(json.dumps(execute(p.parse_args())))
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError, wave.Error) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
