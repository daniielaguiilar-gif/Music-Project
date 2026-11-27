"""Disk-backed mono recording, recovery and explicit placement for the session experiment."""
import argparse
import json
import os
import struct
import time
import uuid
import zlib

from bridge import Prepared, float_wav
from placement import attach, cs, ws
from sample_rate import DEVICE_RATES

HEADER = struct.Struct('<II')
MAX_CHUNK = 4096 * 4
TERMINAL = {'finished': 1, 'interrupted': 2, 'full': 3}


def journal_path(store, key):
    if uuid.UUID(hex=key).hex != key:
        raise ValueError('invalid recording journal ID')
    return store.root / 'recording-journals' / key


def sync(stream):
    stream.flush()
    os.fsync(stream.fileno())


class Journal:
    def __init__(self, store, workspace, rate=cs.RATE):
        ws.reopen(store, workspace)
        if rate not in DEVICE_RATES:
            raise ValueError('unsupported recording sample rate')
        self.key = uuid.uuid4().hex
        path = journal_path(store, self.key)
        path.parent.mkdir(exist_ok=True)
        self.stream = path.open('xb')
        self.frames = 0
        try:
            self.stream.write(cs.canonical({'schema': 1, 'workspace': workspace, 'rate': rate}) + b'\n')
            sync(self.stream)
        except BaseException:
            self.stream.close()
            raise

    def __enter__(self): return self
    def __exit__(self, *args): self.stream.close()

    def drain(self, session):
        while data := session.captured_since(self.frames):
            self.stream.write(HEADER.pack(len(data), zlib.crc32(data)) + data)
            sync(self.stream)
            self.frames += len(data) // 4

    def finish(self, status):
        self.stream.write(HEADER.pack(0, TERMINAL[status]))
        sync(self.stream)


def recover(store, key):
    with journal_path(store, key).open('rb') as stream:
        raw = stream.readline(256)
        if not raw.endswith(b'\n'):
            raise ValueError('incomplete journal header')
        metadata = json.loads(raw)
        if metadata['schema'] != 1:
            raise ValueError('unsupported journal version')
        workspace = metadata['workspace']
        rate = metadata.get('rate', cs.RATE)
        if rate not in DEVICE_RATES:
            raise ValueError('unsupported journal sample rate')
        ws.reopen(store, workspace)
        raw_audio = bytearray()
        status = 'interrupted'
        while len(header := stream.read(HEADER.size)) == HEADER.size:
            size, checksum = HEADER.unpack(header)
            if size == 0:
                status = next((name for name, code in TERMINAL.items() if code == checksum), None)
                if not status or stream.read(1):
                    raise ValueError('invalid journal ending')
                break
            if size > MAX_CHUNK or size % 4 or len(raw_audio) + size > rate * 30 * 4:
                raise ValueError('invalid journal block size')
            block = stream.read(size)
            if len(block) < size:
                break
            if zlib.crc32(block) != checksum:
                raise ValueError('recording journal checksum mismatch')
            raw_audio.extend(block)
    if not raw_audio:
        raise ValueError('journal contains no complete audio block')
    frames = (value for value, in struct.iter_unpack('<f', raw_audio))
    return cs.save(store, float_wav(tuple(frames), rate), workspace, 0, status, take_id=key)


def record(store, key, library, api, device, buffer, frames, *, rate=cs.RATE, report=None, progress=None, stop_requested=None):
    with Prepared(store, key, library, capacity=frames, rate=rate) as session:
        session.open_output(api, device, buffer, capture=True)
        with Journal(store, key, rate) as journal:
            print(f'Journal {journal.key}', flush=True)
            session.command('record')
            status = 'interrupted'
            finish_sent = False
            last_progress = None
            deadline = time.monotonic() + frames / rate + 5
            try:
                while session.output_active() and time.monotonic() < deadline:
                    journal.drain(session)
                    state = session.status(retry_later=True)
                    if state:
                        phase = state['take']
                        captured = state['captured']
                        progress_key = phase, bool(captured), captured * 10 // rate
                        if progress and progress_key != last_progress:
                            progress(phase, captured)
                            last_progress = progress_key
                        if phase in ('full', 'finished'):
                            status = phase
                            break
                        if state['failed']:
                            break
                        if (captured and phase == 'recording' and not finish_sent
                                and stop_requested and stop_requested()):
                            session.command('finish')
                            finish_sent = True
                    if not session.dispatch_output_events():
                        break
            except KeyboardInterrupt:
                print('Recording interrupted', flush=True)
            if report is not None:
                report(session.hardware_info())
            session.close_output()
            journal.drain(session)
            phase = session.status()['take']
            if phase in ('full', 'finished'):
                status = phase
            if progress:
                progress('saving', journal.frames)
            journal.finish(status)
    return recover(store, journal.key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', required=True)
    commands = parser.add_subparsers(dest='action', required=True)
    capture = commands.add_parser('record')
    for name in ('workspace', 'library', 'api', 'device'):
        capture.add_argument('--' + name, required=True)
    capture.add_argument('--rate', type=int, choices=DEVICE_RATES, default=cs.RATE)
    capture.add_argument('--buffer', type=int, default=256)
    capture.add_argument('--seconds', type=int, default=10, choices=range(1, 31), metavar='1–30')
    recovery = commands.add_parser('recover')
    recovery.add_argument('journal')
    tracks = commands.add_parser('tracks')
    tracks.add_argument('workspace')
    placement = commands.add_parser('place')
    placement.add_argument('workspace')
    placement.add_argument('take')
    placement.add_argument('track')
    placement.add_argument('frame', type=int)
    args = parser.parse_args()
    store = ws.ar.Store(args.store)
    try:
        if args.action == 'record':
            print('Take', record(store, args.workspace, args.library, args.api, args.device,
                                 args.buffer, args.seconds * args.rate, rate=args.rate))
        elif args.action == 'recover':
            print('Take', recover(store, args.journal))
        elif args.action == 'tracks':
            for track in ws.reopen(store, args.workspace)['tracks']:
                print(track['id'], track['name'])
        else:
            key, clip = attach(store, args.workspace, args.take, args.track, args.frame)
            print('Workspace', key)
            print('Clip', clip)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
