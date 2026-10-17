// SPDX-License-Identifier: GPL-2.0-only
// Fresh native userspace stimulus. No libc startup allocations may stand in
// for the two explicit verified mmap calls after exec. Only the control memfd
// and one native blocking-read gate survive;there is no view/program fd.
#include "worker.c"
#include "lease_worker.h"
#include <fcntl.h>
__attribute__((used)) int rt_mm_exec_main(unsigned long *stack)
{
 if(stack[0]!=2)return 60;
 char **argv=(char**)(stack+1);
 struct rt_mm_worker w;w.group=0;w.oracle=argv[1][0]=='n';
 int v=3;unsigned long raw=0x5a00000000UL+0x12345;
 unsigned long want=hint(v,raw,sizeof(struct rt_mm_lease_shared),MAP_SHARED);
 long mapped=mapping(&w,v,raw,sizeof(struct rt_mm_lease_shared),MAP_SHARED,RT_MM_EXEC_CONTROL,0);
 if(mapped<0)return 61;
 struct rt_mm_lease_shared *s=(void*)mapped;w.shared=&s->calls;
 row(&w,1,v,25,raw,want,mapped,mapped==(long)want);
 unsigned absent=0;
 int closed[3]={RT_MM_EXEC_BACKING,RT_MM_EXEC_MAP,RT_MM_EXEC_PROGRAM};
 for(unsigned i=0;i<3;++i)if(SC(fcntl,closed[i],F_GETFD,0,0,0,0)==-EBADF)absent|=1U<<i;
 row(&w,1,v,23,0,7,absent,absent==7);
 raw=0x5600000000UL+0x12345;want=hint(v,raw,12288,MAP_SHARED|MAP_ANONYMOUS);
 long result=mapping(&w,v,raw,12288,MAP_SHARED|MAP_ANONYMOUS,-1,0);
 int good=result==(long)want;
 if(result>=0){*(unsigned*)result=0x4567;good&=*(unsigned*)result==0x4567;good&=SC(munmap,result,12288,0,0,0,0)==0;}
 row(&w,1,v,6,raw,want,result,good);
 put(&s->child_called,1);
 // A native read sleeps while the selected table keeps both compiled roots
 // alive. It is not a sleeping invocation of either selected memory export.
 char gate=0;long received=SC(read,RT_MM_EXEC_GATE,&gate,1,0,0,0);
 good&=received==1&&gate=='G';
 SC(close,RT_MM_EXEC_GATE,0,0,0,0,0);SC(close,RT_MM_EXEC_CONTROL,0,0,0,0,0);
 return good&&!s->calls.errors[0]?0:62;
}
__asm__(".global _start\n_start:\nmov %rsp,%rdi\nand $-16,%rsp\ncall rt_mm_exec_main\nmov %eax,%edi\nmov $60,%eax\nsyscall\nud2\n");
