#!/usr/bin/env python3
"""Owned fixtures must reject accesses the supplied objects cannot justify."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class OwnedMemory(unittest.TestCase):
 def test_fixture_boundaries(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);selected=root/'selected';selected.mkdir();out=root/'out';out.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(HERE/'filter.cpp'),'-o',str(root/'filter')],check=True)
   cases={
    'valid':('ptr readonly %p','%v = load i32, ptr %p, align 4\n ret i32 %v',''),
    'global':('ptr readonly %p','%v = load i32, ptr @external\n ret i32 %v','@external = external global i32'),
    'negative':('ptr readonly %p','%q = getelementptr i8, ptr %p, i64 -1\n %v = load i32, ptr %q\n ret i32 %v',''),
    'misaligned':('ptr readonly %p','%q = getelementptr i8, ptr %p, i64 1\n %v = load i32, ptr %q, align 4\n ret i32 %v',''),
    'dynamic':('ptr readonly %p, i64 %n','%q = getelementptr i8, ptr %p, i64 %n\n %v = load i32, ptr %q\n ret i32 %v',''),
    'range':('ptr readonly %p','%v = load i32, ptr %p, !range !0\n ret i32 %v','!0 = !{i32 0, i32 2}'),
    'volatile':('ptr readonly %p','%v = load volatile i32, ptr %p\n ret i32 %v',''),
    'pointer':('ptr readonly %p','%v = load ptr, ptr %p\n %n = ptrtoint ptr %v to i32\n ret i32 %n',''),
    'contract':('ptr readonly dereferenceable(4096) %p','%v = load i32, ptr %p\n ret i32 %v',''),
    'store':('ptr %p','store i32 0, ptr %p\n ret i32 0',''),
   }
   for index,(name,(arguments,body,extra))in enumerate(cases.items()):
    ll=root/(name+'.ll');ll.write_text('target datalayout = "e-p:64:64-i64:64-n32:64-S128"\n'+extra+'\ndefine i32 @'+name+'('+arguments+') {\n'+body+'\n}\n')
    subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/(str(index)+'.bc'))],check=True)
   (root/'inputs.tsv').write_text(''.join(str(i)+'\t'+name+'\n'for i,name in enumerate(cases)))
   subprocess.run([str(root/'filter'),str(root/'inputs.tsv'),str(selected),str(out),'--owned-memory'],check=True)
   with(out/'eligibility.csv').open()as stream:rows=list(csv.DictReader(stream))
   self.assertEqual([r['function']for r in rows if not r['reason']],['valid'])
   with(out/'owned-inputs.csv').open()as stream:self.assertEqual(list(csv.DictReader(stream)),[dict(function='valid',argument='0',bytes='4',alignment='4')])
if __name__=='__main__':unittest.main()
