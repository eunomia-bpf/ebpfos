#!/usr/bin/env python3
"""Writable fixtures bound every access and observe post-call output bytes."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

class OwnedWrites(unittest.TestCase):
 def test_bounds_and_output_observation(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);selected=root/'selected';selected.mkdir();out=root/'out';out.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   for name in ['filter','driver']:
    subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(HERE/(name+'.cpp')),'-o',str(root/name)],check=True)
   cases={
    'valid':('ptr %p, i32 %v','store i32 %v, ptr %p, align 4',''),
    'fixed_set':('ptr %p, i32 %v','call void @llvm.memset.p0.i64(ptr align 4 %p, i8 5, i64 16, i1 false)','declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)'),
    'forwarded':('ptr %p, i32 %v','call fastcc void @worker(ptr %p, i32 %v)','define internal fastcc void @worker(ptr %p, i32 %v) { store i32 %v, ptr %p, align 4\n ret void }'),
    'shifted_forwarder':('ptr %p, i32 %v','%q = getelementptr i8, ptr %p, i64 1\n call fastcc void @worker(ptr %q, i32 %v)','define internal fastcc void @worker(ptr %p, i32 %v) { store i32 %v, ptr %p, align 4\n ret void }'),
    'strong_contract':('ptr %p, i32 %v','call fastcc void @worker(ptr %p, i32 %v)','define internal fastcc void @worker(ptr dereferenceable(4096) %p, i32 %v) { store i32 %v, ptr %p, align 4\n ret void }'),
    'volatile':('ptr %p, i32 %v','store volatile i32 %v, ptr %p',''),
    'atomic':('ptr %p, i32 %v','store atomic i32 %v, ptr %p monotonic, align 4',''),
    'pointer':('ptr %p, ptr %v','store ptr %v, ptr %p',''),
    'dynamic':('ptr %p, i64 %v','%q = getelementptr i8, ptr %p, i64 %v\n store i32 1, ptr %q',''),
    'global':('ptr %p, i32 %v','store i32 %v, ptr @external','@external = external global i32'),
    'negative':('ptr %p, i32 %v','%q = getelementptr i8, ptr %p, i64 -1\n store i32 1, ptr %q',''),
    'misaligned':('ptr %p, i32 %v','%q = getelementptr i8, ptr %p, i64 1\n store i32 1, ptr %q, align 4',''),
    'large':('ptr %p, i32 %v','%q = getelementptr i8, ptr %p, i64 128\n store i32 1, ptr %q',''),
    'large_set':('ptr %p, i32 %v','call void @llvm.memset.p0.i64(ptr %p, i8 5, i64 129, i1 false)','declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)'),
    'dynamic_set':('ptr %p, i64 %v','call void @llvm.memset.p0.i64(ptr %p, i8 5, i64 %v, i1 false)','declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)'),
    'contract':('ptr dereferenceable(4096) %p, i32 %v','store i32 %v, ptr %p',''),
    'readonly':('ptr %p, i32 %v','%n = load i32, ptr %p',''),
   }
   for index,(name,(arguments,body,extra))in enumerate(cases.items()):
    ll=root/(name+'.ll');ll.write_text('target datalayout = "e-p:64:64-i64:64-n32:64-S128"\n'+extra+'\ndefine void @'+name+'('+arguments+') {\n'+body+'\n ret void\n}\n')
    subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/(str(index)+'.bc'))],check=True)
   (root/'inputs.tsv').write_text(''.join(str(i)+'\t'+name+'\n'for i,name in enumerate(cases)))
   subprocess.run([str(root/'filter'),str(root/'inputs.tsv'),str(selected),str(out),'--owned-writes'],check=True)
   with(out/'eligibility.csv').open()as stream:self.assertEqual([r['function']for r in csv.DictReader(stream)if not r['reason']],['valid','fixed_set','forwarded'])
   (root/'names').write_text('valid\n');drivers=root/'drivers';drivers.mkdir()
   subprocess.run([str(root/'driver'),str(selected/'0.bc'),str(root/'names'),str(drivers),'--owned-writes'],check=True)
   subprocess.run(['opt-18','-passes=verify',str(drivers/'native.bc'),'-disable-output'],check=True)
   for stem in ['native','native-source']:
    subprocess.run(['clang-18','-O2','-c',str(drivers/(stem+'.bc')),'-o',str(root/(stem+'.o'))],check=True)
   main=root/'main.cpp';main.write_text('#include <cstdio>\nstruct request{unsigned count,seed;unsigned long long result,elapsed;};\nextern "C" int wk_scalar_native_invoke(unsigned,request*);\nextern "C" unsigned long long wk_native_clock(){return 0;}\nint main(){for(unsigned count:{1U,2U}){request r={count,42,0,0};if(wk_scalar_native_invoke(0,&r))return 1;printf("%llu\\n",r.result);}}\n'.replace('#include <cstdio>','#include <cstdio>\n#include <initializer_list>'))
   subprocess.run(['clang++-18',str(main),str(root/'native.o'),str(root/'native-source.o'),'-o',str(root/'check')],check=True)
   actual=subprocess.check_output([str(root/'check')],text=True).splitlines();expected=[];total=0
   for index in range(2):
    mixed=(42+index*1664525)&0xffffffff;value=((mixed+1013904223)&0xffffffff)^0x9e3779b9;observed=0
    for byte in value.to_bytes(4,'little'):observed=((observed*1099511628211)^byte)&0xffffffffffffffff
    total=(total+observed)&0xffffffffffffffff;expected.append(str(total))
   self.assertEqual(actual,expected)

if __name__=='__main__':unittest.main()
