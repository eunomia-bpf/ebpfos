#!/usr/bin/env python3
"""Exercise alias contracts and every sparsely initialized native read."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;SHARED=HERE.parent/'witnessed-pure-20261020'
class SparseFixture(unittest.TestCase):
 def test_contract_and_native_execution(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);selected=root/'selected';selected.mkdir();out=root/'out';out.mkdir();drivers=root/'drivers';drivers.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   for name in ['filter','driver']:subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(SHARED/(name+'.cpp')),'-o',str(root/name)],check=True)
   cases={'valid':('',272,'load i64'),'noalias':('noalias',272,'load i64'),'too_large':('',448,'load i64'),'volatile':('',272,'load volatile i64')}
   body='''%a = getelementptr i8, ptr %p, i64 128
 %b = getelementptr i8, ptr %q, i64 OFFSET
 %x = load i64, ptr %a, align 64
 %y = LOAD, ptr %b, align 16
 %same = icmp eq ptr %p, %q
 %sum = add i64 %x, %y
 %result = select i1 %same, i64 %sum, i64 -1
 ret i64 %result'''
   for index,(name,(attr,offset,load))in enumerate(cases.items()):
    text='target triple = "x86_64-unknown-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n32:64-S128"\ndefine i64 @'+name+'(ptr '+attr+' readonly %p, ptr readonly %q) {\n'+body.replace('OFFSET',str(offset)).replace('LOAD',load)+'\n}\n'
    ll=root/(name+'.ll');ll.write_text(text);subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/(str(index)+'.bc'))],check=True)
   inputs=root/'inputs.tsv';inputs.write_text(''.join(f'{i}\t{name}\n'for i,name in enumerate(cases)))
   subprocess.run([str(root/'filter'),str(inputs),str(selected),str(out),'--owned-sparse'],check=True)
   with(out/'eligibility.csv').open()as stream:self.assertEqual([r['function']for r in csv.DictReader(stream)if not r['reason']],['valid'])
   names=root/'names.txt';names.write_text('valid\n');subprocess.run([str(root/'driver'),str(out/'0.bc'),str(names),str(drivers),'--owned-sparse','--scale-counts'],check=True)
   check=root/'check.cpp';check.write_text('''#include <cstdint>
struct Request {unsigned count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request*);
extern "C" uint64_t wk_native_clock(){return 1;}
int main(){for(unsigned seed=0;seed<128;++seed){Request r={1,seed,0,0};if(wk_scalar_native_invoke(0,&r))return 1;uint64_t word=seed%4?((uint64_t(seed)<<32)|seed):0;if(r.result!=2*word)return 2;}return 0;}
''')
   subprocess.run(['clang++-18','-O2',str(check),str(drivers/'native.bc'),str(drivers/'native-source.bc'),'-o',str(root/'check')],check=True)
   subprocess.run([str(root/'check')],check=True)
if __name__=='__main__':unittest.main()
