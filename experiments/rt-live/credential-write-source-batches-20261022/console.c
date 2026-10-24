// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <grp.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
static unsigned checks,case_index;
#define CHECK(x) do {checks++;if(!(x)){dprintf(2,"credential output case %u check %u errno %d\n",case_index,checks,errno);_exit(1);}}while(0)
static void output(long number,const unsigned expected[3],void *guard,void *readonly){
 unsigned values[3]={UINT_MAX,UINT_MAX,UINT_MAX};
 CHECK(syscall(number,values,values+1,values+2)==0);CHECK(!memcmp(values,expected,sizeof(values)));
 void *bad[4]={NULL,guard,readonly,(void*)UINTPTR_MAX};
 for(unsigned kind=0;kind<4;kind++)for(unsigned position=0;position<3;position++){
  memset(values,0xff,sizeof(values));void *args[3]={values,values+1,values+2};args[position]=bad[kind];errno=0;
  CHECK(syscall(number,args[0],args[1],args[2])==-1&&errno==EFAULT);
  int same=1;for(unsigned i=0;i<3;i++)same&=values[i]==(i<position?expected[i]:UINT_MAX);CHECK(same);
 }
 unsigned alias=UINT_MAX;CHECK(syscall(number,&alias,&alias,&alias)==0);CHECK(alias==expected[2]);
}
int main(void){
 alarm(30);unsigned parent_uid[3],parent_gid[3];if(getuid()||geteuid()||syscall(SYS_getresuid,parent_uid,parent_uid+1,parent_uid+2)||syscall(SYS_getresgid,parent_gid,parent_gid+1,parent_gid+2))return 2;
 long page=sysconf(_SC_PAGESIZE);if(page<4096)return 2;unsigned char *area=mmap(NULL,3*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 2;memset(area,0xa5,3*page);if(mprotect(area+page,page,PROT_NONE)||mprotect(area+2*page,page,PROT_READ))return 2;
 puts("case,checks,errors");fflush(stdout);
 for(case_index=0;case_index<64;case_index++){
  pid_t child=fork();if(child<0)return 2;
  if(!child){
   checks=0;unsigned uid[3]={10000+case_index*4,10001+case_index*4,10002+case_index*4};unsigned gid[3]={20000+case_index*4,20001+case_index*4,20002+case_index*4};gid_t groups[3]={30000+case_index*4,30001+case_index*4,30002+case_index*4};
   CHECK(setgroups(3,groups)==0);CHECK(syscall(SYS_setresgid,gid[0],gid[1],gid[2])==0);CHECK(syscall(SYS_setresuid,uid[0],uid[1],uid[2])==0);
   output(SYS_getresuid,uid,area+page,area+2*page);output(SYS_getresgid,gid,area+page,area+2*page);
   gid_t found[3]={UINT_MAX,UINT_MAX,UINT_MAX};CHECK(syscall(SYS_getgroups,0,NULL)==3);CHECK(syscall(SYS_getgroups,0,area+page)==3);errno=0;CHECK(syscall(SYS_getgroups,-1,NULL)==-1&&errno==EINVAL);errno=0;CHECK(syscall(SYS_getgroups,2,found)==-1&&errno==EINVAL);CHECK(found[0]==UINT_MAX&&found[1]==UINT_MAX&&found[2]==UINT_MAX);CHECK(syscall(SYS_getgroups,3,found)==3);CHECK(!memcmp(found,groups,sizeof(groups)));errno=0;CHECK(syscall(SYS_getgroups,3,area+page)==-1&&errno==EFAULT);
   gid_t *prefix=(void*)(area+page-2*sizeof(gid_t));errno=0;CHECK(syscall(SYS_getgroups,3,prefix)==-1&&errno==EFAULT);CHECK(prefix[0]==groups[0]&&prefix[1]==groups[1]);
   dprintf(1,"%u,%u,0\n",case_index,checks);_exit(0);
  }
  int status=0;unsigned uid[3],gid[3];if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||syscall(SYS_getresuid,uid,uid+1,uid+2)||syscall(SYS_getresgid,gid,gid+1,gid+2)||memcmp(uid,parent_uid,sizeof(uid))||memcmp(gid,parent_gid,sizeof(gid)))return 1;
 }
 return munmap(area,3*page)?2:0;
}
