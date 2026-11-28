import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from bridge import Prepared, float_wav, ws, cs
from arrangement_export import export
from eq_alternative import stage_eq
from workflow import catalog
from placement import attach, origin
from slice import encode
from wav_import import wav_channels

LIB = Path(sys.argv.pop(1)).resolve()


class Checks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.store = ws.ar.Store(Path(folder.name)/'store')
        self.empty = ws.new(self.store)
        self.track = ws.reopen(self.store, self.empty)['tracks'][0]['id']
        self.key = ws.change(self.store, self.empty, 'import', track_id=self.track,
                             data=encode([1000, 2000, 3000, 4000]))

    def prepared(self, key=None, capacity=8):
        p = Prepared(self.store, key or self.key, LIB, capacity); self.addCleanup(p.close); return p

    def test_transport_pinned_workspace(self):
        p = self.prepared()
        edited = ws.change(self.store, self.key, 'track_controls', self.track, volume=.5, pan=1)
        p.command('play'); ok,l,r=p.process(2)
        self.assertTrue(ok); self.assertEqual(l,r); self.assertEqual(l,[1000/32768,2000/32768])
        p.command('pause'); self.assertEqual(p.process(2)[1],[0,0]); self.assertEqual(p.status()['position'],2)
        p.command('seek',1); p.command('play'); self.assertEqual(p.process(4)[1],[2000/32768,3000/32768,4000/32768,0])
        q = self.prepared(edited); q.command('play'); _,l,r=q.process(2)
        self.assertEqual(l,[0,0]); self.assertEqual(r,[500/32768,1000/32768])

    def test_record_save_attach_and_replay(self):
        p = self.prepared(self.empty); p.command('record')
        _,l,r = p.process(4,[.1234567,-.2345678,.5,-1]); self.assertEqual(l+r,[0]*8)
        with self.assertRaises(ValueError): p.save_take()
        p.command('finish'); p.process(1); take = p.save_take(); self.assertEqual(take,p.save_take())
        state = cs.reopen(self.store,take)
        self.assertEqual(state['context'],self.empty)
        self.assertEqual(self.store.get('capture-originals',state['original'])[56:],struct.pack('<4f',.1234567,-.2345678,.5,-1))
        key,cid = attach(self.store,self.key,take,self.track,4)
        s = ws.reopen(self.store,key); a=ws.validate(self.store,s); clip=a['clips'][-1]
        self.assertEqual((clip['id'],clip['take'],clip['position']),(cid,take,4))
        self.assertEqual(origin(self.store,clip),state); self.assertEqual(s['parent'],self.key)
        q = self.prepared(key); q.command('seek',4); q.command('play')
        self.assertEqual(q.process(4)[1],[4045/32768,-7686/32768,.5,-1])
        self.assertEqual(len(ws.validate(self.store,ws.reopen(self.store,self.key))['clips']),1)

    def test_interrupted_take_and_reuse(self):
        p=self.prepared(); p.command('record'); p.command('play'); p.process(2,[.25,-.25])
        self.assertFalse(p.process(2,connected=False)[0]); self.assertEqual(p.status()['take'],'interrupted')
        take=p.save_take(); self.assertEqual(cs.reopen(self.store,take)['frames'],2)
        other=ws.new(self.store); tid=ws.reopen(self.store,other)['tracks'][0]['id']
        key,cid=attach(self.store,other,take,tid,0)
        key=ws.change(self.store,key,'split',cid,cut=1)
        key=ws.change(self.store,key,'duplicate',cid,position=2)
        for c in ws.validate(self.store,ws.reopen(self.store,key))['clips']:
            self.assertEqual(c['take'],take); self.assertEqual(origin(self.store,c)['context'],self.key)

    def test_queue_capacity_and_lifecycle(self):
        p=self.prepared()
        for _ in range(32):p.command('pause')
        with self.assertRaises(RuntimeError):p.command('play')
        p.process(1); p.command('record'); p.process(8,[.25]*8)
        self.assertEqual(p.status()['take'],'full'); self.assertEqual(cs.reopen(self.store,p.save_take())['frames'],8)
        p.close()
        with self.assertRaises(RuntimeError):p.status()

    def test_priority_stop_and_status(self):
        p = self.prepared(capacity=16)
        p.command('play'); p.command('record'); p.process(2,[.25,-.25])
        before = p.status()
        self.assertEqual((before['position'],before['captured'],before['playing']),(2,2,True))
        for _ in range(32): p.command('play')
        p.command('stop'); self.assertTrue(p.status()['stop_pending'])
        with self.assertRaises(RuntimeError): p.command('play')
        ok,l,r = p.process(2,[.5,.5]); self.assertTrue(ok); self.assertEqual(l+r,[0]*4)
        s = p.status()
        self.assertEqual((s['position'],s['captured'],s['take'],s['discarded']), (0,2,'finished',32))
        self.assertFalse(s['playing']); self.assertFalse(s['stop_pending'])
        self.assertEqual(cs.reopen(self.store,p.save_take())['frames'],2)
        p.command('play'); self.assertEqual(p.process(2)[1],[1000/32768,2000/32768])

    def test_quiesced_disconnect(self):
        p = self.prepared(); p.command('record'); p.process(2,[.25,-.25])
        p.disconnect_after_quiescence()
        s = p.status()
        self.assertEqual((s['take'],s['captured'],s['failed']),('interrupted',2,True))
        with self.assertRaises(RuntimeError): p.command('play')
        self.assertEqual(cs.reopen(self.store,p.save_take())['status'],'interrupted')

    def test_invalid_placement_and_missing_origin(self):
        take=cs.save(self.store,float_wav([.5]),self.empty,0,'finished')
        before=set((self.store.root/ws.KIND).iterdir())
        with self.assertRaises(ValueError):attach(self.store,self.key,take,'missing',0)
        with self.assertRaises(ValueError):attach(self.store,self.key,take,self.track,ws.ar.LIMIT)
        self.assertEqual(before,set((self.store.root/ws.KIND).iterdir()))
        key,_=attach(self.store,self.key,take,self.track,0)
        (self.store.root/'takes'/take).unlink()
        with self.assertRaises(FileNotFoundError):self.prepared(key)

    def test_live_effect_change_bypass_and_meters_preserve_position(self):
        key = ws.change(self.store, self.key, 'track_devices', self.track, operation='add', kind='gain')
        node = ws.reopen(self.store, key)['tracks'][0]['devices'][0]
        with self.prepared(key) as p:
            p.command('play')
            self.assertEqual(p.process(1)[1], [1000/32768])
            node['parameters']['gain_db'] = 6
            p.update_effect(self.track, 0, node)
            output = p.process(1)[1][0]
            self.assertAlmostEqual(output, 2000/32768 * 10**.3)
            self.assertEqual(p.status()['position'], 2)
            self.assertAlmostEqual(p.peaks(self.track)[0], 2000/32768, places=6)
            self.assertAlmostEqual(p.peaks(self.track)[1], output, places=6)
            node['bypassed'] = True
            p.update_effect(self.track, 0, node)
            p.command('stop')
            p.process(1)
            p.command('play')
            self.assertEqual(p.process(1)[1], [1000/32768])

    def test_separate_tracks_and_live_eq_and_compression_at_44100(self):
        loud = ws.change(self.store, self.empty, 'import', track_id=self.track,
                         data=encode([12000, -12000]*600))
        key = ws.change(self.store, loud, 'add_track', name='Other')
        second = ws.reopen(self.store, key)['tracks'][-1]['id']
        key = ws.change(self.store, key, 'import', track_id=second, data=encode([1000]*1200))
        for kind in ('high_shelf', 'compressor'):
            key = ws.change(self.store, key, 'track_devices', self.track, operation='add', kind=kind)
        state = ws.reopen(self.store, key)
        shelf, compressor = state['tracks'][0]['devices']
        with Prepared(self.store, key, LIB, rate=44100) as p:
            p.command('play')
            p.process(120)
            dry, wet = p.peaks(self.track)
            self.assertAlmostEqual(dry, wet, places=5)
            shelf['parameters']['shelf_db'] = 6
            p.update_effect(self.track, 0, shelf)
            p.process(120)
            self.assertGreater(p.peaks(self.track)[1], dry*1.4)
            self.assertAlmostEqual(p.gain_reduction(self.track), 0)
            compressor['parameters']['threshold_db'] = -30
            p.update_effect(self.track, 1, compressor)
            p.process(256)
            self.assertLess(p.peaks(self.track)[1], dry)
            self.assertGreater(p.gain_reduction(self.track), 6)
            self.assertAlmostEqual(p.gain_reduction(second), 0)
            self.assertAlmostEqual(p.peaks(second)[0], p.peaks(second)[1], places=5)
            state['tracks'][0]['mute'] = True
            p.update_mix(state)
            self.assertAlmostEqual(p.process(1)[1][0], 1000/32768, places=5)

    def test_eq_audition_stays_out_of_history_and_export_until_saved(self):
        key = ws.change(self.store, self.empty, 'track_devices', self.track,
                        operation='add', kind='high_shelf')
        source = ws.reopen(self.store, key)['tracks'][0]['devices'][0]
        key = ws.change(self.store, key, 'track_devices', self.track, operation='update',
                        device_id=source['id'], parameters={'shelf_db': 8}, bypassed=False)
        key = ws.change(self.store, key, 'add_track', name='Vocal')
        target = ws.reopen(self.store, key)['tracks'][1]['id']
        key = ws.change(self.store, key, 'import', track_id=target, data=encode([8000, -8000] * 128))
        folder = self.store.root / ws.KIND
        before = set(folder.iterdir())
        candidate = stage_eq(self.store, key, source['id'], target)
        self.assertEqual(set(folder.iterdir()), before)
        self.assertNotEqual(candidate.device['id'], source['id'])
        self.assertEqual(candidate.device['parameters'], {'shelf_db': 8})
        with self.prepared(key) as player:
            player.command('play')
            self.assertEqual(player.process(4)[1], [8000/32768, -8000/32768] * 2)
            candidate.audition(player, True)
            self.assertGreater(player.process(4)[1][0], 8000/32768)
            self.assertEqual(player.status()['position'], 8)
            path = self.store.root / 'original.wav'
            export(self.store, key, LIB, path)
            with wave.open(str(path), 'rb') as wav:
                self.assertEqual(struct.unpack('<hhhh', wav.readframes(2)), (8000, 8000, -8000, -8000))
            candidate.audition(player, False)
            self.assertEqual(player.process(4)[1], [8000/32768, -8000/32768] * 2)
            self.assertEqual(player.status()['position'], 12)
        self.assertEqual(set(folder.iterdir()), before)
        self.assertFalse(ws.reopen(self.store, key)['tracks'][1]['devices'])
        saved = candidate.save(self.store)
        reopened = ws.reopen(self.store, saved)
        self.assertEqual(reopened['parent'], key)
        self.assertEqual(reopened['alternative']['source_device'], source['id'])
        self.assertEqual(reopened['tracks'][1]['devices'], [candidate.device])
        self.assertEqual(reopened['tracks'][0], ws.reopen(self.store, key)['tracks'][0])
        self.assertTrue({key, saved} <= {row[0] for row in catalog(self.store)[0]})
        with self.prepared(saved) as player:
            player.command('play')
            self.assertGreater(player.process(2)[1][0], 8000/32768)
        with self.assertRaises(ValueError):
            stage_eq(self.store, key, source['id'], self.track)

    def test_stereo_import_preserves_channels_and_original_at_different_device_rates(self):
        fmt = struct.pack('<HHIIHH', 1, 2, 44100, 44100*6, 6, 24)
        samples = (0x200000, -0x400000)
        frame = b''.join(sample.to_bytes(3, 'little', signed=True) for sample in samples)
        data = frame * 441
        chunks = b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(data)) + data
        original = b'RIFF' + struct.pack('<I', len(chunks)+4) + b'WAVE' + chunks
        left, right = wav_channels(original)
        key = ws.change(self.store, self.empty, 'import', track_id=self.track, data=left,
                        right_data=right, original=original)
        state = ws.reopen(self.store, key)
        clip = ws.ar.reopen(self.store, state['arrangement'])['clips'][0]
        self.assertEqual(clip['length'], 480)
        self.assertEqual(self.store.get('source-imports', clip['source_import']), original)
        self.assertEqual(ws.waveform(self.store, clip, 1), [(-.5, .25)])
        for rate in (44100, 48000):
            with Prepared(self.store, key, LIB, rate=rate) as player:
                player.command('play')
                self.assertEqual(player.process(3), (True, [.25]*3, [-.5]*3))
        path = self.store.root / 'stereo.wav'
        self.assertEqual(export(self.store, key, LIB, path)['frames'], 480)
        with wave.open(str(path), 'rb') as wav:
            self.assertEqual(struct.unpack('<hh', wav.readframes(1)), (8192, -16384))

    def test_float_wav_import_handles_values_and_errors(self):
        converted, = wav_channels(float_wav([.5, -.25, 1.5]))
        self.assertEqual(ws.ar.audio(converted), [16384, -8192, 32767])
        with self.assertRaisesRegex(ValueError, 'non-finite'):
            wav_channels(float_wav([float('nan')]))
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            wav_channels(float_wav([.5])[:-1])

    def test_export_matches_saved_playback_effects_and_mix_across_blocks(self):
        source = encode([12000, -14000, 13000, -6000] * 1100)
        key = ws.change(self.store, self.empty, 'import', track_id=self.track, data=source)
        key = ws.change(self.store, key, 'add_track', name='Other')
        second = ws.reopen(self.store, key)['tracks'][-1]['id']
        key = ws.change(self.store, key, 'import', track_id=second, data=encode([32000] * 128), position=25)
        for kind, parameter, value, bypassed in (
            ('high_shelf', 'shelf_db', 6, False),
            ('gain', 'gain_db', 12, True),
            ('compressor', 'threshold_db', -18, False),
        ):
            key = ws.change(self.store, key, 'track_devices', self.track, operation='add', kind=kind)
            node = ws.reopen(self.store, key)['tracks'][0]['devices'][-1]
            key = ws.change(self.store, key, 'track_devices', self.track, operation='update',
                            device_id=node['id'], parameters={parameter: value}, bypassed=bypassed)
        key = ws.change(self.store, key, 'track_controls', self.track, pan=.75, volume=.7, solo=True)
        path = self.store.root / 'wet.wav'
        self.assertEqual(export(self.store, key, LIB, path)['frames'], 4400)
        expected = []
        with self.prepared(key) as player:
            player.command('play')
            # Exercise a callback size that differs from the offline block size.
            for start in range(0, 4400, 127):
                ok, left, right = player.process(min(127, 4400-start))
                self.assertTrue(ok)
                expected.extend(zip(left, right))
        with wave.open(str(path), 'rb') as wav:
            self.assertEqual((wav.getnchannels(), wav.getframerate(), wav.getsampwidth()), (2, 48000, 2))
            samples = list(struct.iter_unpack('<hh', wav.readframes(wav.getnframes())))
        self.assertEqual(len(samples), len(expected))
        for pcm, signal in zip(samples, expected):
            self.assertAlmostEqual(pcm[0] / 32768, signal[0], delta=1 / 32768)
            self.assertAlmostEqual(pcm[1] / 32768, signal[1], delta=1 / 32768)
        self.assertTrue(all(left != right for left, right in samples))
        self.assertEqual(self.store.get('media', ws.ar.reopen(self.store,
            ws.reopen(self.store, key)['arrangement'])['clips'][0]['media']), source)

    def test_export_reports_clipping_and_protects_existing_file(self):
        key = ws.change(self.store, self.empty, 'import', track_id=self.track,
                        data=encode([24000, -24000]))
        key = ws.change(self.store, key, 'track_devices', self.track, operation='add', kind='gain')
        node = ws.reopen(self.store, key)['tracks'][0]['devices'][0]
        key = ws.change(self.store, key, 'track_devices', self.track, operation='update',
                        device_id=node['id'], parameters={'gain_db': 12}, bypassed=False)
        path = self.store.root / 'clipped.wav'
        self.assertEqual(export(self.store, key, LIB, path)['clipped_channel_samples'], 4)
        with wave.open(str(path), 'rb') as wav:
            self.assertEqual(struct.unpack('<hhhh', wav.readframes(2)), (32767, 32767, -32768, -32768))
        original = path.read_bytes()
        with self.assertRaises(FileExistsError):
            export(self.store, self.key, LIB, path)
        self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__': unittest.main()
