"""A transient copy of a saved EQ and its source/target provenance."""
from copy import deepcopy
from dataclasses import dataclass
from uuid import uuid4

import workspace as ws
from devices import validate_chain

EQ_TYPES = ('high_shelf', 'model12_high_eq')


@dataclass(frozen=True)
class EqAlternative:
    base: str
    source_track: str
    source_device: str
    target_track: str
    slot: int
    device: dict
    label: str

    def audition(self, transport, enabled):
        if transport.key != self.base or not transport.live_graph:
            raise ValueError('The prepared audio session does not match this EQ alternative')
        transport.update_effect(self.target_track, self.slot,
                                {**self.device, 'bypassed': self.device['bypassed'] or not enabled})

    def save(self, store):
        state = ws.reopen(store, self.base)
        target = next(track for track in state['tracks'] if track['id'] == self.target_track)
        target.setdefault('devices', []).append(deepcopy(self.device))
        state['parent'] = self.base
        state['alternative'] = {
            'base': self.base, 'label': self.label, 'source_track': self.source_track,
            'source_device': self.source_device, 'target_track': self.target_track,
            'device': self.device['id'],
        }
        return ws.commit(store, state)


def stage_eq(store, base, source_device, target_track):
    state = ws.reopen(store, base)
    source = next(((track, device) for track in state['tracks']
                   for device in track.get('devices', []) if device['id'] == source_device), None)
    target = next((track for track in state['tracks'] if track['id'] == target_track), None)
    if not source or source[1]['type'] not in EQ_TYPES:
        raise ValueError('Choose a saved high-shelf EQ in Library')
    if not target or target['id'] == source[0]['id'] or target.get('type', 'audio') != 'audio':
        raise ValueError('Choose a different audio track')
    chain = target.get('devices', [])
    copied = deepcopy(source[1])
    copied['id'] = uuid4().hex
    validate_chain([*chain, copied])
    return EqAlternative(base, source[0]['id'], source_device, target_track, len(chain), copied,
                         f'EQ on {target["name"]}')
