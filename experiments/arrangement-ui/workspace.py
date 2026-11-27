"""Experimental track workspace over immutable audio arrangement snapshots."""
import copy
import json
import math
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'audio-arrangement'))
import arrangement as ar

KIND = 'track-workspaces'


def commit(store, s):
    validate(store, s)
    return store.put(KIND, ar.canonical(s))


def reopen(store, key):
    s = json.loads(store.get(KIND, key))
    validate(store, s)
    return s


def validate(store, s):
    a = ar.reopen(store, s['arrangement'])
    tracks = s['tracks']
    ids = {t['id'] for t in tracks}
    if not 1 <= len(tracks) <= 16 or len(ids) != len(tracks):
        raise ValueError('invalid tracks')
    for t in tracks:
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


def track(name):
    return {'id': uuid.uuid4().hex, 'name': name, 'volume': 1.0, 'pan': 0.0, 'mute': False, 'solo': False}


def change(store, key, action, target=None, **v):
    s = copy.deepcopy(reopen(store, key))
    s['parent'] = key
    if action == 'add_track':
        s['tracks'].append(track(v['name']))
    elif action == 'track_controls':
        t = next(t for t in s['tracks'] if t['id'] == target)
        if not set(v) <= {'volume', 'pan', 'mute', 'solo'}:
            raise ValueError('unknown track control')
        t.update(v)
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
    samples = ar.audio(store.get('media', clip['media']))
    samples = samples[clip['offset']:clip['offset'] + clip['length']]
    count = min(len(samples), max(1, min(512, bins)))
    return [(min(part)/32768, max(part)/32768) for i in range(count)
            for part in [samples[i*len(samples)//count:(i+1)*len(samples)//count]]]


def effective(store, key):
    s = reopen(store, key)
    a = validate(store, s)
    tracks = {t['id']: t for t in s['tracks']}
    solo = any(t['solo'] for t in tracks.values())
    for c in a['clips']:
        t = tracks[s['membership'][c['id']]]
        gain = 0 if t['mute'] or (solo and not t['solo']) else t['volume']
        c['left'] *= gain * (1 - max(0, t['pan']))
        c['right'] *= gain * (1 + min(0, t['pan']))
    a['parent'] = s['arrangement']
    return a


def export(store, key, worker, path):
    # Render-only derived arrangement snapshot; workspace head is unchanged.
    derived = ar.commit(store, effective(store, key))
    report = ar.render(store, derived, worker, path)
    report['workspace'] = key
    return report
