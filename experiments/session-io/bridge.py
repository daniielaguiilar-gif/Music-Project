"""Pinned native session bridge with simulated and optional device output."""
import ctypes as C
import math
import struct
from pathlib import Path
from placement import ws, cs, origin
from devices import CATALOG
from sample_rate import TIMELINE_RATE, DEVICE_RATES, convert_frames, resample


class Source(C.Structure):
    _fields_ = [('revision', C.c_char_p), ('samples', C.POINTER(C.c_float)), ('length', C.c_uint32)]


class Placement(C.Structure):
    _fields_ = [('media', C.c_uint32), ('source', C.c_int64), ('length', C.c_int64),
                ('position', C.c_int64), ('left', C.c_float), ('right', C.c_float)]


class NativeStatus(C.Structure):
    _fields_ = [('position', C.c_int64), ('captured', C.c_uint64),
                ('rejected', C.c_uint32), ('discarded', C.c_uint32),
                ('take', C.c_int32), ('playing', C.c_int32), ('failed', C.c_int32)]


EFFECT_KINDS = {'gain': 1, 'model12_gain': 1,
                'high_shelf': 2, 'model12_high_eq': 2,
                'compressor': 3, 'model12_compressor': 3}


def library(path):
    lib = C.CDLL(str(Path(path).resolve()))
    ptr, u, f, i64 = C.c_void_p, C.c_uint32, C.POINTER(C.c_float), C.c_int64
    def bind(name, args, result):
        fn = getattr(lib, name); fn.argtypes = args; fn.restype = result
    bind('mp_prepare', [C.c_char_p, C.POINTER(Source), u, C.POINTER(Placement), u, u], ptr)
    bind('mp_destroy', [ptr], None)
    bind('mp_command', [ptr, C.c_int, i64], C.c_int)
    bind('mp_process', [ptr, f, f, f, u, C.c_int], C.c_int)
    bind('mp_position', [ptr], i64)
    bind('mp_take_state', [ptr], C.c_int)
    bind('mp_rejected', [ptr], C.c_uint)
    bind('mp_copy_take', [ptr, f, u], i64)
    bind('mp_read_status', [ptr, C.POINTER(NativeStatus)], C.c_int)
    bind('mp_stop_pending', [ptr], C.c_int)
    bind('mp_disconnect_quiesced', [ptr], None)
    if hasattr(lib, 'mp_prepare_graph'):
        bind('mp_prepare_graph', [*lib.mp_prepare.argtypes, C.c_int, C.POINTER(u), u, i64], ptr)
        bind('mp_track_effect', [ptr, u, u, C.c_int, C.c_float, C.c_int, C.c_int], C.c_int)
        bind('mp_track_mix', [ptr, u, C.c_float, C.c_float, C.c_int], C.c_int)
        bind('mp_track_peaks', [ptr, u, f, f], C.c_int)
    if hasattr(lib, 'mp_track_compressor_gain'):
        bind('mp_track_compressor_gain', [ptr, u], C.c_float)
    if hasattr(lib, 'mp_render_block'):
        bind('mp_render_block', [ptr, f, f, u], C.c_int)
    return lib


def float_wav(values, rate=TIMELINE_RATE):
    n = len(values); size = n * 4
    return struct.pack('<4sI4s4sIHHIIHH4sII4sI', b'RIFF', 48+size, b'WAVE', b'fmt ',
                       16, 3, 1, rate, rate * 4, 4, 32, b'fact', 4, n, b'data', size) + struct.pack(f'<{n}f', *values)


class Prepared:
    ACTIONS = {'play': 0, 'pause': 1, 'stop': 2, 'seek': 3, 'record': 4, 'finish': 5}
    STATES = ('idle', 'recording', 'finished', 'interrupted', 'full')

    def __init__(self, store, key, libpath, capacity=48000, rate=TIMELINE_RATE):
        if rate not in DEVICE_RATES:
            raise ValueError('supported device rates are 44100 and 48000 Hz')
        self.rate = rate
        self.handle = None
        self.output = None
        self.store, self.key, self.lib = store, key, library(libpath)
        ws.ar.integer(capacity, 1, rate * 30)
        self.live_graph = hasattr(self.lib, 'mp_prepare_graph')
        state = ws.reopen(store, key) if self.live_graph else None
        a = ws.ar.reopen(store, state['arrangement']) if self.live_graph else ws.effective(store, key)
        self.track_indices = {track['id']: i for i, track in enumerate(state['tracks'])} if state else {}
        for clip in a['clips']:
            if 'take' in clip:
                origin(store, clip)
        sources = ws.ar.validate(store, a)
        # Keep arrays alive until native prepare has copied them.
        buffers = []
        for samples in sources.values():
            converted = resample(samples, TIMELINE_RATE, rate)
            buffers.append((C.c_float * len(converted))(*(sample / 32768 for sample in converted)))
        source_array = (Source * len(sources))(*(Source(k.encode('ascii'), b, len(b)) for k,b in zip(sources, buffers)))
        indices = {key: index for index, key in enumerate(sources)}
        placements = []
        routed_clips = list(ws.ar.channel_placements(a['clips']))
        for clip in routed_clips:
            index = indices[clip['media']]
            source = min(len(buffers[index]) - 1, convert_frames(clip['offset'], TIMELINE_RATE, rate))
            end = convert_frames(clip['offset'] + clip['length'], TIMELINE_RATE, rate)
            length = max(1, end - source)
            position = min(rate * 30 - length, convert_frames(clip['position'], TIMELINE_RATE, rate))
            placements.append(Placement(index, source, length, position, clip['left'], clip['right']))
        clips = (Placement * len(placements))(*placements)
        args = (key.encode('ascii'), source_array, len(sources), clips, len(clips), capacity)
        if self.live_graph:
            route = (C.c_uint32 * len(clips))(*(self.track_indices[state['membership'][clip['id']]]
                                               for clip in routed_clips))
            end = max((clip['position'] + clip['length'] for clip in state.get('midi_clips', [])), default=0)
            self.handle = self.lib.mp_prepare_graph(*args, rate, route, len(self.track_indices),
                                                   convert_frames(end, TIMELINE_RATE, rate))
        elif rate == TIMELINE_RATE:
            self.handle = self.lib.mp_prepare(*args)
        else:
            prepare = self.lib.mp_prepare_rate
            prepare.argtypes = [*self.lib.mp_prepare.argtypes, C.c_int]
            prepare.restype = C.c_void_p
            self.handle = prepare(*args, rate)
        if not self.handle:
            raise ValueError('native prepare rejected workspace')
        self.saved = None
        if self.live_graph:
            try:
                self.update_mix(state, setup=True)
                for track in state['tracks']:
                    for slot, node in enumerate(track.get('devices', [])):
                        self.update_effect(track['id'], slot, node, setup=True)
            except Exception:
                self.close()
                raise

    def update_effect(self, track, slot, node, *, setup=False):
        kind = EFFECT_KINDS.get(node['type'])
        if kind is None:
            return
        spec = CATALOG[node['type']]
        value = 10 ** (node['parameters'][spec.parameter] / 20)
        if not self.lib.mp_track_effect(self.require(), self.track_indices[track], slot, kind,
                                        value, node['bypassed'], setup):
            raise RuntimeError('Audio engine could not accept the effect change')

    def update_mix(self, state, previous=None, *, setup=False):
        solo = any(track['solo'] for track in state['tracks'])
        old = {}
        if previous is not None:
            old_solo = any(track['solo'] for track in previous['tracks'])
            old = {track['id']: ws.mix_gains(track, old_solo) for track in previous['tracks']}
        for track in state['tracks']:
            identity = track['id']
            gains = ws.mix_gains(track, solo)
            if gains != old.get(identity) and not self.lib.mp_track_mix(
                    self.require(), self.track_indices[identity], *gains, setup):
                raise RuntimeError('Audio engine could not accept the mix change')

    def gain_reduction(self, track):
        index = self.track_indices.get(track)
        if index is None or not hasattr(self.lib, 'mp_track_compressor_gain'):
            return 0.
        gain = self.lib.mp_track_compressor_gain(self.require(), index)
        return max(0., -20 * math.log10(max(1e-12, gain)))

    def peaks(self, track):
        index = self.track_indices.get(track)
        if index is None:
            return 0., 0.
        first, second = C.c_float(), C.c_float()
        self.lib.mp_track_peaks(self.require(), index, C.byref(first), C.byref(second))
        return first.value, second.value

    def require(self):
        if not self.handle:
            raise RuntimeError('prepared session is closed')
        return self.handle

    def __enter__(self): return self
    def __exit__(self, *args): self.close()

    def open_output(self, api, name, block, *, capture=False):
        handle = self.require()
        if self.output:
            raise RuntimeError('output is already open')
        try:
            open_device = self.lib.mp_open_duplex if capture else self.lib.mp_open_output
            self.lib.mp_output_active.argtypes = [C.c_void_p]
            self.lib.mp_output_active.restype = C.c_int
            self.lib.mp_close_output.argtypes = [C.c_void_p]
            self.lib.mp_close_output.restype = None
        except AttributeError as exc:
            raise RuntimeError('session bridge was built without native output') from exc
        open_device.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.c_int,
                                C.POINTER(C.c_char), C.c_int]
        open_device.restype = C.c_void_p
        error = C.create_string_buffer(1024)
        block = ws.ar.integer(block, 1, 4096)
        self.output = open_device(handle, api.encode('utf-8'), name.encode('utf-8'),
                                  block, error, len(error))
        if not self.output:
            raise RuntimeError(error.value.decode('utf-8', errors='replace') or 'output unavailable')

    def output_active(self):
        return bool(self.output and self.lib.mp_output_active(self.output))

    def hardware_info(self):
        info = self.lib.mp_output_info
        info.argtypes = [C.c_void_p, C.POINTER(C.c_int)]
        info.restype = C.c_int
        values = (C.c_int * 3)()
        if not info(self.output, values):
            return None
        return dict(zip(('rate', 'buffer', 'callback_frames'), values))

    def dispatch_output_events(self):
        if not self.output:
            raise RuntimeError('no open device')
        dispatch = self.lib.mp_dispatch_output_events
        dispatch.argtypes = []
        dispatch.restype = C.c_int
        return bool(dispatch())

    def close_output(self):
        if self.output:
            self.lib.mp_close_output(self.output)
            self.output = None

    def close(self):
        self.close_output()
        if self.handle:
            self.lib.mp_destroy(self.handle); self.handle = None

    def command(self, action, value=0):
        value = ws.ar.integer(value, 0, ws.ar.LIMIT)
        if action == 'seek':
            value = convert_frames(value, TIMELINE_RATE, self.rate)
        if not self.lib.mp_command(self.require(), self.ACTIONS[action], value):
            raise RuntimeError('command rejected: queue full, stop pending, or fault')

    def render_block(self, frames):
        """Return the same graph output before the device safety clamp."""
        if self.output:
            raise RuntimeError('Close the device before rendering offline')
        ws.ar.integer(frames, 1, 4096)
        left, right = (C.c_float * frames)(), (C.c_float * frames)()
        if not self.lib.mp_render_block(self.require(), left, right, frames):
            raise RuntimeError('Native export render failed')
        return zip(left, right)

    def process(self, frames, generated=None, connected=True):
        if self.output:
            raise RuntimeError('the output callback owns native processing')
        ws.ar.integer(frames, 1, 4096)
        if generated is not None and len(generated) != frames:
            raise ValueError('fixture size mismatch')
        l, r = (C.c_float * frames)(), (C.c_float * frames)()
        x = None if generated is None else (C.c_float * frames)(*generated)
        ok = self.lib.mp_process(self.require(), x, l, r, frames, int(bool(connected)))
        return bool(ok), list(l), list(r)

    def status(self, *, retry_later=False):
        h = self.require()
        snapshot = NativeStatus()
        if not self.lib.mp_read_status(h, C.byref(snapshot)):
            if retry_later:
                return None
            raise RuntimeError('status busy; retry on next update')
        return {'position': convert_frames(snapshot.position, self.rate, TIMELINE_RATE), 'take': self.STATES[snapshot.take],
                'rejected': snapshot.rejected, 'discarded': snapshot.discarded,
                'captured': snapshot.captured, 'playing': bool(snapshot.playing),
                'failed': bool(snapshot.failed), 'stop_pending': bool(self.lib.mp_stop_pending(h))}

    def disconnect_after_quiescence(self):
        self.lib.mp_disconnect_quiesced(self.require())

    def captured_since(self, offset):
        offset = ws.ar.integer(offset, 0, self.rate * 30)
        buffer = (C.c_float * 4096)()
        copy = self.lib.mp_copy_published
        copy.argtypes = [C.c_void_p, C.POINTER(C.c_float), C.c_uint32, C.c_uint32]
        copy.restype = C.c_uint32
        count = copy(self.require(), buffer, offset, len(buffer))
        return struct.pack(f'<{count}f', *buffer[:count])

    def save_take(self):
        if self.output:
            raise RuntimeError('close the device before copying a finalized take')
        h = self.require()
        if self.saved is None:
            n = self.lib.mp_copy_take(h, None, 0)
            if n < 0:
                raise ValueError('take not finalized')
            output = (C.c_float * n)()
            if self.lib.mp_copy_take(h, output, n) != n:
                raise RuntimeError('take copy failed')
            self.saved = cs.save(self.store, float_wav(output, self.rate), self.key, 0, self.status()['take'])
        return self.saved
