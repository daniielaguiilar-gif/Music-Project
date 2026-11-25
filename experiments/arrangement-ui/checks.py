import struct
import sys
import tempfile
import tkinter as tk
import unittest
import wave
from pathlib import Path
from desktop import Editor
import workspace as ws
from workspace import ar
from slice import encode, digest

WORKER=Path(sys.argv.pop(1)).resolve()

class WorkspaceChecks(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.store=ar.Store(self.root/'store')
        self.start=ws.new(self.store); self.first=ws.reopen(self.store,self.start)['tracks'][0]['id']
        self.data=encode([1000,2000,3000,4000]); self.one=ws.change(self.store,self.start,'import',track_id=self.first,data=self.data)
        self.clip=next(iter(ws.reopen(self.store,self.one)['membership']))
        self.two=ws.change(self.store,self.one,'add_track',name='Second')
        self.second=ws.reopen(self.store,self.two)['tracks'][1]['id']
        self.mix=ws.change(self.store,self.two,'import',track_id=self.second,data=encode([100,200]),position=1)

    def samples(self,key,name='mix.wav'):
        path=self.root/name; ws.export(self.store,key,WORKER,path)
        with wave.open(str(path),'rb') as f:return list(struct.iter_unpack('<hh',f.readframes(f.getnframes())))

    def test_track_mix(self):
        key=ws.change(self.store,self.mix,'track_controls',self.first,volume=.5,pan=1)
        self.assertEqual(self.samples(key),[(0,500),(100,1100),(200,1700),(0,2000)])

    def test_mute_solo(self):
        key=ws.change(self.store,self.mix,'track_controls',self.second,solo=True)
        self.assertEqual(self.samples(key),[(0,0),(100,100),(200,200),(0,0)])
        key=ws.change(self.store,key,'track_controls',self.second,mute=True)
        self.assertEqual(self.samples(key,'muted.wav'),[(0,0)]*4)

    def test_membership_and_history(self):
        key=ws.change(self.store,self.one,'split',self.clip,cut=2)
        self.assertEqual(list(ws.reopen(self.store,key)['membership'].values()),[self.first]*2)
        key=ws.change(self.store,key,'duplicate',self.clip,position=4)
        self.assertEqual(len(ws.reopen(self.store,key)['membership']),3)
        key=ws.change(self.store,key,'remove',self.clip)
        self.assertNotIn(self.clip,ws.reopen(self.store,key)['membership'])
        self.assertEqual(len(ws.reopen(self.store,self.one)['membership']),1)
        self.assertEqual(self.store.get('media',digest(self.data)),self.data)

    def test_assign_and_waveform(self):
        key=ws.change(self.store,self.two,'assign',self.clip,track_id=self.second)
        state=ws.reopen(self.store,key)
        self.assertEqual(state['membership'][self.clip],self.second)
        clip=ws.validate(self.store,state)['clips'][0]
        self.assertEqual(ws.waveform(self.store,clip,2),[(1000/32768,2000/32768),(3000/32768,4000/32768)])
        self.assertEqual(ws.reopen(self.store,key)['parent'],self.two)

    def test_invalid_track_controls(self):
        before=set((self.store.root/ws.KIND).iterdir())
        with self.assertRaises(ValueError):ws.change(self.store,self.one,'track_controls',self.first,volume=2)
        with self.assertRaises(ValueError):ws.change(self.store,self.one,'assign',self.clip,track_id='missing')
        self.assertEqual(before,set((self.store.root/ws.KIND).iterdir()))

    def test_desktop(self):
        root=tk.Tk(); self.addCleanup(root.destroy)
        ui=Editor(root,self.store,WORKER,self.mix);root.update()
        self.assertGreater(len(ui.canvas.find_withtag('clip_'+self.clip)),1)
        item=ui.canvas.find_withtag('clip_'+self.clip)[0]; x1,y1,x2,y2=ui.canvas.coords(item)
        ui.canvas.event_generate('<Motion>',x=int((x1+x2)/2),y=int((y1+y2)/2));root.update()
        ui.canvas.event_generate('<Button-1>',x=int((x1+x2)/2),y=int((y1+y2)/2));root.update()
        self.assertEqual(ui.selected,self.clip)
        ui.volume.set(.5);ui.apply();root.update();edited=ui.key
        self.assertNotEqual(edited,self.mix)
        ui.back();root.update();self.assertEqual(ui.key,self.mix)
        ui.next();root.update();self.assertEqual(ui.key,edited)
        self.assertEqual(self.samples(edited)[0],(500,500))

if __name__=='__main__':unittest.main()
