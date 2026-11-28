"""Small local Tk arrangement editor. Offline export only; no device access."""
import argparse
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox
from pathlib import Path
import workspace as ws
from workspace import ar


class Editor:
    def __init__(self, root, store, worker, key=None):
        self.root, self.store, self.worker = root, store, worker
        self.key = key or ws.new(store)
        self.forward = []
        self.selected = None
        root.title('Music Project | Session experiment')
        root.geometry('1040x640')
        bar = self.session_bar = ttk.Frame(root, padding=8); bar.pack(fill='x')
        for title, callback in [('New session', self.new), ('Open snapshot', self.open), ('Back', self.back), ('Forward', self.next), ('Add track', self.add), ('Import WAV', self.import_audio), ('Export WAV', self.export)]:
            ttk.Button(bar, text=title, command=lambda f=callback: self.safe(f)).pack(side='left', padx=3)
        self.info = ttk.Label(root, padding=8); self.info.pack(fill='x')
        self.snapshot = ttk.Entry(root); self.snapshot.pack(fill='x', padx=8)
        controls = self.track_bar = ttk.Frame(root, padding=8); controls.pack(fill='x')
        self.track = tk.StringVar()
        self.tracks = ttk.Combobox(controls, textvariable=self.track, state='readonly', width=18); self.tracks.pack(side='left')
        self.tracks.bind('<<ComboboxSelected>>', lambda _: self.load_controls())
        self.volume, self.pan = tk.DoubleVar(value=1), tk.DoubleVar()
        self.mute, self.solo = tk.BooleanVar(), tk.BooleanVar()
        for title, var, lo, hi in [('Volume', self.volume, 0, 1), ('Pan', self.pan, -1, 1)]:
            ttk.Label(controls, text=title).pack(side='left', padx=(8,2)); ttk.Scale(controls, variable=var, from_=lo, to=hi, length=90).pack(side='left')
        for title, var in [('Mute', self.mute), ('Solo', self.solo)]:
            ttk.Checkbutton(controls, text=title, variable=var).pack(side='left', padx=4)
        ttk.Button(controls, text='Apply track', command=lambda: self.safe(self.apply)).pack(side='left')
        edits = self.edit_bar = ttk.Frame(root, padding=8); edits.pack(fill='x')
        for title, action in [('Move', 'move'), ('Trim', 'trim'), ('Split', 'split'), ('Duplicate', 'duplicate'), ('Remove clip', 'remove'), ('Assign to track', 'assign')]:
            ttk.Button(edits, text=title, command=lambda a=action: self.safe(lambda: self.edit(a))).pack(side='left', padx=3)
        timeline = ttk.Frame(root); timeline.pack(fill='both', expand=True, padx=8)
        self.canvas = tk.Canvas(timeline, bg='#20262c', highlightthickness=0, height=370)
        scrollbar = ttk.Scrollbar(timeline, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set); scrollbar.pack(side='right', fill='y'); self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.draw())
        self.status = ttk.Label(root, text='Offline editor • No live audio', padding=8); self.status.pack(fill='x')
        self.refresh()

    def safe(self, f):
        try: f()
        except Exception as e: messagebox.showerror('Session error', str(e), parent=self.root)

    def refresh(self):
        self.state = ws.reopen(self.store, self.key)
        self.arrangement = ws.validate(self.store, self.state)
        if (self.selected not in self.state['membership']
                and all(clip['id'] != self.selected for clip in self.state.get('midi_clips', []))):
            self.selected = None
        current_track = getattr(self, 'labels', {}).get(self.track.get())
        self.labels = {f'{i+1}. {t["name"]}': t['id'] for i,t in enumerate(self.state['tracks'])}
        self.tracks['values'] = list(self.labels)
        self.track.set(next((label for label, identity in self.labels.items() if identity == current_track),
                            next(iter(self.labels), '')))
        self.load_controls()
        self.snapshot.delete(0, 'end'); self.snapshot.insert(0, self.key)
        self.info.config(text=f'Session {self.arrangement["session"][:8]}  |  {len(self.arrangement["clips"])} clips  |  Saved immutable snapshot')
        self.draw()

    def load_controls(self):
        if not self.labels:
            return
        t = next(t for t in self.state['tracks'] if t['id'] == self.labels[self.track.get()])
        self.volume.set(t['volume']); self.pan.set(t['pan']); self.mute.set(t['mute']); self.solo.set(t['solo'])

    def draw(self):
        if not hasattr(self, 'arrangement'): return
        c = self.canvas; c.delete('all'); width = max(300, c.winfo_width()); left = 120
        end = max(ar.RATE, max((p['position']+p['length'] for p in self.arrangement['clips']), default=0))
        scale = (width-left-12)/end
        for i,t in enumerate(self.state['tracks']):
            y = 32+i*68
            c.create_rectangle(0,y,width,y+64,fill='#2b333c',outline='')
            c.create_text(8,y+20,anchor='w',text=t['name'][:18],fill='white')
            c.create_text(8,y+43,anchor='w',text=('M ' if t['mute'] else '')+('S ' if t['solo'] else ''),fill='#bcc5cc')
            for p in self.arrangement['clips']:
                if self.state['membership'][p['id']] != t['id']: continue
                x=left+p['position']*scale; w=max(5,p['length']*scale); tag='clip_'+p['id']
                c.create_rectangle(x,y+3,x+w,y+60,fill='#436e75',outline='#f0cc80' if self.selected==p['id'] else '#7da9a9',tags=tag)
                peaks=self.peaks(p,min(96,max(1,int(w))))
                for j,(lo,hi) in enumerate(peaks):
                    xx=x+(j+.5)*w/len(peaks); c.create_line(xx,y+32-hi*25,xx,y+32-lo*25,fill='#d8e7e4',tags=tag)
                self.bind_clip(tag,p,scale)
        for i in range(6):
            x=left+(width-left-12)*i/5
            c.create_text(x,12,text=f'{end*i/5/ar.RATE:.2f}s',fill='#d8e7e4')
        c.configure(scrollregion=(0,0,width,32+68*len(self.state['tracks'])))

    def peaks(self, clip, bins):
        return ws.waveform(self.store,clip,bins)

    def bind_clip(self, tag, clip, scale):
        self.canvas.tag_bind(tag,'<Button-1>',lambda _,cid=clip['id']:self.select(cid))

    def select(self, cid):
        self.selected=cid; self.status.config(text='Selected clip '+cid[:8]); self.draw()

    def mutate(self, action, target=None, **values):
        self.key = ws.change(self.store, self.key, action, target, **values)
        self.forward.clear(); self.refresh()

    def new(self):
        self.key=ws.new(self.store); self.forward.clear(); self.refresh()

    def open(self):
        key=simpledialog.askstring('Open snapshot','Paste snapshot ID',parent=self.root)
        if key: ws.reopen(self.store,key); self.key=key; self.forward.clear(); self.refresh()

    def back(self):
        if self.state['parent']:
            ws.reopen(self.store,self.state['parent']); self.forward.append(self.key); self.key=self.state['parent']; self.refresh()

    def next(self):
        if self.forward: self.key=self.forward.pop(); self.refresh()

    def add(self):
        name=simpledialog.askstring('Track','Name',parent=self.root)
        if name: self.mutate('add_track',name=name)

    def import_audio(self):
        path=filedialog.askopenfilename(filetypes=[('WAV','*.wav')],parent=self.root)
        if path:
            with Path(path).open('rb') as f: data=f.read(4*1024*1024+1)
            self.mutate('import',track_id=self.labels[self.track.get()],data=data)

    def apply(self):
        self.mutate('track_controls',self.labels[self.track.get()],volume=self.volume.get(),pan=self.pan.get(),mute=self.mute.get(),solo=self.solo.get())

    def edit(self, action):
        if not self.selected: raise ValueError('Select a clip first')
        values={}
        if action in ('move','duplicate','split','trim'):
            field='position' if action in ('move','duplicate') else ('cut' if action=='split' else 'start')
            n=simpledialog.askinteger(action,field+' in samples (48,000 per second)',minvalue=0,parent=self.root)
            if n is None:return
            values[field]=n
            if action=='trim':
                n=simpledialog.askinteger('Trim','Length in samples',minvalue=1,parent=self.root)
                if n is None:return
                values['length']=n
        if action=='assign': values['track_id']=self.labels[self.track.get()]
        self.mutate(action,self.selected,**values)

    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.wav',filetypes=[('WAV','*.wav')],parent=self.root)
        if path:
            report=ws.export(self.store,self.key,self.worker,path)
            self.status.config(text=f'Exported {report["frames"]} frames; clipped channel samples: {report["clipped_channel_samples"]}')


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--store',required=True); p.add_argument('--worker',required=True); p.add_argument('--snapshot'); a=p.parse_args()
    root=tk.Tk(); Editor(root,ar.Store(a.store),a.worker,a.snapshot); root.mainloop()
