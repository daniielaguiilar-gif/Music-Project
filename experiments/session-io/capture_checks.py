import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from capture_store import Store, save, reopen, samples
from slice import decode

FIXTURE = Path(sys.argv.pop(1)).resolve()


class CaptureChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.store = Store(self.root/'store')
        p = self.root/'take.wav'
        self.assertEqual(subprocess.check_output([str(FIXTURE),str(p)],text=True).strip(),'interrupted 4')
        self.data = p.read_bytes()
        self.key = save(self.store,self.data,'generated-session',0,'interrupted')

    def test_exact_original_and_derivative(self):
        t = reopen(self.store,self.key)
        self.assertEqual(self.store.get('capture-originals',t['original']),self.data)
        self.assertEqual(self.data[56:],struct.pack('<4f',.1234567,-.2345678,.5,-1.))
        self.assertEqual(decode(self.store.get('media',t['pcm16'])),(48000,[4045,-7686,16384,-32768]))
        self.assertEqual((t['status'],t['frames'],t['context']),('interrupted',4,'generated-session'))

    def test_independent_take_identity(self):
        k = save(self.store,self.data,'another-session',1,'finished')
        a,b = reopen(self.store,self.key),reopen(self.store,k)
        self.assertNotEqual(a['id'],b['id']);self.assertEqual(a['original'],b['original'])
        self.assertEqual(a['status'],'interrupted');self.assertEqual(b['status'],'finished')

    def test_separate_process_reopen(self):
        script = 'from capture_store import Store,reopen;import json,sys;print(json.dumps(reopen(Store(sys.argv[1]),sys.argv[2])))'
        result = subprocess.check_output([sys.executable,'-c',script,str(self.store.root),self.key],cwd=Path(__file__).parent,text=True)
        self.assertEqual(json.loads(result),reopen(self.store,self.key))

    def test_reject_invalid_and_corrupt(self):
        with self.assertRaises(ValueError):samples(self.data[:-1])
        with self.assertRaises(ValueError):samples(self.data[:56]+struct.pack('<4f',float('nan'),0,0,0))
        with self.assertRaises(ValueError):save(self.store,self.data,'session',0,'recording')
        t = reopen(self.store,self.key)
        (self.store.root/'capture-originals'/t['original']).write_bytes(b'bad')
        with self.assertRaises(ValueError):reopen(self.store,self.key)


if __name__ == '__main__': unittest.main()
