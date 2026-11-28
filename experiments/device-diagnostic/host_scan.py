"""Read-only PortAudio host API enumeration; no streams opened."""
import argparse
import ctypes as c
import ctypes.util
import json
import sys


class Host(c.Structure):
    _fields_ = [('structVersion', c.c_int), ('type', c.c_int), ('name', c.c_char_p),
                ('deviceCount', c.c_int), ('defaultInputDevice', c.c_int), ('defaultOutputDevice', c.c_int)]


class Device(c.Structure):
    _fields_ = [('structVersion', c.c_int), ('name', c.c_char_p), ('hostApi', c.c_int),
                ('maxInputChannels', c.c_int), ('maxOutputChannels', c.c_int),
                ('defaultLowInputLatency', c.c_double), ('defaultLowOutputLatency', c.c_double),
                ('defaultHighInputLatency', c.c_double), ('defaultHighOutputLatency', c.c_double),
                ('defaultSampleRate', c.c_double)]


def scan(path=None):
    path = path or ctypes.util.find_library('portaudio')
    if not path:
        raise RuntimeError('PortAudio library not found; provide --library for an installed trusted library')
    pa = c.CDLL(path)
    for name in ('Pa_Initialize', 'Pa_Terminate', 'Pa_GetHostApiCount', 'Pa_GetDeviceCount'):
        f = getattr(pa, name)
        f.argtypes, f.restype = [], c.c_int
    pa.Pa_GetHostApiInfo.argtypes, pa.Pa_GetHostApiInfo.restype = [c.c_int], c.POINTER(Host)
    pa.Pa_GetDeviceInfo.argtypes, pa.Pa_GetDeviceInfo.restype = [c.c_int], c.POINTER(Device)
    pa.Pa_GetErrorText.argtypes, pa.Pa_GetErrorText.restype = [c.c_int], c.c_char_p
    pa.Pa_GetVersionText.argtypes, pa.Pa_GetVersionText.restype = [], c.c_char_p
    def checked(n):
        if n < 0:
            raise RuntimeError(pa.Pa_GetErrorText(n).decode('utf-8', 'replace'))
        return n
    def name(s):
        return s.decode('utf-8', 'replace') if s else ''
    checked(pa.Pa_Initialize())
    try:
        hosts = []
        for i in range(checked(pa.Pa_GetHostApiCount())):
            h = pa.Pa_GetHostApiInfo(i).contents
            hosts.append({'index': i, 'name': name(h.name), 'type': h.type, 'device_count': h.deviceCount})
        devices = []
        for i in range(checked(pa.Pa_GetDeviceCount())):
            d = pa.Pa_GetDeviceInfo(i).contents
            devices.append({'index': i, 'name': name(d.name), 'host': d.hostApi, 'inputs': d.maxInputChannels,
                            'outputs': d.maxOutputChannels, 'default_rate': d.defaultSampleRate})
        return {'library': name(pa.Pa_GetVersionText()), 'hosts': hosts, 'devices': devices,
                'note': 'Enumeration only. No stream opened; no latency or driver stability verified.'}
    finally:
        checked(pa.Pa_Terminate())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library')
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.library), indent=2))
    except (RuntimeError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
