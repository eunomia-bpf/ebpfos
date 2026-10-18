import gzip,json,tempfile,unittest
from pathlib import Path
from whole_open import restore_batches

class Resume(unittest.TestCase):
 def batch(self,raw,number,names,audit=True):
  p=raw/'batches'/f'{number:04d}';p.mkdir(parents=True)
  (p/'per-function.jsonl.gz').write_bytes(gzip.compress('\n'.join(json.dumps(dict(id=i+number*2,function=n,compiled=True))for i,n in enumerate(names)).encode()))
  if audit:(p/'audit.json.gz').write_bytes(gzip.compress(b'{"triplets_checked":2}'))
 def test_only_audited_prefix_reused(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);self.batch(raw,0,['a','b']);self.batch(raw,1,['c','d'],False);self.batch(raw,2,['e'])
   rows={};self.assertEqual(restore_batches(raw,['a','b','c','d','e'],2,rows),1)
   self.assertEqual({r['function']for r in rows.values()},{'a','b'})
 def test_changed_order_refused(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);self.batch(raw,0,['a','c'])
   with self.assertRaisesRegex(ValueError,'frozen root order'):restore_batches(raw,['a','b','c'],2,{})
if __name__=='__main__':unittest.main()
