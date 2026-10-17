#!/usr/bin/env python3
"""Observed bad boot must never become a valid native/compiled price."""
from pathlib import Path
import gzip,io,json,tarfile,tempfile,unittest
import report
ROOT=Path(__file__).resolve().parents[3]
class RefusalReadback(unittest.TestCase):
 def rejected(self,change):
  state=json.loads((ROOT/'.build/wk-whole-kernel/task-applications-current.json').read_text());raw=Path(state['raw'])
  with tempfile.TemporaryDirectory(prefix='wk-app-readback-')as tmp:
   tmp=Path(tmp);(tmp/'raw/kvm').mkdir(parents=True);target=tmp/'raw/kvm'
   for p in(raw/'kvm').iterdir():
    if p.name not in ['compiled-forward','compiled-forward-output.tar.gz']:(target/p.name).symlink_to(p)
   (target/'compiled-forward').mkdir()
   with tarfile.open(raw/'kvm/compiled-forward-output.tar.gz')as t:data={m.name.removeprefix('./'):t.extractfile(m).read()for m in t if m.isfile()}
   change(data)
   with tarfile.open(target/'compiled-forward-output.tar.gz','w:gz')as t:
    for n,b in data.items():
     m=tarfile.TarInfo('./'+n);m.size=len(b);t.addfile(m,io.BytesIO(b));(target/'compiled-forward'/(n+'.gz')).write_bytes(gzip.compress(b))
   with self.assertRaises(AssertionError):report.extract(tmp/'raw',tmp/'out')
 def test_missing_actual_fault_is_not_failure_evidence(self):self.rejected(lambda d:d.__setitem__('kernel.log',d['kernel.log'].replace(b'segfault at 0',b'no fault here')))
 def test_success_code_cannot_hide_partial_boot(self):self.rejected(lambda d:d.__setitem__('controller.rc',b'0\n'))
 def test_missing_graph_is_not_twenty_admissions(self):self.rejected(lambda d:d.__setitem__('admission.csv',b'\n'.join(d['admission.csv'].splitlines()[:-1])+b'\n'))
 def test_early_sort_failure_is_not_compiled_phase(self):
  def change(d):d['jobs-g1.csv']=d['jobs-g1.csv'].replace(b'1,60,0,-1,pipe,0,',b'1,60,1,0,pipe,0,',1)
  self.rejected(change)
if __name__=='__main__':unittest.main()
