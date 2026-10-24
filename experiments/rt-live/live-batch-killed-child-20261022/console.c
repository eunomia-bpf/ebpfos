// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <grp.h>
#include "group_faults.h"
#include "credential_alias.h"
#include "credential_bytes.h"
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"CPU output case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
int main(void){
 alarm(30);unsigned index=0,checks=0;cpu_set_t original;if(sched_getaffinity(0,sizeof(original),&original))return 2;unsigned available[CPU_SETSIZE],count=0;for(unsigned cpu=0;cpu<CPU_SETSIZE;cpu++)if(CPU_ISSET(cpu,&original))available[count++]=cpu;if(!count)return 2;
 long page=sysconf(_SC_PAGESIZE);if(page<4096)return 2;unsigned char *area=mmap(NULL,3*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 2;memset(area,0xa5,3*page);if(mprotect(area+page,page,PROT_NONE)||mprotect(area+2*page,page,PROT_READ))return 2;
 gid_t input[65],expected[65];for(unsigned i=0;i<65;i++){input[i]=60000+(64-i)/2;expected[i]=60000+i/2;}if(setgroups(65,input))return 2;
 if(syscall(SYS_setresgid,50000,50001,50001)||syscall(SYS_setresuid,40000,40001,40001))return 2;
 if(getuid()!=40000||geteuid()!=40001||getgid()!=50000||getegid()!=50001)return 2;puts("case,checks,errors,CPU_affinity,node_zero,optional_outputs,fault_order,alias,ignored_argument,credential_changes,group_copy_faults,credential_aliases,UID_cross_first,UID_cross_second,UID_cross_third,GID_cross_first,GID_cross_second,GID_cross_third,group_count");
 for(index=0;index<64;index++){
  checks=0;unsigned euid=40000+(index&1),egid=50000+!(index&1);CHECK(syscall(SYS_setresuid,-1,euid,-1)==0);CHECK(syscall(SYS_setresgid,-1,egid,-1)==0);unsigned target=available[index%count];cpu_set_t selected;CPU_ZERO(&selected);CPU_SET(target,&selected);CHECK(sched_setaffinity(0,sizeof(selected),&selected)==0);
  unsigned cpu=UINT_MAX,node=UINT_MAX,alias=UINT_MAX;void *bad=area+page,*readonly=area+2*page,*ignored=(void*)UINTPTR_MAX;
  CHECK(syscall(SYS_getcpu,&cpu,&node,NULL)==0);CHECK(cpu==target&&node==0);
  cpu=UINT_MAX;CHECK(syscall(SYS_getcpu,&cpu,NULL,ignored)==0);CHECK(cpu==target);
  node=UINT_MAX;CHECK(syscall(SYS_getcpu,NULL,&node,ignored)==0);CHECK(node==0);
  CHECK(syscall(SYS_getcpu,NULL,NULL,ignored)==0);
  CHECK(syscall(SYS_getcpu,&alias,&alias,ignored)==0);CHECK(alias==0);
  node=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,bad,&node,ignored)==-1&&errno==EFAULT);CHECK(node==0);
  cpu=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,&cpu,bad,ignored)==-1&&errno==EFAULT);CHECK(cpu==target);
  node=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,readonly,&node,ignored)==-1&&errno==EFAULT);CHECK(node==0);
  cpu=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,&cpu,readonly,ignored)==-1&&errno==EFAULT);CHECK(cpu==target);
  node=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,ignored,&node,ignored)==-1&&errno==EFAULT);CHECK(node==0);
  errno=0;CHECK(syscall(SYS_getcpu,NULL,bad,ignored)==-1&&errno==EFAULT);errno=0;CHECK(syscall(SYS_getcpu,readonly,NULL,ignored)==-1&&errno==EFAULT);errno=0;CHECK(syscall(SYS_getcpu,bad,readonly,ignored)==-1&&errno==EFAULT);
  unsigned *tail=(void*)(area+page-sizeof(unsigned));node=UINT_MAX;CHECK(syscall(SYS_getcpu,tail,&node,ignored)==0);CHECK(*tail==target&&node==0);
  node=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,area+page-2,&node,ignored)==-1&&errno==EFAULT);CHECK(node==0);
  unsigned untouched=0;memcpy(&untouched,readonly,sizeof(untouched));CHECK(untouched==0xa5a5a5a5U);CHECK(syscall(SYS_getuid)==40000);CHECK(syscall(SYS_geteuid)==euid);CHECK(syscall(SYS_getgid)==50000);CHECK(syscall(SYS_getegid)==egid);
  unsigned group_checks=0;CHECK(group_faults(65,expected,&group_checks)==0);checks+=group_checks;unsigned uid[3]={40000,euid,40001},gid[3]={50000,egid,50001},alias_checks=0;CHECK(credential_alias(SYS_getresuid,uid,&alias_checks)==0);CHECK(credential_alias(SYS_getresgid,gid,&alias_checks)==0);checks+=alias_checks;unsigned byte_checks=0,uid_prefix[3],gid_prefix[3];CHECK(credential_bytes(SYS_getresuid,uid,uid_prefix,&byte_checks)==0);CHECK(credential_bytes(SYS_getresgid,gid,gid_prefix,&byte_checks)==0);checks+=byte_checks;printf("%u,%u,0,1,1,1,1,1,1,1,1,1,%u,%u,%u,%u,%u,%u,65\n",index,checks,uid_prefix[0],uid_prefix[1],uid_prefix[2],gid_prefix[0],gid_prefix[1],gid_prefix[2]);
 }
 CHECK(sched_setaffinity(0,sizeof(original),&original)==0);return munmap(area,3*page)?2:0;
}
