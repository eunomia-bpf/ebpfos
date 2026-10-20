// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
struct result {unsigned calls,errors;uint64_t sum;};
static void query(struct result *r,unsigned which,uint64_t argument)
{
 int32_t policy=(uint32_t)argument;
 long expected=policy==1||policy==2?(which?1:99):policy==0||policy==3||policy==5||policy==6||policy==7?0:-EINVAL;
 errno=0;long value=syscall(which?SYS_sched_get_priority_min:SYS_sched_get_priority_max,(unsigned long)argument);
 long actual=value==-1?-errno:value;
 r->calls++;r->errors+=actual!=expected;r->sum=r->sum*UINT64_C(1099511628211)+(uint64_t)actual;
}
static int worker(struct result *r,unsigned group)
{
 if(setpgid(0,0)||setresgid(3100+group,3200+group,3300+group)||setresuid(2100+group,2200+group,2300+group))return 1;
 /* Policy is a source int: the syscall must discard the high register word. */
 uint32_t low[]={0,1,2,3,4,5,6,7,8,UINT32_MAX,INT32_MAX,UINT32_C(0x80000000),UINT32_C(0x40000001)};
 uint32_t high[]={0,1,UINT32_MAX,UINT32_C(0x80000000),UINT32_C(0x7fffffff)};
 for(unsigned h=0;h<sizeof(high)/sizeof(high[0]);h++)for(unsigned l=0;l<sizeof(low)/sizeof(low[0]);l++)for(unsigned which=0;which<2;which++)query(r,which,((uint64_t)high[h]<<32)|low[l]);
 uint64_t random=UINT64_C(0x574b52545052494f)+group;
 for(unsigned i=0;i<4096;i++){
  random^=random<<13;random^=random>>7;random^=random<<17;
  uint32_t bottom=i%2?(uint32_t)random:i%8;
  for(unsigned which=0;which<2;which++)query(r,which,(random&UINT64_C(0xffffffff00000000))|bottom);
 }
 return r->errors?2:0;
}
int main(void)
{
 struct result *r=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(r==MAP_FAILED)return 3;
 pid_t children[2];for(unsigned g=0;g<2;g++){children[g]=fork();if(children[g]<0)return 4;if(!children[g])_exit(worker(&r[g],g));}
 for(unsigned g=0;g<2;g++){int status;if(waitpid(children[g],&status,0)!=children[g]||!WIFEXITED(status)||WEXITSTATUS(status))return 5;}
 puts("group,calls,checksum,errors");for(unsigned g=0;g<2;g++)printf("%u,%u,%llu,%u\n",g,r[g].calls,(unsigned long long)r[g].sum,r[g].errors);
 return munmap(r,4096)?6:0;
}
