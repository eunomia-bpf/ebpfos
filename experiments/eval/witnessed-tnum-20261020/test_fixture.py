#!/usr/bin/env python3
"""Keep the asm exception narrow and execute the generated tnum input contract."""
import csv,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;SHARED=HERE.parent/'witnessed-pure-20261020'
class TnumFixture(unittest.TestCase):
 def test_asm_and_native_inputs(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);selected=root/'selected';selected.mkdir();out=root/'out';out.mkdir()
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   for name in ['filter','driver']:subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(SHARED/(name+'.cpp')),'-o',str(root/name)],check=True)
   body='''%both = and i64 %value, %mask
 %disjoint = icmp eq i64 %both, 0
 %high = icmp uge i64 %value, 65536
 %small = icmp ule i64 %mask, 65535
 %max = or i64 %value, %mask
 %a = icmp eq i64 %bound, %max
 %b = icmp ult i64 %bound, %value
 %c = icmp ule i64 %bound, %max
 %ok0 = or i1 %a, %b
 %ok1 = or i1 %ok0, %c
 %ok2 = and i1 %disjoint, %high
 %ok3 = and i1 %ok2, %small
 %ok = and i1 %ok3, %ok1
 %same = icmp eq i64 %bound, %value
 %inner = select i1 %same, i64 8, i64 4
 %below = select i1 %b, i64 2, i64 %inner
 %class = select i1 %a, i64 1, i64 %below
 %result = select i1 %ok, i64 %class, i64 1000000
 ret i64 %result'''
   asm='%bsr = call i32 asm EFFECT "OP", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %mask, i32 -1) ATTR'
   variants=[('','bsrq $1,${0:q}','memory(none)'),('sideeffect','bsrq $1,${0:q}','memory(none)'),('','bsrq $1,${0:q}',''),('','rdtsc','memory(none)')]
   for i,(effect,op,attr)in enumerate(variants):
    ll=root/f'{i}.ll';ll.write_text('target triple = "x86_64-unknown-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n32:64-S128"\ndefine i64 @tnum_step(i64 %value, i64 %mask, i64 %bound) noinline memory(none) {\n'+asm.replace('EFFECT',effect).replace('OP',op).replace('ATTR',attr)+'\n'+body+'\n}\n');subprocess.run(['llvm-as-18',str(ll),'-o',str(selected/f'{i}.bc')],check=True)
   inputs=root/'inputs';inputs.write_text(''.join(f'{i}\ttnum_step\n'for i in range(len(variants))))
   subprocess.run([str(root/'filter'),str(inputs),str(selected),str(out),'--tnum-inputs'],check=True)
   with(out/'eligibility.csv').open()as stream:self.assertEqual([bool(r['reason'])for r in csv.DictReader(stream)],[False,True,True,True])
   default=root/'default';default.mkdir();subprocess.run([str(root/'filter'),str(inputs),str(selected),str(default)],check=True)
   with(default/'eligibility.csv').open()as stream:self.assertTrue(all(r['reason']for r in csv.DictReader(stream)))
   names=root/'names';names.write_text('tnum_step\n');drivers=root/'drivers';drivers.mkdir();subprocess.run([str(root/'driver'),str(out/'0.bc'),str(names),str(drivers),'--tnum-inputs','--short-counts'],check=True)
   check=root/'check.cpp';check.write_text('''#include <cstdint>
#include <set>
struct Request {unsigned count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request*);
extern "C" uint64_t wk_native_clock(){return 1;}
int main(){std::set<uint64_t> classes;for(unsigned i=0;i<8192;++i){unsigned seed=i<4096?i:~(i-4096);Request r={1,seed,0,0};if(wk_scalar_native_invoke(0,&r)||!std::set<uint64_t>{1,2,4,8}.count(r.result))return 1;classes.insert(r.result);}if(classes.size()!=4)return 2;for(unsigned seed:{0U,0xffffffffU,1234567U}){Request r={64,seed,0,0};if(wk_scalar_native_invoke(0,&r)||r.result<64||r.result>8*64)return 3;}Request invalid={65,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 4;return 0;}
''');subprocess.run(['clang++-18','-O2',str(check),str(drivers/'native.bc'),str(drivers/'native-source.bc'),'-o',str(root/'check')],check=True);subprocess.run([str(root/'check')],check=True)
if __name__=='__main__':unittest.main()
