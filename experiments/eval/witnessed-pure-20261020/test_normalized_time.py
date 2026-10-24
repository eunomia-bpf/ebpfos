#!/usr/bin/env python3
"""A fixture may retain local scratch without admitting machine-state inputs."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class NormalizedTime(unittest.TestCase):
 def test_optional_fixture_keeps_scratch_and_rejects_unowned_effects(self):
  with tempfile.TemporaryDirectory(prefix='wk-normalized-fixture-')as directory:
   root=Path(directory);selected=root/'selected';selected.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',HERE/'filter.cpp','-o',root/'filter'],check=True)
   base='''%struct.timespec64 = type { i64, i64 }
@external = external global i64
declare void @effect(ptr)
define void @set_normalized_timespec64(ptr %out, i64 %sec, i64 %ns) {
 %slot = alloca i64, align 8
 store i64 %ns, ptr %slot, align 8
 call void asm "", "=*rm,0,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %slot, i64 %ns)
 %value = load i64, ptr %slot, align 8
 store i64 %sec, ptr %out, align 8
 %nsp = getelementptr %struct.timespec64, ptr %out, i64 0, i32 1
 store i64 %value, ptr %nsp, align 8
 ret void
}
'''
   cases=[base,base.replace('alloca i64,','alloca [129 x i8],'),base.replace('alloca i64, align 8','alloca i8, i64 %ns, align 8'),base.replace('asm "",','asm "nop",'),base.replace('store i64 %ns,','store volatile i64 %ns,'),base.replace('ret void','call void @effect(ptr %slot)\n ret void'),base.replace('store i64 %sec, ptr %out','store i64 %sec, ptr @external'),base.replace('store i64 %sec, ptr %out','store ptr %slot, ptr %out')]
   for index,text in enumerate(cases):
    source=root/(str(index)+'.ll');source.write_text(text);subprocess.run(['llvm-as-18',source,'-o',selected/(str(index)+'.bc')],check=True)
   names=root/'inputs.tsv';names.write_text(''.join(str(i)+'\tset_normalized_timespec64\n'for i in range(len(cases))))
   for label,mode in [('prior','--owned-writes'),('new','--normalized-time')]:
    output=root/label;output.mkdir();subprocess.run([root/'filter',names,selected,output,mode],check=True)
    with(output/'eligibility.csv').open()as stream:rows=list(csv.DictReader(stream))
    self.assertEqual([i for i,r in enumerate(rows)if not r['reason']],[0]if label=='new'else[])
   with(root/'new/owned-inputs.csv').open()as stream:self.assertEqual(list(csv.DictReader(stream)),[dict(function='set_normalized_timespec64',argument='0',bytes='16',alignment='8')])
   kept=subprocess.check_output(['llvm-dis-18',root/'new/0.bc','-o','-'],text=True)
   self.assertIn('alloca i64',kept);self.assertIn('asm "", "=*rm,0,',kept)
if __name__=='__main__':unittest.main()
