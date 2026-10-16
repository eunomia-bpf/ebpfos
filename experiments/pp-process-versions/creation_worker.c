// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <linux/capability.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_create.h"
static struct rt_function_view_process owner=RT_FUNCTION_VIEW_PROCESS_INITIALIZER(PP_PROCESS_VIEW_FD);
static unsigned group,mode,round_number,success,before,after;
static int device,views[3];
static unsigned char *maps[2][2][2];
static atomic_uint stage,constructor_calls;
static void fail(int line)
{printf("creation-error,%u,%u,%u,%u,%d,%d\n",group,mode,round_number,success,line,errno);_exit(100);}
#define CHECK(value) do{if(!(value))fail(__LINE__);}while(0)
static int token(int fd,char value,int sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-EINVAL:0;}
static int generation(void)
{
 char buffer[2048],path[80];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",PP_PROCESS_VIEW_FD);
 int file=open(path,O_RDONLY);CHECK(file>=0);int length=read(file,buffer,sizeof(buffer)-1);close(file);CHECK(length>0);
 buffer[length]=0;char *value=strstr(buffer,"generation:\t");CHECK(value);return atoi(value+12);
}
static unsigned char *mapping(unsigned shared,unsigned kind)
{
 unsigned long length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(reservation!=MAP_FAILED);
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
 int file=open("/file-store/update-policy",O_RDWR);CHECK(file>=0);
 unsigned char *p=mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,
  (shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);close(file);CHECK(p!=MAP_FAILED);
 if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
 if(end<limit)CHECK(!munmap((void*)end,limit-end));
 struct pp_file_bind request={start,PP_ALIGNED_LENGTH};CHECK(!ioctl(device,PP_FILE_BIND,&request));return p;
}
static int rebind(void *unused)
{(void)unused;return ioctl(device,PP_FILE_REBIND);}
static int construct(void *unused)
{
 (void)unused;atomic_fetch_add(&constructor_calls,1);
 unsigned version=generation();
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)maps[1][shared][kind]=mapping(shared,kind);
 CHECK(generation()==(int)version);
 printf("creation-constructed,%u,%u,%u,%u,%u,4\n",group,mode,round_number,success,version);return 4;
}
static void *creator(void *unused)
{
 (void)unused;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 while(atomic_load(&stage)!=1)sched_yield();
 int locked=pthread_mutex_trylock(&owner.update_lock);CHECK(locked==EBUSY);
 printf("creation-attempt,%u,%u,%u,%u,%ld,%d,%d\n",group,mode,round_number,success,syscall(SYS_gettid),sched_getcpu(),locked);
 if(mode){
  /* The owner is known busy. Let the updater finish; the constructor either
   * blocks on it or acquires it afterward. It cannot run under a pending view. */
  atomic_store(&stage,2);CHECK(rt_function_view_create(&owner,construct,NULL)==4);
 }else{CHECK(construct(NULL)==4);atomic_store(&stage,2);}
 return NULL;
}
static int apply(void *unused)
{
 (void)unused;CHECK(generation()==(int)after);
 atomic_store(&stage,1);while(atomic_load(&stage)!=2)sched_yield();
 unsigned calls=atomic_load(&constructor_calls);CHECK(calls==!mode);
 printf("creation-pending,%u,%u,%u,%u,%u,%u\n",group,mode,round_number,success,after,calls);
 if(!success){errno=EIO;return -1;}
 return rebind(NULL);
}
static void *updater(void *unused)
{
 (void)unused;errno=0;
 int result=rt_function_view_update(&owner,views[after],apply,NULL),error=errno;
 CHECK(success?result==4:result==-1&&error==EIO);
 printf("creation-update,%u,%u,%u,%u,%u,%u,%d,%d\n",group,mode,round_number,success,before,after,result,success?0:error);return NULL;
}
static void observe(unsigned role,unsigned version,unsigned final)
{
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned char *p=maps[role][shared][kind];unsigned long address=(unsigned long)p+4096;
  for(unsigned window=0;window<8;window++){
   struct pp_file_measure sample={.address=(unsigned long)p};
   CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.calls==1024&&sample.result.sum==1024*expected(version,shared,address));
   printf("creation-cost,%u,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,mode,round_number,success,role,version,shared,kind,window,address,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int actual=rc==-1&&error==EINVAL?-EINVAL:rc==0?0:1;CHECK(actual==expected(version,shared,address));
  if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  int file=open("/file-store/update-policy",O_RDWR);CHECK(file>=0);
  unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);CHECK(alias!=MAP_FAILED);
  unsigned long byte=1048576+8*group;CHECK(!p[byte]&&!alias[byte]);p[byte]=0xa0+group;
  CHECK(p[byte]==0xa0+group&&alias[byte]==(shared?0xa0+group:0));p[byte]=0;
  CHECK(!p[byte]&&!alias[byte]&&!munmap(alias,PP_ALIGNED_LENGTH));
  printf("creation-policy,%u,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%d,1\n",group,mode,round_number,success,role,version,final,shared,kind,address,actual);
 }
}
static int rejected_constructor(void *unused)
{
 (void)unused;
 void *p=mmap(NULL,12288,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(p!=MAP_FAILED);
 CHECK(!mprotect((char*)p+4096,4096,PROT_READ|PROT_WRITE));
 struct pp_file_bind request={(unsigned long)p+4096,4096};
 int result=ioctl(device,PP_FILE_BIND,&request),error=errno;CHECK(result==-1&&error==EOPNOTSUPP);
 CHECK(!munmap(p,12288));errno=error;return result;
}
int main(int argc,char **argv)
{
 if(argc!=8)return 2;alarm(75);setvbuf(stdout,NULL,_IOLBF,0);
 group=atoi(argv[1]);device=atoi(argv[2]);for(unsigned i=0;i<3;i++)views[i]=atoi(argv[3+i]);
 int input=atoi(argv[6]),output=atoi(argv[7]);
 CHECK(rt_function_view_enter_private(views[group],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 CHECK(!syscall(SYS_capget,&header,caps)&&getuid()==1000&&geteuid()==1000&&getgid()==1000&&getegid()==1000&&
  !getgroups(0,NULL)&&!caps[0].effective&&!caps[1].effective&&!caps[0].permitted&&!caps[1].permitted&&!caps[0].inheritable&&!caps[1].inheritable);
 printf("creation-identity,%u,%d,%d,%d,1000,1000,0\n",group,getpid(),getppid(),getpgrp());
 errno=0;int rejected=rt_function_view_create(&owner,rejected_constructor,NULL),error=errno;
 CHECK(rejected==-1&&error==EOPNOTSUPP&&generation()==(int)group);
 printf("creation-refusal,%u,%d,%d,%u,1\n",group,rejected,error,group);
 for(mode=0;mode<2;mode++)for(round_number=0;round_number<6;round_number++){
  CHECK(token(output,'a',1)&&token(input,'b',0));
  before=(round_number+group)%3;after=(before+1+round_number/3)%3;
  for(success=0;success<2;success++){
   CHECK(rt_function_view_update(&owner,views[before],rebind,NULL)>=0);
   for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)maps[0][shared][kind]=mapping(shared,kind);
   int flags=(round_number+success)%2;CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
   atomic_store(&stage,0);atomic_store(&constructor_calls,0);
   pthread_t writing,creating;CHECK(!pthread_create(&creating,NULL,creator,NULL)&&!pthread_create(&writing,NULL,updater,NULL));
   CHECK(!pthread_join(writing,NULL)&&!pthread_join(creating,NULL)&&atomic_load(&constructor_calls)==1);
   unsigned final=success?after:before,born=mode?final:after;
   CHECK(generation()==(int)final&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(success?0:flags));
   printf("creation-selection,%u,%u,%u,%u,%u,%u,%u,%u,%d\n",group,mode,round_number,success,before,after,final,born,success?0:flags);
   observe(0,final,final);observe(1,born,final);
   for(unsigned role=0;role<2;role++)for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)CHECK(!munmap(maps[role][shared][kind],PP_ALIGNED_LENGTH));
  }
  CHECK(token(output,'c',1)&&token(input,'d',0));
 }
 CHECK(!pthread_mutex_destroy(&owner.update_lock));printf("creation-worker,%u,%d,0\n",group,getpid());return 0;
}
