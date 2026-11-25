import sys
import tempfile
import time
import tkinter as tk
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from workflow import WorkflowEditor, PeakCache, catalog, ws, ar
from slice import encode

WORKER = Path(sys.argv.pop(1)).resolve()


class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name); self.store = ar.Store(self.path/'store')
        self.empty = ws.new(self.store); tid = ws.reopen(self.store,self.empty)['tracks'][0]['id']
        self.key = ws.change(self.store,self.empty,'import',track_id=tid,data=encode([500,-1000,2000,-3000]*3000))
        self.clip = next(iter(ws.reopen(self.store,self.key)['membership']))

    def test_catalog(self):
        a = ws.change(self.store,self.key,'move',self.clip,position=100)
        b = ws.change(self.store,self.key,'move',self.clip,position=200)
        another = ws.new(self.store)
        (self.store.root/ws.KIND/('f'*64)).write_bytes(b'bad')
        rows, errors = catalog(self.store)
        self.assertEqual({r[0] for r in rows},{a,b,another}); self.assertEqual(errors,1)
        self.assertEqual(ws.reopen(self.store,self.key)['parent'],self.empty)

    def test_cache(self):
        clip=ws.validate(self.store,ws.reopen(self.store,self.key))['clips'][0]
        cache=PeakCache(self.store,2)
        with patch.object(ws,'waveform',wraps=ws.waveform) as peaks:
            a=cache.get(clip,8); self.assertEqual(cache.get(dict(clip,position=10),8),a)
            self.assertEqual(peaks.call_count,1)
            cache.get(dict(clip,offset=1,length=clip['length']-1),8); cache.get(clip,16)
            self.assertEqual(len(cache.items),2); cache.get(clip,8); self.assertEqual(peaks.call_count,4)

    def ui(self):
        root=tk.Tk(); ui=WorkflowEditor(root,self.store,WORKER,self.key)
        self.addCleanup(ui.close); root.update(); return root,ui

    def test_pointer_drag(self):
        root,ui=self.ui(); c=ui.canvas
        item=c.find_withtag('clip_'+self.clip)[0]; x1,y1,x2,y2=c.coords(item)
        x,y=int((x1+x2)/2),int((y1+y2)/2)
        c.event_generate('<Motion>',x=x,y=y); root.update()
        c.event_generate('<Button-1>',x=x,y=y);root.update()
        c.event_generate('<B1-Motion>',x=x+50,y=y);root.update()
        self.assertEqual(ui.key,self.key)
        c.event_generate('<ButtonRelease-1>',x=x+50,y=y);root.update()
        self.assertNotEqual(ui.key,self.key)
        self.assertGreater(ui.arrangement['clips'][0]['position'],0)
        self.assertEqual(ui.state['parent'],self.key)
        self.assertEqual(ws.validate(self.store,ws.reopen(self.store,self.key))['clips'][0]['position'],0)

    def test_background_export(self):
        root,ui=self.ui(); dest=self.path/'mix.wav'
        ui.start_export(dest)
        with self.assertRaises(ValueError):ui.mutate('move',self.clip,position=100)
        ui.back(); self.assertEqual(ui.key,self.empty)
        end=time.monotonic()+10
        while ui.job is not None and time.monotonic()<end:
            root.update();time.sleep(.01)
        self.assertIsNone(ui.job)
        with wave.open(str(dest),'rb') as f:self.assertEqual(f.getnframes(),12000)
        self.assertIn(self.key[:12],ui.status.cget('text'))
        self.assertEqual(ui.key,self.empty)

if __name__=='__main__': unittest.main()
