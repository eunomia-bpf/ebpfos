// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
static int faults(unsigned pages)
{
 volatile unsigned char*p=mmap(0,pages*4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)return -1;
 for(unsigned i=0;i<pages;i++)p[4096*i]=(unsigned char)(i+1);
 for(unsigned i=0;i<pages;i++)if(p[4096*i]!=(unsigned char)(i+1))return -1;
 return munmap((void*)p,pages*4096);
}
static int count(int fd,uint64_t*out)
{uint64_t v[3];if(read(fd,v,sizeof(v))!=sizeof(v)||v[2]>v[1])return -1;*out=v[0];return 0;}
int main(void)
{
 puts("case,event,pages,disabled_stable,enabled_increased,paused_stable,resumed_increased,reset_zero,alias");
 for(unsigned i=0;i<64;i++){
  unsigned event=(i&1)?PERF_COUNT_SW_PAGE_FAULTS_MIN:PERF_COUNT_SW_PAGE_FAULTS,pages=1+8*(i%4);
  struct perf_event_attr a={.type=PERF_TYPE_SOFTWARE,.size=sizeof(a),.config=event,.disabled=1,.exclude_kernel=1,.exclude_hv=1,.sample_period=128,.read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
  int fd=syscall(SYS_perf_event_open,&a,0,-1,-1,PERF_FLAG_FD_CLOEXEC);if(fd<0){perror("software event");return 10;}
  int alias=dup(fd);if(alias<0||close(fd))return 11;fd=alias;
  uint64_t zero=0,active=0,paused=0,resumed=0;
  if(faults(pages)||count(fd,&zero)||zero)return 12;
  if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0)||faults(pages)||count(fd,&active)||active<pages)return 13;
  uint64_t period=256;if(ioctl(fd,PERF_EVENT_IOC_PERIOD,&period)||ioctl(fd,PERF_EVENT_IOC_DISABLE,0)||count(fd,&paused))return 14;
  uint64_t later=0;if(faults(pages)||count(fd,&later)||later!=paused)return 15;
  if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0)||faults(pages)||count(fd,&resumed)||resumed<paused+pages)return 16;
  if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0)||ioctl(fd,PERF_EVENT_IOC_RESET,0)||count(fd,&zero)||zero||close(fd))return 17;
  printf("%u,%u,%u,1,1,1,1,1,1\n",i,event,pages);
 }
 return 0;
}
