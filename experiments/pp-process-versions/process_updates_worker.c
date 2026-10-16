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
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_view_update.h"
static struct rt_function_view_process owner=RT_FUNCTION_VIEW_PROCESS_INITIALIZER(PP_PROCESS_VIEW_FD);
static pthread_barrier_t phase;
static atomic_uint control_stage,reader_stop,reader_windows;
static unsigned group,mode,last_version;
static int device,views[3];
static unsigned char *maps[2][2];
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-EINVAL:0;}
static void fail(int line)
{printf("update-error,%u,%u,%d,%d\n",group,mode,line,errno);_exit(100);}
#define CHECK(value) do {if(!(value))fail(__LINE__);} while(0)
static int token(int fd,char value,int sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static void barrier(void)
{int result=pthread_barrier_wait(&phase);CHECK(!result||result==PTHREAD_BARRIER_SERIAL_THREAD);}
static unsigned char *mapping(unsigned shared,unsigned kind)
{
 unsigned long length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 CHECK(reservation!=MAP_FAILED);
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
 int file=open("/file-store/update-policy",O_RDWR);CHECK(file>=0);
 unsigned char *p=mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,
  (shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);close(file);CHECK(p!=MAP_FAILED);
 if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
 if(end<limit)CHECK(!munmap((void*)end,limit-end));
 struct pp_file_bind request={start,PP_ALIGNED_LENGTH};CHECK(!ioctl(device,PP_FILE_BIND,&request));return p;
}
static void observe(unsigned round,unsigned thread,unsigned desired,unsigned effective,unsigned changed)
{
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned char *p=maps[shared][kind];unsigned long base=(unsigned long)p;
  for(unsigned window=0;window<8;window++){
   struct pp_file_measure sample={.address=base};CHECK(!ioctl(device,PP_FILE_MEASURE,&sample));
   CHECK(sample.result.calls==1024&&sample.result.sum==1024*expected(effective,shared,base+4096)&&sample.result.tsc_khz);
   printf("update-cost,%u,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,mode,round,thread,desired,effective,shared,kind,window,base+4096,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  /* Every observation gets two new boundaries; restored permissions do not
   * remove this diagnostic owner's split VMAs. */
  unsigned long address=base+4096+round*262144+thread*131072;
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int result=rc==-1&&error==EINVAL?-EINVAL:rc==0?0:1;
  CHECK(result==expected(effective,shared,address));
  if(!result)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  int file=open("/file-store/update-policy",O_RDWR);CHECK(file>=0);
  unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);CHECK(alias!=MAP_FAILED);
  unsigned byte=PP_ALIGNED_LENGTH-4096+8*group;CHECK(!p[byte]&&!alias[byte]);
  p[byte]=0x80+group;CHECK(p[byte]==0x80+group&&alias[byte]==(shared?0x80+group:0));
  p[byte]=0;CHECK(!p[byte]&&!alias[byte]&&!munmap(alias,PP_ALIGNED_LENGTH));
  printf("update-policy,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%d,%u,1\n",group,mode,round,thread,desired,effective,shared,kind,address,result,changed);
 }
 last_version=effective;
}
struct update {unsigned round,thread,desired,effective;};
static int apply(void *argument)
{
 struct update *request=argument;
 int count=ioctl(device,PP_FILE_REBIND);if(count<0)return -1;
 observe(request->round,request->thread,request->desired,request->effective,count);
 return count;
}
static void *writer(void *argument)
{
 unsigned thread=(unsigned)(unsigned long)argument;
 printf("update-thread,%u,%u,writer,%u,%ld,%d\n",group,mode,thread,syscall(SYS_gettid),sched_getcpu());
 for(unsigned round=0;round<6;round++){
  struct update request={round,thread,(round+thread+group)%3,(round+thread+group)%3};
  barrier();
  if(mode){CHECK(rt_function_view_update(&owner,views[request.desired],apply,&request)>=0);}
  else if(!thread){
   CHECK(dup2(views[request.desired],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
   atomic_store(&control_stage,1);while(atomic_load(&control_stage)!=2)sched_yield();
   request.effective=(round+1+group)%3;CHECK(apply(&request)>=0);
  }else{
   while(atomic_load(&control_stage)!=1)sched_yield();
   CHECK(dup2(views[request.desired],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
   CHECK(apply(&request)>=0);atomic_store(&control_stage,2);
  }
  barrier();
 }
 return NULL;
}
static void *reader(void *unused)
{
 (void)unused;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 unsigned long allowed=0,denied=0;
 printf("update-thread,%u,%u,reader,0,%ld,%d\n",group,mode,syscall(SYS_gettid),sched_getcpu());
 while(!atomic_load(&reader_stop)){
  struct pp_file_measure sample={.address=(unsigned long)maps[1][1]};
  CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.calls==1024);
  CHECK(sample.result.sum==0||sample.result.sum==-EINVAL*1024);
  if(sample.result.sum)denied++;else allowed++;
  atomic_fetch_add(&reader_windows,1);usleep(100);
 }
 printf("update-reader,%u,%u,%lu,%lu,%u,0\n",group,mode,allowed,denied,atomic_load(&reader_windows));
 return NULL;
}
static unsigned callback_calls;
static int rejected_apply(void *unused)
{(void)unused;callback_calls++;return ioctl(device,PP_FILE_REBIND);}
static void refusals(void)
{
 unsigned version=last_version;
 for(unsigned test=0;test<3;test++){
  int file=open("/file-store/update-policy",O_RDONLY);CHECK(file>=0);
  int source=test==0?-1:file;
  if(test==1)CHECK(!close(file)); /* The lowest free positive descriptor. */
  int flags=test%2?FD_CLOEXEC:0;CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));
  callback_calls=0;errno=0;
  int result=rt_function_view_update(&owner,source,rejected_apply,NULL),error=errno;
  CHECK(result==-1&&error==(test<2?EBADF:EINVAL)&&callback_calls==(test==2));
  CHECK(fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==flags);
  printf("update-refusal,%u,%u,%u,%d,%u,%d\n",group,test,version,error,callback_calls,flags);
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)for(unsigned fresh=0;fresh<2;fresh++){
   unsigned char *p=fresh?mapping(shared,kind):maps[shared][kind];unsigned long base=(unsigned long)p;
   struct pp_file_measure sample={.address=base};CHECK(!ioctl(device,PP_FILE_MEASURE,&sample));
   int want=expected(version,shared,base+4096);CHECK(sample.result.calls==1024&&sample.result.sum==1024*want);
   unsigned long address=base+4096+(fresh?0:6*262144+test*131072);
   errno=0;int rc=mprotect((void*)address,65536,PROT_READ),saved=errno;
   int actual=rc==-1&&saved==EINVAL?-EINVAL:rc==0?0:1;CHECK(actual==want);
   if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
   printf("update-retained,%u,%u,%u,%u,%u,%u,%lu,%d,%lld,1\n",group,test,version,shared,kind,fresh,address,actual,(long long)sample.result.sum);
   if(fresh)CHECK(!munmap(p,PP_ALIGNED_LENGTH));
  }
  if(test!=1)CHECK(!close(file));
 }
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,0));
}
int main(int argc,char **argv)
{
 if(argc!=8)return 2;alarm(75);setvbuf(stdout,NULL,_IOLBF,0);
 group=atoi(argv[1]);device=atoi(argv[2]);for(unsigned i=0;i<3;i++)views[i]=atoi(argv[3+i]);
 int input=atoi(argv[6]),output=atoi(argv[7]);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 CHECK(!syscall(SYS_capget,&header,caps)&&getuid()==1000&&geteuid()==1000&&getgid()==1000&&getegid()==1000&&
  !getgroups(0,NULL)&&!caps[0].effective&&!caps[1].effective&&!caps[0].permitted&&!caps[1].permitted&&!caps[0].inheritable&&!caps[1].inheritable);
 printf("update-identity,%u,%d,%d,%d,1000,1000,0\n",group,getpid(),getppid(),getpgrp());
 for(mode=0;mode<2;mode++){
  CHECK(dup2(views[group],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)maps[shared][kind]=mapping(shared,kind);
  CHECK(!pthread_barrier_init(&phase,NULL,3));
  atomic_store(&reader_stop,0);atomic_store(&reader_windows,0);
  pthread_t writers[2],reading;CHECK(!pthread_create(&reading,NULL,reader,NULL));
  for(unsigned thread=0;thread<2;thread++)CHECK(!pthread_create(&writers[thread],NULL,writer,(void*)(unsigned long)thread));
  for(unsigned round=0;round<6;round++){
   unsigned seen=atomic_load(&reader_windows);while(atomic_load(&reader_windows)==seen)sched_yield();
   CHECK(token(output,'a',1)&&token(input,'b',0));
   atomic_store(&control_stage,0);barrier();barrier();
   CHECK(token(output,'c',1)&&token(input,'d',0));
  }
  for(unsigned thread=0;thread<2;thread++)CHECK(!pthread_join(writers[thread],NULL));
  atomic_store(&reader_stop,1);CHECK(!pthread_join(reading,NULL)&&!pthread_barrier_destroy(&phase));
  if(mode)refusals();
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)CHECK(!munmap(maps[shared][kind],PP_ALIGNED_LENGTH));
 }
 CHECK(!pthread_mutex_destroy(&owner.update_lock));printf("update-worker,%u,%d,0\n",group,getpid());return 0;
}
