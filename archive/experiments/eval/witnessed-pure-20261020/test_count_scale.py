#!/usr/bin/env python3
"""Check the optional loop bound, invalid requests and unchanged source bodies."""
import shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class CountScale(unittest.TestCase):
 def test_bound_and_mode_composition(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary)
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True))
   subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(HERE/'driver.cpp'),'-o',str(root/'driver')],check=True)
   (root/'source.ll').write_text('target datalayout = "e-p:64:64-i64:64-n32:64-S128"\ndefine i32 @answer(i32 %input) memory(none) { ret i32 7 }\ndefine void @nothing(ptr readnone %p) memory(none) { ret void }\n')
   subprocess.run(['llvm-as-18',str(root/'source.ll'),'-o',str(root/'source.bc')],check=True)
   for label,flags,maximum,name in [('default',[],1024,'answer'),('scaled',['--scale-counts'],16384,'answer'),('void',['--pure-void','--scale-counts'],16384,'nothing')]:
    directory=root/label;directory.mkdir();(root/'names').write_text(name+'\n')
    subprocess.run([str(root/'driver'),str(root/'source.bc'),str(root/'names'),str(directory),*flags],check=True)
    caller=subprocess.check_output(['llvm-dis-18',str(directory/'0.bc'),'-o','-'],text=True)
    self.assertRegex(caller,r'icmp ugt i32 [^,]+, '+str(maximum))
    optimized=subprocess.check_output(['opt-18','-passes=default<O2>','-S',str(directory/'0.bc'),'-o','-'],text=True)
    self.assertIn(('call void @'if name=='nothing'else'call i32 @')+name+'(',optimized)
    for bitcode in ('native','native-source'):
     subprocess.run(['clang-18','-O2','-c',str(directory/(bitcode+'.bc')),'-o',str(directory/(bitcode+'.o'))],check=True)
    harness=root/'check.cpp';harness.write_text('''
struct request {unsigned count,seed;unsigned long long result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){return 1;}
int main(){
 request valid={MAXIMUM,42,99,0};
 if(wk_scalar_native_invoke(0,&valid) || valid.result!=EXPECTED)return 1;
 request invalid={MAXIMUM+1,42,99,0};
 if(wk_scalar_native_invoke(0,&invalid)!=-22 || invalid.result!=99)return 2;
}
''')
    subprocess.run(['clang++-18','-O2','-DMAXIMUM='+str(maximum),'-DEXPECTED='+str(0 if name=='nothing'else 7*maximum),str(harness),str(directory/'native.o'),str(directory/'native-source.o'),'-o',str(directory/'check')],check=True)
    subprocess.run([str(directory/'check')],check=True)
   self.assertEqual((root/'default/0-body.bc').read_bytes(),(root/'scaled/0-body.bc').read_bytes())
if __name__=='__main__':unittest.main()
