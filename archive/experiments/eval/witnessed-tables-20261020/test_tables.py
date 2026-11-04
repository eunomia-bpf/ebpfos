#!/usr/bin/env python3
"""Fixture accepts immutable byte tables and excludes mutable source globals."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;PURE=HERE.parent/'witnessed-pure-20261020'
class Tables(unittest.TestCase):
 def test_const_table_and_mutable_exclusion(self):
  with tempfile.TemporaryDirectory()as name:
   w=Path(name);flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(PURE/'filter.cpp'),'-o',str(w/'filter')],check=True)
   source='''target datalayout = "e-p:64:64-i64:64-n32:64-S128"
@table = internal CONSTANT [4 x i8] c"abcd"
define i32 @lookup(ptr %input, ptr %output) {
 %v = load i32, ptr %input, align 4
 %index = and i32 %v, 3
 %wide = zext i32 %index to i64
 %p = getelementptr [4 x i8], ptr @table, i64 0, i64 %wide
 %byte = load i8, ptr %p, align 1
 store i8 %byte, ptr %output, align 1
 %result = zext i8 %byte to i32
 ret i32 %result
}
'''
   for label,kind in [('const','constant'),('mutable','global')]:
    selected=w/label;selected.mkdir();(selected/'0.ll').write_text(source.replace('CONSTANT',kind));subprocess.run(['llvm-as-18',str(selected/'0.ll'),'-o',str(selected/'0.bc')],check=True);(w/'inputs').write_text('0\tlookup\n');out=w/(label+'-out');out.mkdir();subprocess.run([str(w/'filter'),str(w/'inputs'),str(selected),str(out),'--owned-tables'],check=True)
    reason=next(csv.DictReader((out/'eligibility.csv').open()))['reason']
    if label=='const':self.assertEqual(reason,'');self.assertTrue((out/'0.bc').exists())
    else:self.assertIn('dynamic or global',reason);self.assertFalse((out/'0.bc').exists())
if __name__=='__main__':unittest.main()
