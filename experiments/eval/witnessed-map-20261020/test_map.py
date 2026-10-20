#!/usr/bin/env python3
"""Owned map recipes keep source initializers and exclude unowned state."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;PURE=HERE.parent/'witnessed-pure-20261020'
class MapInputs(unittest.TestCase):
 def test_owned_fields_and_globals(self):
  with tempfile.TemporaryDirectory()as name:
   w=Path(name);selected=w/'selected';selected.mkdir();flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True));subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(PURE/'filter.cpp'),'-o',str(w/'filter')],check=True)
   cases={'kept':('@value = global i32 25',768,'load i32, ptr @value'), 'external':('@value = external global i32',768,'load i32, ptr @value'),'volatile':('@value = global i32 25',768,'load volatile i32, ptr @value'),'past_limit':('@value = global i32 25',16384,'load i32, ptr @value')}
   for index,(name,(global_ir,offset,load))in enumerate(cases.items()):
    text='target datalayout = "e-p:64:64-i64:64-n32:64-S128"\n'+global_ir+'\ndefine i32 @'+name+'(ptr %input) {\n%field = getelementptr i8, ptr %input, i64 '+str(offset)+'\n%policy = load i32, ptr %field, align 4\n%value = '+load+'\n%yes = icmp eq i32 %policy, 2\n%result = select i1 %yes, i32 %value, i32 0\nret i32 %result\n}\n';ll=selected/(str(index)+'.ll');ll.write_text(text);subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/(str(index)+'.bc'))],check=True)
   (w/'inputs').write_text(''.join(str(i)+'\t'+name+'\n'for i,name in enumerate(cases)))
   for mode,expected in [('--owned-sparse',[]),('--owned-map',['kept'])]:
    out=w/mode.removeprefix('--');out.mkdir();subprocess.run([str(w/'filter'),str(w/'inputs'),str(selected),str(out),mode],check=True)
    with(out/'eligibility.csv').open()as f:rows=list(csv.DictReader(f))
    self.assertEqual([r['function']for r in rows if not r['reason']],expected)
    if expected:self.assertIn('@value = internal global i32 25',subprocess.check_output(['llvm-dis-18',str(out/'0.bc'),'-o','-'],text=True))
if __name__=='__main__':unittest.main()
