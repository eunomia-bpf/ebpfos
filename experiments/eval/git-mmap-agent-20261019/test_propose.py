"""Host guard/flag semantics; this is neither a verifier nor a KVM result."""
from pathlib import Path
import subprocess,sys,tempfile

tool=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory()as directory:
 root=Path(directory);source=root/'input.ll';out=root/'proposal.bc'
 source.write_text('''define i64 @__x64_sys_mmap(i64 %flags,i64 %prot) {
 entry:
 %f=icmp eq i64 %flags,1
 %p=icmp eq i64 %prot,1
 %both=and i1 %f,%p
 %result=select i1 %both,i64 32769,i64 %flags
 ret i64 %result
 }
 ''')
 subprocess.run([str(tool),str(source),str(out)],check=True)
 driver=root/'driver.c';driver.write_text('''#include <stdint.h>
 extern uint64_t __x64_sys_mmap(uint64_t,uint64_t);
 int main(void){
 for(uint64_t p=0;p<16;p++)for(uint64_t f=0;f<65536;f++){
 uint64_t expected=p==1&&(f==1||f==2)?f|32768:f;
 if(__x64_sys_mmap(f,p)!=expected)return 1;
 }
 uint64_t large[]={UINT64_MAX,1ULL<<63,(1ULL<<63)|2};
 for(unsigned n=0;n<3;n++)if(__x64_sys_mmap(large[n],1)!=large[n])return 2;
 return 0;
 }
 ''')
 subprocess.run(['clang-18',str(driver),str(out),'-O2','-o',str(root/'control')],check=True,capture_output=True)
 subprocess.run([str(root/'control')],check=True)
 print('1048579 host flag/protection cases pass;private remains private;no kernel execution credit')
