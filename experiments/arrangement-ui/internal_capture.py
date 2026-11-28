"""Device-free arrangement-mix capture for the Windows experiment."""

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'session-io'))

from arrangement_export import export
from wav_import import wav_channels
import workspace as ws


@dataclass(frozen=True)
class InternalMix:
    workspace: str
    original: bytes
    channels: tuple[bytes, bytes]
    frames: int
    clipped_channel_samples: int


def render_mix(store, key, library):
    """Render one saved workspace without opening an audio device."""
    state = ws.reopen(store, key)
    arrangement = ws.validate(store, state)
    if not arrangement['clips']:
        raise ValueError('Add audio to the arrangement before capturing its internal mix')
    with TemporaryDirectory(prefix='music-internal-capture-') as folder:
        path = Path(folder) / 'arrangement-mix.wav'
        report = export(store, key, library, path)
        original = path.read_bytes()
    channels = wav_channels(original)
    if len(channels) != 2 or report['frames'] < 1:
        raise ValueError('The internal mix renderer did not produce stereo audio')
    return InternalMix(key, original, channels, report['frames'], report['clipped_channel_samples'])


def place_mix(store, capture):
    """Create a muted audio track so capturing a mix cannot double its playback."""
    state = ws.reopen(store, capture.workspace)
    if len(state['tracks']) >= 16:
        raise ValueError('Remove a track before capturing an internal mix')
    used = {track['name'] for track in state['tracks']}
    number = next(index for index in range(1, 17) if f'Internal Mix {index}' not in used)
    key = ws.change(store, capture.workspace, 'add_track', name=f'Internal Mix {number}', kind='audio')
    track = ws.reopen(store, key)['tracks'][-1]['id']
    key = ws.change(store, key, 'track_controls', track, mute=True)
    original = store.put('internal-captures', capture.original)
    metadata = {'kind': 'arrangement-mix', 'workspace': capture.workspace,
                'original': original, 'frames': capture.frames}
    before = {clip['id'] for clip in ws.validate(store, ws.reopen(store, key))['clips']}
    key = ws.change(store, key, 'import', track_id=track, data=capture.channels[0],
                    right_data=capture.channels[1], internal_capture=metadata)
    clips = ws.validate(store, ws.reopen(store, key))['clips']
    clip = next(clip['id'] for clip in clips if clip['id'] not in before)
    return key, track, clip
