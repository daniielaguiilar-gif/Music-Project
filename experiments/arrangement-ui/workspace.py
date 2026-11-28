"""Experimental track workspace over immutable audio arrangement snapshots."""
import copy
import json
import math
import re
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'audio-arrangement'))
import arrangement as ar
from devices import edit_chain, process_chain, validate_chain

from midi_regions import length_in_frames

TRACK_COLORS = ('#4a7f9c', '#597cb4', '#846bae', '#ab697d', '#a8774c', '#428677')
COLOR_NAMES = ('Ocean', 'Blue', 'Violet', 'Rose', 'Amber', 'Jade')
KIND = 'track-workspaces'


def valid_track_color(color):
    return isinstance(color, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', color) is not None


def commit(store, s):
    validate(store, s)
    return store.put(KIND, ar.canonical(s))


def reopen(store, key):
    s = json.loads(store.get(KIND, key))
    validate(store, s)
    return s


def validate(store, s):
    a = ar.reopen(store, s['arrangement'])
    if 'alternative' in s:
        info = s['alternative']
        if (not isinstance(info, dict) or not isinstance(info.get('base'), str)
                or re.fullmatch(r'[0-9a-f]{64}', info['base']) is None
                or not isinstance(info.get('label'), str) or not info['label']):
            raise ValueError('Invalid alternative provenance')
    tracks = s['tracks']
    ids = {t['id'] for t in tracks}
    if not 0 <= len(tracks) <= 16 or len(ids) != len(tracks):
        raise ValueError('invalid tracks')
    tempo = s.get('tempo', 120)
    if type(tempo) is not int or not 30 <= tempo <= 300:
        raise ValueError('Tempo must be between 30 and 300 BPM')
    midi = s.get('midi_clips', [])
    clip_ids = {clip['id'] for clip in a['clips']}
    for clip in midi:
        if (clip['id'] in clip_ids or clip['track_id'] not in ids
                or not isinstance(clip['name'], str) or not clip['name']
                or not isinstance(clip['media'], str) or len(clip['media']) != 64
                or any(char not in '0123456789abcdef' for char in clip['media'])):
            raise ValueError('Invalid MIDI region')
        ar.integer(clip['length'], 1, ar.LIMIT)
        ar.integer(clip['position'], 0, ar.LIMIT - clip['length'])
        if 'origin' in clip:
            origin = clip['origin']
            if (not isinstance(origin, dict) or origin.get('kind') != 'playground-step-sketch'
                    or type(origin.get('tempo')) is not int or not 30 <= origin['tempo'] <= 300
                    or not isinstance(origin.get('steps'), list)):
                raise ValueError('Invalid MIDI region origin')
            seen_steps = set()
            for step in origin['steps']:
                if (not isinstance(step, list) or len(step) != 2
                        or type(step[0]) is not int or type(step[1]) is not int
                        or not 1 <= step[0] <= 3 or not 1 <= step[1] <= 16
                        or tuple(step) in seen_steps):
                    raise ValueError('Invalid Playground step origin')
                seen_steps.add(tuple(step))
        clip_ids.add(clip['id'])
    device_ids = set()
    for t in tracks:
        if t.get('type', 'audio') not in ('audio', 'midi'):
            raise ValueError('Unknown track type')
        if not valid_track_color(t.get('color', TRACK_COLORS[0])):
            raise ValueError('Unknown track color')
        found = validate_chain(t.get('devices', []))
        if not device_ids.isdisjoint(found):
            raise ValueError('Duplicate device ID across tracks')
        device_ids.update(found)
        if not isinstance(t['id'], str) or not t['id'] or not isinstance(t['name'], str) or not t['name']:
            raise ValueError('invalid track identity')
        for field, low, high in [('volume', 0, 1), ('pan', -1, 1)]:
            v = t[field]
            if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
                raise ValueError('invalid track control')
        if type(t['mute']) is not bool or type(t['solo']) is not bool:
            raise ValueError('invalid track switch')
    if set(s['membership']) != {c['id'] for c in a['clips']} or not set(s['membership'].values()) <= ids:
        raise ValueError('invalid track membership')
    return a


def new(store):
    s = {'arrangement': ar.new(store), 'parent': None, 'tracks': [], 'membership': {}}
    s['tracks'].append(track('Audio 1'))
    return commit(store, s)


def track(name, kind='audio'):
    return {'id': uuid.uuid4().hex, 'name': name, 'type': kind, 'volume': 1.0, 'pan': 0.0, 'mute': False, 'solo': False, 'devices': []}


def change(store, key, action, target=None, **v):
    s = copy.deepcopy(reopen(store, key))
    s['parent'] = key
    if action == 'add_track':
        s['tracks'].append(track(v['name'], v.get('kind', 'audio')))
    elif action == 'remove_track':
        if target not in {t['id'] for t in s['tracks']}:
            raise ValueError('Select a track to remove')
        s['tracks'] = [t for t in s['tracks'] if t['id'] != target]
        a = ar.reopen(store, s['arrangement'])
        removed = {cid for cid, track_id in s['membership'].items() if track_id == target}
        if removed:
            a['parent'] = s['arrangement']
            a['clips'] = [clip for clip in a['clips'] if clip['id'] not in removed]
            s['arrangement'] = ar.commit(store, a)
            s['membership'] = {cid: tid for cid, tid in s['membership'].items() if cid not in removed}
        if 'midi_clips' in s:
            s['midi_clips'] = [clip for clip in s['midi_clips'] if clip['track_id'] != target]
    elif action == 'tempo':
        s['tempo'] = v['bpm']
    elif action == 'import_midi':
        length = length_in_frames(v['data'], ar.RATE)
        ar.integer(length, 1, ar.LIMIT)
        ar.integer(v['position'], 0, ar.LIMIT - length)
        if v['track_id'] not in {t['id'] for t in s['tracks']}:
            raise ValueError('Select a track before importing MIDI')
        clip = {'id': uuid.uuid4().hex, 'media': store.put('midi-media', v['data']),
                'name': v['name'], 'track_id': v['track_id'], 'length': length, 'position': v['position']}
        if 'origin' in v:
            clip['origin'] = v['origin']
        s.setdefault('midi_clips', []).append(clip)
    elif target and any(clip['id'] == target for clip in s.get('midi_clips', [])):
        clip = next(clip for clip in s['midi_clips'] if clip['id'] == target)
        if action == 'move':
            clip['position'] = v['position']
        elif action == 'duplicate':
            s['midi_clips'].append({**clip, 'id': uuid.uuid4().hex, 'position': v['position']})
        elif action == 'assign':
            clip['track_id'] = v['track_id']
        elif action == 'remove':
            s['midi_clips'].remove(clip)
        else:
            raise ValueError('This edit currently applies to audio clips')
    elif action == 'track_controls':
        t = next(t for t in s['tracks'] if t['id'] == target)
        if not set(v) <= {'volume', 'pan', 'mute', 'solo', 'color'}:
            raise ValueError('unknown track control')
        t.update(v)
    elif action == 'track_devices':
        track_state = next((track for track in s['tracks'] if track['id'] == target), None)
        if track_state is None:
            raise ValueError('Unknown track')
        edit_chain(track_state.setdefault('devices', []), **v)
    elif action == 'track_volumes':
        volumes = v['volumes']
        if not set(volumes) <= {t['id'] for t in s['tracks']}:
            raise ValueError('unknown track')
        for t in s['tracks']:
            if t['id'] in volumes:
                t['volume'] = volumes[t['id']]
    elif action == 'assign':
        s['membership'][target] = v['track_id']
    else:
        before = {c['id'] for c in ar.reopen(store, s['arrangement'])['clips']}
        destination = v.pop('track_id', None) if action == 'import' else s['membership'].get(target)
        s['arrangement'] = ar.edit(store, s['arrangement'], action, target, **v)
        after = {c['id'] for c in ar.reopen(store, s['arrangement'])['clips']}
        for cid in after - before:
            s['membership'][cid] = destination
        for cid in before - after:
            del s['membership'][cid]
    return commit(store, s)


def waveform(store, clip, bins=96):
    start = clip['offset']
    channels = [ar.audio(store.get('media', source))[start:start + clip['length']]
                for source in (clip['media'], clip.get('right_media')) if source is not None]
    count = min(clip['length'], max(1, min(512, bins)))
    peaks = []
    for i in range(count):
        parts = [samples[i*len(samples)//count:(i+1)*len(samples)//count] for samples in channels]
        peaks.append((min(map(min, parts))/32768, max(map(max, parts))/32768))
    return peaks


def mix_gains(track, any_solo):
    gain = 0 if track['mute'] or (any_solo and not track['solo']) else track['volume']
    return gain * (1 - max(0, track['pan'])), gain * (1 + min(0, track['pan']))


def effective(store, key):
    s = reopen(store, key)
    a = validate(store, s)
    tracks = {t['id']: t for t in s['tracks']}
    solo = any(t['solo'] for t in tracks.values())
    for c in a['clips']:
        left, right = mix_gains(tracks[s['membership'][c['id']]], solo)
        c['left'] *= left
        c['right'] *= right
    a['parent'] = s['arrangement']
    return a


def export(store, key, worker, path):
    # Render-only derived arrangement snapshot; workspace head is unchanged.
    derived = ar.commit(store, effective(store, key))
    report = ar.render(store, derived, worker, path)
    report['workspace'] = key
    return report


def preview_track(store, key, track_id):
    """Render a pinned track mono and pre-fader for an offline device comparison."""
    s = reopen(store, key)
    track_state = next((track for track in s['tracks'] if track['id'] == track_id), None)
    if track_state is None:
        raise ValueError('Unknown track')
    arrangement = ar.reopen(store, s['arrangement'])
    clips = [clip for clip in arrangement['clips'] if s['membership'][clip['id']] == track_id]
    if not clips:
        raise ValueError('Put an audio clip on this track to render a preview')
    dry = [0.0] * max(clip['position'] + clip['length'] for clip in clips)
    sources = {}
    for clip in ar.channel_placements(clips):
        media = clip['media']
        if media not in sources:
            sources[media] = ar.audio(store.get('media', media))
        start = clip['offset']
        gain = (clip['left'] + clip['right']) / 65536
        for index, sample in enumerate(sources[media][start:start + clip['length']], clip['position']):
            dry[index] += sample * gain
    return dry, process_chain(dry, track_state.get('devices', []))
