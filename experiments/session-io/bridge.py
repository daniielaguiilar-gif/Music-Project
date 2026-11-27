"""Pinned native session bridge with simulated and optional device output."""
import ctypes as C
import struct
from pathlib import Path
from placement import ws, cs, origin


class Source(C.Structure):
    _fields_ = [('revision', C.c_char_p), ('samples', C.POINTER(C.c_float)), ('length', C.c_uint32)]


class Placement(C.Structure):
    _fields_ = [('media', C.c_uint32), ('source', C.c_int64), ('length', C.c_int64),
                ('position', C.c_int64), ('left', C.c_float), ('right', C.c_float)]


class NativeStatus(C.Structure):
    _fields_ = [('position', C.c_int64), ('captured', C.c_uint64),
                ('rejected', C.c_uint32), ('discarded', C.c_uint32),
                ('take', C.c_int32), ('playing', C.c_int32), ('failed', C.c_int32)]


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
    return lib


def float_wav(values):
    n = len(values); size = n * 4
    return struct.pack('<4sI4s4sIHHIIHH4sII4sI', b'RIFF', 48+size, b'WAVE', b'fmt ',
                       16, 3, 1, 48000, 192000, 4, 32, b'fact', 4, n, b'data', size) + struct.pack(f'<{n}f', *values)


class Prepared:
    ACTIONS = {'play': 0, 'pause': 1, 'stop': 2, 'seek': 3, 'record': 4, 'finish': 5}
    STATES = ('idle', 'recording', 'finished', 'interrupted', 'full')

    def __init__(self, store, key, libpath, capacity=48000):
        self.handle = None
        self.output = None
        self.store, self.key, self.lib = store, key, library(libpath)
        ws.ar.integer(capacity, 1, ws.ar.LIMIT)
        a = ws.effective(store, key)
        for clip in a['clips']:
            if 'take' in clip:
                origin(store, clip)
        sources = ws.ar.validate(store, a)
        # Keep arrays alive until native prepare has copied them.
        buffers = [(C.c_float * len(v))(*(x/32768 for x in v)) for v in sources.values()]
        source_array = (Source * len(sources))(*(Source(k.encode('ascii'), b, len(b)) for k,b in zip(sources, buffers)))
        indices = {k:i for i,k in enumerate(sources)}
        clips = (Placement * len(a['clips']))(*(Placement(indices[c['media']], c['offset'], c['length'], c['position'], c['left'], c['right']) for c in a['clips']))
        self.handle = self.lib.mp_prepare(key.encode('ascii'), source_array, len(sources), clips, len(clips), capacity)
        if not self.handle:
            raise ValueError('native prepare rejected workspace')
        self.saved = None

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
        if not self.lib.mp_command(self.require(), self.ACTIONS[action], ws.ar.integer(value, 0, ws.ar.LIMIT)):
            raise RuntimeError('command rejected: queue full, stop pending, or fault')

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
        return {'position': snapshot.position, 'take': self.STATES[snapshot.take],
                'rejected': snapshot.rejected, 'discarded': snapshot.discarded,
                'captured': snapshot.captured, 'playing': bool(snapshot.playing),
                'failed': bool(snapshot.failed), 'stop_pending': bool(self.lib.mp_stop_pending(h))}

    def disconnect_after_quiescence(self):
        self.lib.mp_disconnect_quiesced(self.require())

    def captured_since(self, offset):
        offset = ws.ar.integer(offset, 0, ws.ar.LIMIT)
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
            self.saved = cs.save(self.store, float_wav(output), self.key, 0, self.status()['take'])
        return self.saved
