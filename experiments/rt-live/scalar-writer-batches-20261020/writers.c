// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
static int events(void)
{
 static const uint64_t bits[]={PERF_SAMPLE_TID,PERF_SAMPLE_TIME,PERF_SAMPLE_ID,PERF_SAMPLE_STREAM_ID,PERF_SAMPLE_CPU,PERF_SAMPLE_IDENTIFIER};
 for(unsigned mask=0;mask<64;mask++){
  uint64_t sample=0;for(unsigned i=0;i<6;i++)if(mask&(1U<<i))sample|=bits[i];
  struct perf_event_attr a={.type=PERF_TYPE_SOFTWARE,.size=sizeof(a),.config=PERF_COUNT_SW_DUMMY,.disabled=1,.exclude_kernel=1,.exclude_hv=1,.comm=1,.sample_id_all=1,.sample_type=sample};
  int fd=syscall(SYS_perf_event_open,&a,0,-1,-1,PERF_FLAG_FD_CLOEXEC);if(fd<0){perror("perf open");return 10;}
  struct perf_event_mmap_page*m=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(m==MAP_FAILED)return 11;
  uint64_t id=0;if(ioctl(fd,PERF_EVENT_IOC_ID,&id)||!id||ioctl(fd,PERF_EVENT_IOC_ENABLE,0)||prctl(PR_SET_NAME,"rt-scalar",0,0,0))return 12;
  uint64_t head=__atomic_load_n(&m->data_head,__ATOMIC_ACQUIRE),tail=m->data_tail;unsigned records=0;
  while(tail<head){
   unsigned char record[256];struct perf_event_header h;unsigned char*ring=(void*)((char*)m+4096);
   for(unsigned j=0;j<sizeof(h);j++)((unsigned char*)&h)[j]=ring[(tail+j)%4096];
   if(h.size<sizeof(h)||h.size>sizeof(record)||tail+h.size>head)return 13;
   for(unsigned j=0;j<h.size;j++)record[j]=ring[(tail+j)%4096];
   if(h.type==PERF_RECORD_COMM){
    uint32_t pid,tid;memcpy(&pid,record+8,4);memcpy(&tid,record+12,4);
    if(pid!=(uint32_t)getpid()||tid!=pid||strcmp((char*)record+16,"rt-scalar")||h.size!=32+8*__builtin_popcount(mask))return 14;
    unsigned at=32;
    for(unsigned i=0;i<6;i++)if(mask&(1U<<i)){
     uint64_t value;memcpy(&value,record+at,8);at+=8;
     if(i==0&&(uint32_t)value!=pid)return 15;
     if((i==2||i==3||i==5)&&value!=id)return 16;
    }
    records++;
   }
   tail+=h.size;
  }
  if(records!=1)return 17;
  __atomic_store_n(&m->data_tail,tail,__ATOMIC_RELEASE);
  if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0)||munmap(m,8192)||close(fd))return 18;
  printf("perf,%u,%u,0\n",mask,32+8*__builtin_popcount(mask));
 }
 return 0;
}
static int executions(void)
{
 for(unsigned i=0;i<48;i++){
  pid_t child=fork();if(child<0)return 20;
  if(!child){
   struct rlimit limit={.rlim_cur=(i&1)?262144:8388608,.rlim_max=8388608};if(setrlimit(RLIMIT_STACK,&limit))_exit(90);
   unsigned count=i%3==0?20000:(i%3==1?64:1);char**av=calloc(count+2,sizeof(*av));if(!av)_exit(91);
   av[0]="/writer-workload";for(unsigned j=1;j<=count;j++)av[j]="--exec-child";
   char*env[]={"RT_WRITER_CHILD=1",0};execve(av[0],av,env);_exit(errno==E2BIG?42:92);
  }
  int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status))return 21;
  unsigned expected=(i&1)&&i%3==0?42:0;if((unsigned)WEXITSTATUS(status)!=expected){fprintf(stderr,"exec %u status %d expected %u\n",i,status,expected);return 22;}
  printf("exec,%u,%u,%u\n",i,(i&1)?262144:8388608,expected);
 }
 return 0;
}
static int timer(void)
{
 struct perf_event_attr a={.type=PERF_TYPE_SOFTWARE,.size=sizeof(a),.config=PERF_COUNT_SW_CPU_CLOCK,.sample_period=1000000,.exclude_kernel=1,.exclude_hv=1};
 int fd=syscall(SYS_perf_event_open,&a,0,-1,-1,PERF_FLAG_FD_CLOEXEC);if(fd<0){perror("clock event");return 30;}
 struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 31;
 volatile uint64_t sum=1;do{for(unsigned i=0;i<10000;i++)sum=sum*33+i;if(clock_gettime(CLOCK_MONOTONIC,&now))return 32;}while((now.tv_sec-start.tv_sec)*1000000000LL+now.tv_nsec-start.tv_nsec<100000000);
 uint64_t value=0;if(read(fd,&value,8)!=8||!value||close(fd))return 33;
 puts("timer,0,1,0");return 0;
}
int main(void)
{
 if(getenv("RT_WRITER_CHILD"))return 0;
 puts("kind,case,extent,result");int rc=events();if(!rc)rc=executions();if(!rc)rc=timer();return rc;
}
