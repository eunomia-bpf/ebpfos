import gzip,json,tempfile,unittest
from pathlib import Path
from whole_open import restore_batches

class Resume(unittest.TestCase):
 def batch(self,raw,number,names):
  p=raw/'batches'/f'{number:04d}';p.mkdir(parents=True)
  (p/'per-function.jsonl.gz').write_bytes(gzip.compress('\n'.join(json.dumps(dict(id=i+number*2,function=n,compiled=True))for i,n in enumerate(names)).encode()))
 def test_completed_prefix_reused_without_replay_markers(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);self.batch(raw,0,['a','b']);self.batch(raw,1,['c','d']);self.batch(raw,2,['e'])
   rows={};self.assertEqual(restore_batches(raw,['a','b','c','d','e'],2,rows),3)
   self.assertEqual({r['function']for r in rows.values()},{'a','b','c','d','e'})
 def test_changed_order_refused(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);self.batch(raw,0,['a','c'])
   with self.assertRaisesRegex(ValueError,'selected root order'):restore_batches(raw,['a','b','c'],2,{})
 def test_incomplete_gap_keeps_later_batches_pending(self):
  with tempfile.TemporaryDirectory()as d:
   raw=Path(d);self.batch(raw,0,['a','b']);self.batch(raw,2,['e'])
   rows={};self.assertEqual(restore_batches(raw,['a','b','c','d','e'],2,rows),1)
   self.assertEqual({r['function']for r in rows.values()},{'a','b'})
