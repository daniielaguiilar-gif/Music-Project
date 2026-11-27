"""Reusable Windows microphone, WASAPI loopback, and camera capture."""
from dataclasses import dataclass
from pathlib import Path
import subprocess
from queue import Empty, Full, Queue
import threading
import wave

NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


@dataclass(frozen=True)
class AudioEndpoint:
    index: int
    name: str
    loopback: bool
    channels: int
    rate: int


def audio_endpoints():
    import pyaudiowpatch as pa

    with pa.PyAudio() as audio:
        host = audio.get_host_api_info_by_type(pa.paWASAPI)['index']
        inputs = []
        for index in range(audio.get_device_count()):
            device = audio.get_device_info_by_index(index)
            if device['hostApi'] == host and device['maxInputChannels'] > 0:
                inputs.append(AudioEndpoint(index, device['name'], bool(device.get('isLoopbackDevice')),
                              int(device['maxInputChannels']), int(round(device['defaultSampleRate']))))
        return inputs


def record_audio(endpoint, path, stop, started, limit_seconds):
    import pyaudiowpatch as pa

    pending = Queue(maxsize=64)
    lost = threading.Event()

    def received(data, _frames, _time, flags):
        if flags & pa.paInputOverflow:
            lost.set()
        try:
            if data:
                pending.put_nowait(data)
                started.set()
        except Full:
            lost.set()
        return None, pa.paContinue

    with pa.PyAudio() as audio, wave.open(str(path), 'wb') as output:
        actual = audio.get_device_info_by_index(endpoint.index)
        if actual['name'] != endpoint.name or bool(actual.get('isLoopbackDevice')) != endpoint.loopback:
            raise RuntimeError('Windows audio devices changed. Scan and select the source again.')
        output.setparams((endpoint.channels, 2, endpoint.rate, 0, 'NONE', 'not compressed'))
        stream = audio.open(format=pa.paInt16, channels=endpoint.channels, rate=endpoint.rate,
                            input=True, input_device_index=endpoint.index, frames_per_buffer=512,
                            stream_callback=received, start=False)
        frames = 0
        maximum = endpoint.rate * limit_seconds
        width = 2 * endpoint.channels

        def write(block):
            nonlocal frames
            usable = min(maximum - frames, len(block) // width)
            if usable > 0:
                output.writeframesraw(block[:usable * width])
                frames += usable

        try:
            stream.start_stream()
            while frames < maximum and not stop.is_set() and stream.is_active():
                try:
                    write(pending.get(timeout=.1))
                except Empty:
                    continue
        finally:
            try:
                if stream.is_active():
                    stream.stop_stream()
            finally:
                stream.close()
        while not pending.empty() and frames < maximum:
            write(pending.get_nowait())
    if not frames:
        raise RuntimeError('No audio arrived. Check the selected source and start playback or speak into the microphone.')
    return f'{frames / endpoint.rate:.2f} s · {endpoint.rate} Hz · {endpoint.channels} ch' + (' · input blocks dropped' if lost.is_set() else '')


def video_devices(helper):
    result = subprocess.run([str(helper), 'list'], capture_output=True, encoding='utf-8',
                            errors='replace', timeout=10, creationflags=NO_WINDOW)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Camera discovery failed')
    devices = {'video': [], 'audio': []}
    for line in result.stdout.splitlines():
        fields = line.split('\t', 2)
        if len(fields) == 3 and fields[0] in devices:
            devices[fields[0]].append((fields[1], fields[2]))
    return devices


def record_video(helper, path, video, microphone, stop, started, limit_seconds):
    import time

    process = subprocess.Popen([str(helper), 'record', str(path), video, microphone or '-'],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
    try:
        # A reader thread allows timeouts during Windows camera initialization.
        def readiness():
            if process.stdout.readline().strip() == 'Recording':
                started.set()

        reader = threading.Thread(target=readiness, daemon=True)
        reader.start()
        deadline = time.monotonic() + 20
        while not started.is_set() and process.poll() is None:
            if stop.wait(.05) or time.monotonic() >= deadline:
                raise RuntimeError('Camera did not start. Check camera permissions and other apps using it.')
        if started.is_set():
            until = time.monotonic() + limit_seconds
            while process.poll() is None and not stop.wait(.1) and time.monotonic() < until:
                pass
        if process.poll() is None:
            process.stdin.write('\n')
            process.stdin.flush()
        process.wait(timeout=20)
        if process.returncode or not path.is_file() or not path.stat().st_size:
            raise RuntimeError(process.stderr.read().strip() or 'Video capture produced no file')
        return 'Video saved with microphone' if microphone else 'Video saved without audio'
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        for stream in (process.stdin, process.stdout, process.stderr):
            stream.close()


def duration_ms(path, helper):
    if path.suffix.lower() == '.wav':
        try:
            with wave.open(str(path), 'rb') as audio:
                return audio.getnframes() * 1000 // audio.getframerate()
        except wave.Error:
            # The ASIO recorder writes an IEEE float WAV, which older Python wave readers reject.
            if path.stat().st_size <= 48000 * 30 * 4 + 56:
                from capture_store import decode_capture
                try:
                    rate, samples = decode_capture(path.read_bytes())
                    return len(samples) * 1000 // rate
                except ValueError:
                    pass
    result = subprocess.run([str(helper), 'duration', str(path)], capture_output=True,
                            text=True, timeout=10, creationflags=NO_WINDOW)
    if result.returncode or not result.stdout.strip().isdigit():
        return 0
    return int(result.stdout.strip())


def timeline_audio(path):
    """Convert a Windows capture to the arrangement's existing mono WAV format."""
    from array import array
    from sample_rate import TIMELINE_RATE, resample
    from slice import encode

    with wave.open(str(path), 'rb') as stream:
        rate, channels = stream.getframerate(), stream.getnchannels()
        if stream.getsampwidth() != 2 or stream.getnframes() > 30 * rate:
            raise ValueError('Arrangement capture requires 16-bit audio up to 30 seconds')
        values = array('h', stream.readframes(stream.getnframes()))
    mono = [sum(values[index:index+channels]) / channels for index in range(0, len(values), channels)]
    return encode(resample(mono, rate, TIMELINE_RATE), TIMELINE_RATE)


def waveform_peaks(path, bins=240):
    """Read a bounded WAV preview. The original audio remains untouched."""
    from array import array

    try:
        with wave.open(str(path), 'rb') as audio:
            channels, frames, width = audio.getnchannels(), audio.getnframes(), audio.getsampwidth()
            if width != 2 or not frames:
                return []
            count = min(bins, frames)
            peaks = []
            for index in range(count):
                start, end = index * frames // count, (index + 1) * frames // count
                audio.setpos(start)
                values = array('h', audio.readframes(min(1024, end - start)))
                peaks.append(max(map(abs, values), default=0) / 32768)
            return peaks
    except (OSError, wave.Error, EOFError):
        if path.stat().st_size <= 48000 * 30 * 4 + 56:
            from capture_store import samples
            try:
                values = samples(path.read_bytes())
            except ValueError:
                return []
            count = min(bins, len(values))
            return [max(map(abs, values[index * len(values) // count:(index + 1) * len(values) // count]))
                    for index in range(count)]
        return []
