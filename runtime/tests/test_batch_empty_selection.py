"""Keep a refused catalog usable without inventing an admitted function."""
import gzip,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import entry_capacity
from runtime.link.batch import build_runtime

class RefusedCatalogTests(unittest.TestCase):
 def test_capacity_does_not_count_refused_names_or_duplicate_versions(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'selection.json'
   p.write_text(json.dumps([dict(function='ready',status='emitted')]*2+
                          [dict(function='refused',status='native')]))
   self.assertEqual(entry_capacity(p,True),1)
 def test_refused_catalog_has_transport_but_no_emitted_entry(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'selection.json';p.write_text(json.dumps([dict(function='blocked',status='native')]))
   self.assertEqual(entry_capacity(p,True),1)
 def test_truly_empty_request_remains_an_error(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'selection.json';p.write_text('[]')
   with self.assertRaisesRegex(ValueError,'empty link selection'):entry_capacity(p,True)
 def test_runtime_builder_preserves_refusals_for_capacity_planning(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);inputs=root/'inputs.json'
   inputs.write_text(json.dumps({k:'.'for k in ['sdk','libbpf','authority','authority_load']}))
   rows=[dict(function='blocked',status='native',reason='current-image check failed')]
   def build(selection,**kwargs):
    self.assertEqual(json.loads(gzip.decompress(selection.read_bytes())),rows)
    return entry_capacity(selection,True)
   with patch('entry_build.build',side_effect=build):build_runtime([rows],inputs,root,root)
   self.assertEqual(json.loads(gzip.decompress((root/'runtime-build.json.gz').read_bytes()))['capacity'],1)


class RefusedCatalogReadbackTests(unittest.TestCase):
 # Counterfactuals over the actual all-refused KVM command history.
 SOURCE=ROOT/'experiments/rt-live/register-class-20261019-01-data/live'
 def test_real_all_refused_history_has_no_binding_credit(self):
  from runtime.link.named_cohort import checked_tables
  functions,metrics=checked_tables(self.SOURCE)
  self.assertEqual(functions,[])
  self.assertEqual(metrics['entry_byte_checks'],0)
 def test_empty_history_cannot_acknowledge_rollback(self):
  import shutil
  from runtime.link.named_cohort import checked_tables,rows,write
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'live';shutil.copytree(self.SOURCE,out)
   path=out/'named-commands.csv';data=rows(path)
   reply=json.loads(data[-1]['reply']);reply['errno']=0
   data[-1].update(errno='0',reply=json.dumps(reply));write(path,data)
   with self.assertRaises(AssertionError):checked_tables(out)
 def test_empty_readback_requires_complete_requests(self):
  import shutil
  from runtime.link.named_cohort import checked_tables,rows,write
  with tempfile.TemporaryDirectory()as d:
   out=Path(d)/'live';shutil.copytree(self.SOURCE,out)
   path=out/'named-commands.csv';data=rows(path)
   for row in data:row.pop('request');row.pop('reply')
   write(path,data)
   with self.assertRaises(AssertionError):checked_tables(out)

if __name__=='__main__':unittest.main()
