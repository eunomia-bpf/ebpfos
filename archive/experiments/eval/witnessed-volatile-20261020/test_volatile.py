#!/usr/bin/env python3
"""Retain volatile reads while excluding inputs the owned recipe cannot supply."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;PURE=HERE.parent/'witnessed-pure-20261020'
class Volatile(unittest.TestCase):
 def test_owned_loads(self):
  with tempfile.TemporaryDirectory()as name:
   w=Path(name);selected=w/'selected';selected.mkdir();flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True));subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(PURE/'filter.cpp'),'-o',str(w/'filter')],check=True)
   cases={'volatile':'%v = load volatile i32, ptr %p, align 4\nret i32 %v','atomic':'%v = load atomic i32, ptr %p monotonic, align 4\nret i32 %v','range':'%v = load volatile i32, ptr %p, align 4, !range !0\nret i32 %v','pointer':'%v = load volatile ptr, ptr %p\n%n = ptrtoint ptr %v to i32\nret i32 %n','global':'%v = load volatile i32, ptr @global\nret i32 %v','store':'store volatile i32 1, ptr %p\nret i32 0'}
   for index,(name,body)in enumerate(cases.items()):
    source=selected/(str(index)+'.ll');source.write_text('target datalayout = "e-p:64:64-i64:64-n32:64-S128"\n@shared_global = external global i32\ndefine i32 @'+name+'(ptr %p) {\n'+body.replace('@global','@shared_global')+'\n}\n!0 = !{i32 0, i32 2}\n');subprocess.run(['llvm-as-18',str(source),'-o',str(selected/(str(index)+'.bc'))],check=True)
   (w/'inputs').write_text(''.join(str(i)+'\t'+name+'\n'for i,name in enumerate(cases)))
   for flag,expected in [('--owned-memory',[]),('--owned-volatile',['volatile'])]:
    out=w/flag.removeprefix('--');out.mkdir();subprocess.run([str(w/'filter'),str(w/'inputs'),str(selected),str(out),flag],check=True)
    with(out/'eligibility.csv').open()as f:rows=list(csv.DictReader(f))
    self.assertEqual([r['function']for r in rows if not r['reason']],expected)
    if expected:self.assertIn('load volatile i32',subprocess.check_output(['llvm-dis-18',str(out/'0.bc'),'-o','-'],text=True))
if __name__=='__main__':unittest.main()
