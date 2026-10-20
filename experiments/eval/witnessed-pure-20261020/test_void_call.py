#!/usr/bin/env python3
"""A no-op fixture must keep calls and satisfy unused-pointer contracts."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class VoidCalls(unittest.TestCase):
 def test_null_contracts_and_retained_call(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);selected=root/'selected';selected.mkdir();out=root/'out';out.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   for name in ['filter','driver']:subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(HERE/(name+'.cpp')),'-o',str(root/name)],check=True)
   cases={
    'plain':('void','ptr nocapture readnone %p','ret void','memory(none)'),
    'nullable':('void','ptr dereferenceable_or_null(16) %p','ret void','memory(none)'),
    'nonnull':('void','ptr nonnull %p','ret void','memory(none)'),
    'dereferenceable':('void','ptr dereferenceable(16) %p','ret void','memory(none)'),
    'byval':('void','ptr byval(i32) %p','ret void','memory(none)'),
    'sret':('void','ptr sret(i32) %p','ret void','memory(none)'),
    'integer':('i32','ptr %p','ret i32 0','memory(none)'),
    'unannotated_void':('void','ptr %p','ret void',''),
    'unannotated_integer':('i32','ptr %p','ret i32 -38',''),
    'integer_nonnull':('i32','ptr nonnull %p','ret i32 0',''),
    'read':('void','ptr %p','%v = load volatile i32, ptr %p\n ret void',''),
    'call':('void','ptr %p','call void @unknown()\n ret void',''),
    'store':('void','ptr %p','store i32 0, ptr %p\n ret void',''),
    'assembly':('void','ptr %p','call void asm sideeffect "", ""()\n ret void','memory(none)'),
   }
   for index,(name,(result,args,body,attributes))in enumerate(cases.items()):
    ll=root/(name+'.ll');ll.write_text('target datalayout = "e-p:64:64-i64:64-n32:64-S128"\ndeclare void @unknown()\ndefine '+result+' @'+name+'('+args+') '+attributes+' {\n'+body+'\n}\n');subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/(str(index)+'.bc'))],check=True)
   (root/'inputs.tsv').write_text(''.join(str(i)+'\t'+name+'\n'for i,name in enumerate(cases)))
   subprocess.run([str(root/'filter'),str(root/'inputs.tsv'),str(selected),str(out),'--pure-void'],check=True)
   with(out/'eligibility.csv').open()as stream:self.assertEqual([r['function']for r in csv.DictReader(stream)if not r['reason']],['plain','nullable','unannotated_void'])
   scalar=root/'scalar';scalar.mkdir();subprocess.run([str(root/'filter'),str(root/'inputs.tsv'),str(selected),str(scalar)],check=True)
   with(scalar/'eligibility.csv').open()as stream:self.assertEqual([r['function']for r in csv.DictReader(stream)if not r['reason']],['integer','unannotated_integer'])
   (root/'names').write_text('unannotated_void\n');drivers=root/'drivers';drivers.mkdir();subprocess.run([str(root/'driver'),str(selected/(str(list(cases).index('unannotated_void'))+'.bc')),str(root/'names'),str(drivers),'--pure-void'],check=True)
   subprocess.run(['clang-18','-O2','-c',str(drivers/'native.bc'),'-o',str(root/'native.o')],check=True)
   relocations=subprocess.check_output(['llvm-readelf-18','--relocs',str(root/'native.o')],text=True);self.assertIn('unannotated_void',relocations)
   optimized=subprocess.check_output(['opt-18','-passes=default<O2>','-S',str(drivers/'0.bc'),'-o','-'],text=True);self.assertIn('call void @unannotated_void(',optimized)
if __name__=='__main__':unittest.main()
