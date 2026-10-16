// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <linux/capability.h>
#include <dirent.h>
#include <sched.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_create.h"
#include "../rt-live/function_view_resolver.h"
static struct rt_function_view_process owner=RT_FUNCTION_VIEW_PROCESS_INITIALIZER(PP_PROCESS_VIEW_FD);
static unsigned group,phase,version,memory_id,scheduler_id,apply_calls;
static int device;
static unsigned char *maps[2][2];
static void fail(int line)
{printf("resolve-worker-error,%u,%u,%d,%d\n",group,phase,line,errno);_exit(100);}
#define CHECK(value) do{if(!(value))fail(__LINE__);}while(0)
static int token(int fd,char value,int sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static unsigned describe(unsigned native,unsigned *generation)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",PP_PROCESS_VIEW_FD);
 FILE *input=fopen(path,"r");CHECK(input);unsigned program=0,id,value;
 while(fgets(line,sizeof(line),input)){
  if(generation&&sscanf(line,"generation: %u",&value)==1)*generation=value;
  if(sscanf(line,"function: %u %u",&id,&value)==2&&id==native)program=value;
 }
 fclose(input);return program;
}
static int expected(unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-EINVAL:0;}
static int construct(void *unused)
{
 (void)unused;
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned long length=PP_ALIGNED_LENGTH+131072;
  void *reservation=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(reservation!=MAP_FAILED);
  unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
  int file=open("/file-store/resolve-policy",O_RDWR);CHECK(file>=0);
  unsigned char *p=mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,
   (shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);close(file);CHECK(p!=MAP_FAILED);
  if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
  unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
  if(end<limit)CHECK(!munmap((void*)end,limit-end));
  struct pp_file_bind bind={start,PP_ALIGNED_LENGTH};CHECK(!ioctl(device,PP_FILE_BIND,&bind));maps[shared][kind]=p;
 }
 return 4;
}
static int apply(void *unused)
{
 (void)unused;apply_calls++;
 if(phase==3){errno=EIO;return -1;}
 return ioctl(device,PP_FILE_REBIND);
}
static unsigned fd_count(void)
{
 DIR *directory=opendir("/proc/thread-self/fd");CHECK(directory);unsigned count=0;struct dirent *entry;
 while((entry=readdir(directory)))if(entry->d_name[0]!='.')count++;
 closedir(directory);return count;
}
static void protocol_controls(void)
{
 for(unsigned test=0;test<3;test++){
  unsigned before=fd_count();int result,error;
  if(test<2){
   struct rt_function_view_offer offer={test?getppid():getpid(),test?0:0x3fffffff,0};
   errno=0;result=rt_function_view_pull(&offer);error=errno;
   CHECK(result==-1&&error==(test?EPERM:EBADF)&&fd_count()==before);
  }else{
   int pair[2],partial=0;CHECK(!pipe(pair)&&write(pair[1],&partial,sizeof(partial))==sizeof(partial)&&!close(pair[1]));
   struct rt_function_view_offer offer={0};result=rt_function_view_transfer(pair[0],&offer,sizeof(offer),0);error=errno;
   CHECK(result==-1&&error==ECONNRESET&&!close(pair[0])&&fd_count()==before);
  }
  printf("resolve-protocol,%u,%u,%d,%d,1\n",group,test,result,error);
 }
}
#include "resolver_recovery.h"
static void observe(unsigned program)
{
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned char *p=maps[shared][kind];unsigned long address=(unsigned long)p+4096+phase*131072;
  for(unsigned window=0;window<32;window++){
   struct pp_file_measure sample={.address=(unsigned long)p};CHECK(!ioctl(device,PP_FILE_MEASURE,&sample));
   CHECK(sample.result.calls==1024&&sample.result.sum==1024*expected(shared,address));
   printf("resolve-cost,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,phase,version,program,shared,kind,window,address,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int actual=rc==-1&&error==EINVAL?-EINVAL:rc==0?0:1;CHECK(actual==expected(shared,address));
  if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  int file=open("/file-store/resolve-policy",O_RDWR);CHECK(file>=0);
  unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);CHECK(alias!=MAP_FAILED);
  unsigned long byte=1048576+8*group;CHECK(!p[byte]&&!alias[byte]);p[byte]=0xb0+group;
  CHECK(p[byte]==0xb0+group&&alias[byte]==(shared?0xb0+group:0));p[byte]=0;
  CHECK(!p[byte]&&!alias[byte]&&!munmap(alias,PP_ALIGNED_LENGTH));
  printf("resolve-policy,%u,%u,%u,%u,%u,%u,%lu,%d,1\n",group,phase,version,program,shared,kind,address,actual);
 }
}
int main(int argc,char **argv)
{
 if(argc!=9)return 2;alarm(60);setvbuf(stdout,NULL,_IOLBF,0);
 group=atoi(argv[1]);device=atoi(argv[2]);int request_fd=atoi(argv[3]),response_fd=atoi(argv[4]),input=atoi(argv[7]),output=atoi(argv[8]);
 memory_id=atoi(argv[5]);scheduler_id=atoi(argv[6]);
 CHECK(rt_function_view_enter_private(PP_PROCESS_VIEW_FD,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 CHECK(!syscall(SYS_capget,&header,caps)&&getuid()==1000&&geteuid()==1000&&getgid()==1000&&getegid()==1000&&
  !getgroups(0,NULL)&&!caps[0].effective&&!caps[1].effective&&!caps[0].permitted&&!caps[1].permitted&&!caps[0].inheritable&&!caps[1].inheritable);
 printf("resolve-identity,%u,%d,%d,%d,1000,1000,0\n",group,getpid(),getppid(),getpgrp());
 protocol_controls();CHECK(rt_function_view_create(&owner,construct,NULL)==4);resolver_recovery();
 unsigned unchanged=describe(scheduler_id,NULL),old_generation=0;describe(memory_id,&old_generation);
 CHECK(old_generation==0&&token(output,'r',1)&&token(input,'g',0));
 for(phase=0;phase<4;phase++){
  unsigned desired=phase==1?3:phase==2?2-group:group+1;
  int flags=phase%2;CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));apply_calls=0;
  struct rt_function_view_resolver resolver={.request_fd=request_fd,.response_fd=response_fd,.request={memory_id,desired,100+phase},.timeout_ms=20000};
  errno=0;int result=rt_function_view_update_prepared(&owner,rt_function_view_resolve,&resolver,apply,NULL),error=errno;
  CHECK(!resolver.failed);
  if(phase==1)CHECK(result==-1&&(error==EACCES||error==EINVAL)&&!apply_calls);
  else if(phase==3)CHECK(result==-1&&error==EIO&&apply_calls==1);
  else{CHECK(result>=4&&apply_calls==1);version=desired;old_generation=100+phase;}
  unsigned generation=0,program=describe(memory_id,&generation);
  CHECK(generation==old_generation&&describe(scheduler_id,NULL)==unchanged&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==((phase%2)?flags:0));
  printf("resolve-selection,%u,%u,%u,%u,%u,%u,%d,%d,%u,%u,%u\n",group,phase,desired,version,generation,program,result,result<0?error:0,apply_calls,unchanged,(phase%2)?flags:0);
  observe(program);CHECK(token(output,'t',1)&&token(input,'g',0));
 }
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)CHECK(!munmap(maps[shared][kind],PP_ALIGNED_LENGTH));
 close(request_fd);close(response_fd);CHECK(!pthread_mutex_destroy(&owner.update_lock));printf("resolve-worker,%u,%d,0\n",group,getpid());return 0;
}
