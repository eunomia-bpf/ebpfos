#!/usr/bin/env python3
"""Check selected-loop unrolling and native results without claiming BPF admission."""
import ctypes,shlex,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class RoundPolicy(unittest.TestCase):
 def test_only_selected_loops_and_results(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','passes','analysis'],text=True))
   subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(HERE/'policy.cpp'),'-o',str(root/'policy')],check=True)
   functions=[]
   for name,trips in [('eight',8),('six',6)]:
    functions.append('''define i32 @NAME(i32 %seed) {
entry: br label %loop
loop:
 %index = phi i32 [0, %entry], [%next, %loop]
 %sum = phi i32 [%seed, %entry], [%added, %loop]
 %value = call i32 @wk_round_step(i32 %index)
 %added = add i32 %sum, %value
 %next = add nuw nsw i32 %index, 1
 %more = icmp ult i32 %next, TRIPS
 br i1 %more, label %loop, label %done
done: ret i32 %added
}
'''.replace('NAME',name).replace('TRIPS',str(trips)))
   (root/'source.ll').write_text('declare i32 @wk_round_step(i32)\n'+'\n'.join(functions))
   subprocess.run(['llvm-as-18',str(root/'source.ll'),'-o',str(root/'source.bc')],check=True)
   (root/'step.cpp').write_text('extern "C" int wk_round_step(int input){return input*13+7;}\n')
   libraries={}
   for count in [0,2,4]:
    source=root/'source.bc'
    if count:
     source=root/(str(count)+'.bc');result=subprocess.run([str(root/'policy'),str(root/'source.bc'),str(source),str(count),'only-selected'],capture_output=True,text=True,check=True);self.assertEqual(result.stdout.splitlines()[1:],[f'eight,loop,8,{count}'])
     text=subprocess.check_output(['llvm-dis-18',str(source),'-o','-'],text=True)
     for name,expected in [('eight',count),('six',1)]:self.assertEqual(text.split('define i32 @'+name+'(',1)[1].split('\n}',1)[0].count('call i32 @wk_round_step('),expected)
    library=root/(str(count)+'.so');subprocess.run(['clang++-18','-O2','-shared','-fPIC',str(source),str(root/'step.cpp'),'-o',str(library)],check=True);libraries[count]=ctypes.CDLL(str(library))
   for name in ['eight','six']:
    for seed in range(-16,17):
     expected=getattr(libraries[0],name)(seed)
     for count in [2,4]:self.assertEqual(getattr(libraries[count],name)(seed),expected)
if __name__=='__main__':unittest.main()
