"""Catalogue membership is complete while actual admission stays in the guest."""
import gzip,json,tempfile,unittest,subprocess
from pathlib import Path
from runtime.link.catalogs import component_names

class ComponentNames(unittest.TestCase):
 def catalogs(self,left,right):
  temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);root=Path(temporary.name)
  a=root/'a.json';b=root/'b.json.gz';a.write_text(json.dumps(left));b.write_bytes(gzip.compress(json.dumps(right).encode()));return[a,b]
 def test_every_export_in_both_versions_survives_in_sorted_order(self):
  left=[dict(function='unmap',status='native',reason='actual refusal'),dict(function='map',status='emitted')]
  self.assertEqual(component_names(self.catalogs(left,list(reversed(left)))),['map','unmap'])
 def test_missing_member_refuses_instead_of_silently_selecting_one(self):
  with self.assertRaisesRegex(ValueError,'different function sets'):component_names(self.catalogs([dict(function='map')],[dict(function='map'),dict(function='unmap')]))
 def test_duplicate_member_is_not_an_ambiguous_version(self):
  with self.assertRaisesRegex(ValueError,'duplicate'):component_names(self.catalogs([dict(function='map')]*2,[dict(function='map')]))
 def test_empty_and_invalid_members_refuse(self):
  for rows in [[],[{}],[dict(function=1)],None]:
   with self.subTest(rows=rows),self.assertRaises(ValueError):component_names(self.catalogs(rows,rows))
  with self.assertRaises(ValueError):component_names([])

class ComponentPlan(unittest.TestCase):
 def test_sqlite_plan_selects_every_catalogue_member_with_require_all(self):
  root=Path(__file__).resolve().parents[2]
  with tempfile.TemporaryDirectory()as temporary:
   work=Path(temporary);catalogs=[]
   for version in ['original','eager']:
    p=work/(version+'.json');p.write_text(json.dumps([dict(function='unmap',status='native',reason='kept refusal'),dict(function='map',status='emitted')]))
    catalogs.append(p)
   args=['python3',str(root/'experiments/rt-live/sqlite-named/plan.py')]
   for name in ['image','controller','manager','task-manager','application','database','observer']:args+=['--'+name,str(work/name)]
   args+=['--original',str(catalogs[0]),'--eager',str(catalogs[1]),'--blocks','1','--out',str(work/'plan')]
   subprocess.run(args,check=True,capture_output=True,text=True)
   commands=[json.loads(line)for line in(work/'plan/commands.jsonl').read_text().splitlines()]
   self.assertEqual([r['functions']for r in commands[:2]],[['map','unmap']]*2)
   self.assertTrue(all(r['require_all']for r in commands[:2]))
   sample=json.loads((work/'plan/sample.json').read_text());self.assertEqual([(r['function'],r['slot'])for r in sample],[('map',0),('unmap',1)])

if __name__=='__main__':unittest.main()
