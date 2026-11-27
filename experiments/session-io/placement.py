"""Explicit take placement with a pinned creation workspace. No device access."""
import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'arrangement-ui'))
import workspace as ws
import capture_store as cs
from sample_rate import convert_frames


def origin(store, clip):
    """Resolve exact take, original workspace and bytes; never infer origin from equal audio."""
    take = cs.reopen(store, clip['take'])
    ws.reopen(store, take['context'])
    if clip['media'] != take['pcm16']:
        raise ValueError('take/clip media mismatch')
    return take


def attach(store, key, take_key, track_id, position):
    """Place a saved take in a chosen track, preserving its independent source identity."""
    take = cs.reopen(store, take_key)
    ws.reopen(store, take['context'])
    s = ws.reopen(store, key)
    a = ws.validate(store, s)
    if track_id not in {t['id'] for t in s['tracks']}:
        raise ValueError('unknown track')
    if not take['frames']:
        raise ValueError('empty take cannot be placed')
    length = max(1, convert_frames(take['frames'], take['rate'], cs.RATE))
    ws.ar.integer(position, 0, ws.ar.LIMIT - length)
    cid = uuid.uuid4().hex
    a['parent'] = s['arrangement']
    a['clips'].append({'id': cid, 'media': take['pcm16'], 'take': take_key,
                       'offset': 0, 'length': length, 'position': position,
                       'left': 1.0, 'right': 1.0})
    s['arrangement'] = ws.ar.commit(store, a)
    s['membership'][cid] = track_id
    s['parent'] = key
    return ws.commit(store, s), cid
