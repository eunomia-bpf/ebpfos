// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/sysinfo.h>
#include <sys/utsname.h>
#include <unistd.h>
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"system queries case %u check %u errno %d\n",i,checks,errno);return 1;}}while(0)
int main(void){
 long page=sysconf(_SC_PAGESIZE);if(page<4096)return 2;
 unsigned char *guard=mmap(NULL,page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0),*readonly=mmap(NULL,page,PROT_READ,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(guard==MAP_FAILED||readonly==MAP_FAILED)return 2;
 long gid=syscall(SYS_getgid),egid=syscall(SYS_getegid);if(gid<0||egid<0)return 2;
 puts("case,checks,errors,resource_limits,invalid_resource_first,system_info,identity,personality,fault_outputs,GID_getters,memory_available");
 for(unsigned i=0;i<64;i++){
  unsigned checks=0;struct rlimit value,reference;
  for(unsigned resource=0;resource<RLIM_NLIMITS;resource++){
   memset(&value,0xa5,sizeof(value));memset(&reference,0x5a,sizeof(reference));
   CHECK(syscall(SYS_prlimit64,0,resource,NULL,&reference)==0);CHECK(syscall(SYS_getrlimit,resource,&value)==0);CHECK(!memcmp(&value,&reference,sizeof(value)));
  }
  void *bad[4]={NULL,guard,readonly,(void*)UINTPTR_MAX};
  for(unsigned n=0;n<4;n++){
   errno=0;CHECK(syscall(SYS_getrlimit,RLIM_NLIMITS,bad[n])==-1&&errno==EINVAL);
   errno=0;CHECK(syscall(SYS_getrlimit,RLIMIT_NOFILE,bad[n])==-1&&errno==EFAULT);
   errno=0;CHECK(syscall(SYS_sysinfo,bad[n])==-1&&errno==EFAULT);
   errno=0;CHECK(syscall(SYS_uname,bad[n])==-1&&errno==EFAULT);
  }
  struct sysinfo info;memset(&info,0xa5,sizeof(info));CHECK(syscall(SYS_sysinfo,&info)==0);CHECK(info.uptime>=0&&info.mem_unit>0&&!(info.mem_unit&(info.mem_unit-1))&&info.totalram>0&&info.freeram<=info.totalram&&info.procs>0);
  int original=personality(0xffffffffUL);CHECK(original>=0);struct utsname identity={0};CHECK(syscall(SYS_uname,&identity)==0);CHECK(!strcmp(identity.sysname,"Linux")&&!strcmp(identity.machine,"x86_64")&&!strncmp(identity.release,"7.1.8",5));
  CHECK(personality(original|UNAME26)==original);CHECK(syscall(SYS_uname,&identity)==0);CHECK(!strncmp(identity.release,"2.6.",4));CHECK(personality(original)==(original|UNAME26));
  FILE *meminfo=fopen("/proc/meminfo","r");CHECK(meminfo!=NULL);char line[256],key[32];unsigned long long value_kb,total=ULLONG_MAX,free_kb=ULLONG_MAX,available=ULLONG_MAX;
  while(fgets(line,sizeof(line),meminfo))if(sscanf(line,"%31[^:]: %llu kB",key,&value_kb)==2){if(!strcmp(key,"MemTotal"))total=value_kb;else if(!strcmp(key,"MemFree"))free_kb=value_kb;else if(!strcmp(key,"MemAvailable"))available=value_kb;}
  CHECK(!ferror(meminfo));CHECK(fclose(meminfo)==0);CHECK(total!=ULLONG_MAX&&free_kb<=total&&available<=total);
  CHECK(syscall(SYS_getgid)==gid);CHECK(syscall(SYS_getegid)==egid);
  printf("%u,%u,0,1,1,1,1,1,1,1,1\n",i,checks);
 }
 return munmap(guard,page)||munmap(readonly,page)?2:0;
}
