// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include "abi.h"
#include "aligned.h"
#ifdef PP_THREE_VIEWS
#include "three_policy_callers.h"
#endif
#ifdef PP_DELEGATED_VIEWS
#include "delegated_view.h"
#endif
#ifdef PP_LATE_VIEWS
static int rendezvous(int,int,char);
#include <pthread.h>
#include <stdatomic.h>
#include <sys/syscall.h>
#include "late_view.h"
struct old_policy_calls {
 int device;
 unsigned group,version;
 unsigned char *mapping;
 struct pp_late_progress *progress;
 atomic_uint stop,error;
};
static void *old_policy_loop(void *argument)
{
 struct old_policy_calls *calls=argument;
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(calls->group+2,&mask);
 if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask)){atomic_store(&calls->error,1);return NULL;}
 while(!atomic_load(&calls->stop)){
  struct pp_file_measure sample={.address=(unsigned long)calls->mapping};
  if(ioctl(calls->device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||
     sample.result.sum!=1024*pp_aligned_result(calls->version,sample.address+4096)){
   atomic_store(&calls->error,2);break;
  }
  __atomic_add_fetch(&calls->progress->batches[calls->group],1,__ATOMIC_SEQ_CST);
 }
 return NULL;
}
static int late_import(int device,unsigned group,unsigned version,unsigned char *measured,
                      int input,int output,int *imported)
{
 int file=open("/file-store/late-progress",O_RDWR);if(file<0)return 1;
 struct pp_late_progress *progress=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);
 if(progress==MAP_FAILED)return 2;
 struct old_policy_calls calls={.device=device,.group=group,.version=version,.mapping=measured,.progress=progress};
 atomic_init(&calls.stop,0);atomic_init(&calls.error,0);pthread_t thread;
 if(pthread_create(&thread,NULL,old_policy_loop,&calls))return 3;
 while(!__atomic_load_n(&progress->batches[group],__ATOMIC_SEQ_CST)){
  if(atomic_load(&calls.error))return 4;sched_yield();
 }
 /* Both running groups report their first completed old-policy batch before
  * the supervisor loads the new program or publishes its view. */
 if(write(output,"d",1)!=1)return 5;
 struct pp_late_notice notice;
 if(pp_late_transfer(input,&notice,sizeof(notice),0))return 6;
 atomic_store(&calls.stop,1);
 if(pthread_join(thread,NULL)||atomic_load(&calls.error)||notice.version!=2)return 7;
 printf("late-old-calls,%u,%u,%lu,1024,0\n",group,version,__atomic_load_n(&progress->batches[group],__ATOMIC_SEQ_CST));
#ifdef PP_DELEGATED_VIEWS
 int supervisor=syscall(SYS_pidfd_open,notice.supervisor,0);if(supervisor<0)return 15;
 errno=0;int denied=syscall(SYS_pidfd_getfd,supervisor,notice.descriptor,0),denial=errno;close(supervisor);
 if(denied!=-1||denial!=EPERM)return 16;
 struct pp_file_measure unchanged={.address=(unsigned long)measured};
 if(ioctl(device,PP_FILE_MEASURE,&unchanged)||unchanged.result.sum!=1024*pp_aligned_result(version,unchanged.address+4096))return 17;
 printf("delegated-refusal,%u,root-owner,%d,1\n",group,-denial);
#endif
 int owner=syscall(SYS_pidfd_open,notice.owner,0);if(owner<0)return 8;
 for(unsigned attempt=0;attempt<2;attempt++){
  if(attempt){char token;if(read(input,&token,1)!=1||token!='i')return 9;}
  errno=0;int duplicate=syscall(SYS_pidfd_getfd,owner,attempt?notice.descriptor:0x3fffffff,0),error=errno;
  if(duplicate!=-1||error!=EBADF)return 10;
  struct pp_file_measure sample={.address=(unsigned long)measured};
  if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.sum!=1024*pp_aligned_result(version,sample.address+4096))return 11;
  printf("late-refusal,%u,%s,%d,1\n",group,attempt?"closed-source":"missing-source",-error);
  if(!attempt){
   *imported=syscall(SYS_pidfd_getfd,owner,notice.descriptor,0);
   if(*imported<0)return 12;
   printf("late-import,%u,%d,%d,%u,1\n",group,notice.owner,notice.descriptor,notice.version);
   if(write(output,"i",1)!=1)return 13;
  }
 }
 close(owner);if(munmap(progress,4096))return 14;
 return rendezvous(input,output,'x');
}
#endif
static int rendezvous(int input,int output,char value)
{char actual;return write(output,&value,1)!=1||read(input,&actual,1)!=1||actual!=value;}
static unsigned char *mapping_mode(int device,int aligned_argument,int shared)
{
 unsigned long reservation_length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(NULL,reservation_length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(reservation==MAP_FAILED)return MAP_FAILED;
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;
 if(aligned_argument)start+=61440;
 int fd=open("/file-store/aligned-policy",O_RDWR);
 unsigned char *p=fd<0?MAP_FAILED:mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,(shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,fd,0);
 if(fd>=0)close(fd);
 if(p==MAP_FAILED){munmap(reservation,reservation_length);return MAP_FAILED;}
 if(start>(unsigned long)reservation)munmap(reservation,start-(unsigned long)reservation);
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+reservation_length;
 if(end<limit)munmap((void*)end,limit-end);
 struct pp_file_bind bind={start,PP_ALIGNED_LENGTH};
 if(ioctl(device,PP_FILE_BIND,&bind)){munmap(p,PP_ALIGNED_LENGTH);return MAP_FAILED;}
 return p;
}
static unsigned char *mapping(int device,int aligned_argument)
{return mapping_mode(device,aligned_argument,1);}
#ifdef PP_FIELD_POLICY
#include "field_callers.h"
#endif
#ifdef PP_FORK_VIEWS
#include "fork_callers.h"
#endif
static int policy(unsigned char *p,unsigned version,unsigned page)
{
 unsigned long address=(unsigned long)p+page*4096;
 errno=0;int result=mprotect((void*)address,PP_ALIGNED_SPAN,PROT_READ),error=errno;
 if(pp_aligned_result(version,address))return result!=-1||error!=EINVAL;
 return result||mprotect((void*)address,PP_ALIGNED_SPAN,PROT_READ|PROT_WRITE);
}
int main(int argc,char **argv)
{
 if(argc!=8)return 2;alarm(40);setvbuf(stdout,NULL,_IOLBF,0);
 unsigned group=atoi(argv[1]);int device=atoi(argv[2]),views[3]={atoi(argv[3]),atoi(argv[4]),atoi(argv[5])},input=atoi(argv[6]),output=atoi(argv[7]);
#ifdef PP_DELEGATED_VIEWS
 if(pp_view_drop_credentials("worker",group))return 17;
#endif
 unsigned char *pages=mapping(device,0),*bench[2]={mapping(device,0),mapping(device,1)};
 if(pages==MAP_FAILED||bench[0]==MAP_FAILED||bench[1]==MAP_FAILED)return 3;
 unsigned previous=pp_aligned_versions[group][0],vmas=3;
#ifdef PP_DELEGATED_VIEWS
 errno=0;int publication=ioctl(device,PP_VIEW_CREATE,NULL),denial=errno;
 if(publication!=-1||denial!=EPERM)return 18;
 struct pp_file_measure unchanged={.address=(unsigned long)bench[0]};
 if(ioctl(device,PP_FILE_MEASURE,&unchanged)||unchanged.result.sum!=1024*pp_aligned_result(previous,unchanged.address+4096))return 19;
 printf("delegated-refusal,%u,create-view,%d,1\n",group,-denial);
#endif
 for(unsigned phase=0;phase<PP_ALIGNED_PHASES;phase++){
  unsigned version=pp_aligned_versions[group][phase];
  if(dup2(views[version],PP_PROCESS_VIEW_FD)<0||rendezvous(input,output,'r'))return 4;
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((group+phase)%4,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 5;
  int changed=ioctl(device,PP_FILE_REBIND,0);if(changed!=(int)(version==previous?0:vmas))return 6;
  for(unsigned kind=0;kind<2;kind++)for(unsigned window=0;window<128;window++){
   struct pp_file_measure sample={.address=(unsigned long)bench[kind]};
   unsigned long address=sample.address+4096;int expected=pp_aligned_result(version,address);
   if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*expected)return 7;
   printf("aligned-cost,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,phase,version,kind,window,address,(unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  /* Both split boundaries must be aligned, so requests cover 64 KiB.
   * Disjoint requests leave fresh boundaries in every update phase. */
  for(unsigned offset=0;offset<=18;offset+=18){
   unsigned page=64*(phase+1)+offset;unsigned long address=(unsigned long)pages+page*4096;
   if(policy(pages,version,page))return 8;
   int expected=pp_aligned_result(version,address);if(!expected)vmas+=2;
   printf("aligned-policy,%u,%u,%u,%lu,%d,1\n",group,phase,version,address,expected);
  }
  previous=version;pages[4096+group*8]=0xa0+phase;
  if(rendezvous(input,output,'s'))return 9;
  for(unsigned long i=0;i<PP_ALIGNED_LENGTH;i++){
   unsigned char expected=(i==4096||i==4104)?0xa0+phase:0;
   if(pages[i]!=expected)return 10;
  }
  printf("aligned-phase,%u,%u,%u,%d,%u,%lu,1\n",group,phase,version,changed,vmas,PP_ALIGNED_LENGTH);
#ifdef PP_LATE_VIEWS
  if(!phase){if(late_import(device,group,version,bench[0],input,output,&views[2]))return 16;}
  else
#endif
  if(write(output,"d",1)!=1)return 11;
 }
#ifdef PP_THREE_VIEWS
 if(three_rebind(device,views,group,previous,vmas))return 20;
#endif
#ifdef PP_FIELD_POLICY
 if(field_cases(device,views,group,input,output))return 21;
#endif
#ifdef PP_FORK_VIEWS
 int fork_error=fork_cases(device,views,group,previous);
 if(fork_error){printf("fork-error,%u,worker,%d\n",group,fork_error);return 22;}
#endif
 for(unsigned i=0;i<3;i++)close(views[i]);close(PP_PROCESS_VIEW_FD);
 if(rendezvous(input,output,'m'))return 12;
 for(unsigned offset=0;offset<=18;offset+=18)if(policy(pages,previous,64*(PP_ALIGNED_PHASES+1)+offset))return 13;
 if(munmap(pages,PP_ALIGNED_LENGTH)||munmap(bench[0],PP_ALIGNED_LENGTH)||munmap(bench[1],PP_ALIGNED_LENGTH))return 14;
 if(rendezvous(input,output,'k'))return 15;
 printf("aligned-worker,%u,%d,%d,2,1\n",group,getpid(),getpgrp());return 0;
}
