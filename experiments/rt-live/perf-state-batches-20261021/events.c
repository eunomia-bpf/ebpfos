// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
int main(void)
{
 puts("case,initial_period,updated_period,value,time_valid,frozen");
 for(unsigned i=0;i<64;i++){
  uint64_t initial=1000+125*i,period=initial+500;
  struct perf_event_attr attr={.type=PERF_TYPE_SOFTWARE,.size=sizeof(attr),.config=PERF_COUNT_SW_DUMMY,.sample_period=initial,.disabled=1,.exclude_kernel=1,.exclude_hv=1,.read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
  int fd=syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);if(fd<0){perror("perf dummy");return 1;}
  if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0)||ioctl(fd,PERF_EVENT_IOC_PERIOD,&period)){perror("perf period");return 1;}
  volatile uint64_t sum=1;for(unsigned j=0;j<10000;j++)sum=sum*33+j;
  if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0))return 1;
  uint64_t first[3]={0},second[3]={0};if(read(fd,first,sizeof(first))!=sizeof(first)||read(fd,second,sizeof(second))!=sizeof(second))return 1;
  int valid=first[0]==0&&first[1]>0&&first[2]>0&&first[2]<=first[1];int frozen=first[0]==second[0]&&first[1]==second[1]&&first[2]==second[2];if(!valid||!frozen)return 1;
  fprintf(stderr,"perf case %u enabled %llu running %llu value %llu checksum %llu\n",i,(unsigned long long)first[1],(unsigned long long)first[2],(unsigned long long)first[0],(unsigned long long)sum);
  if(ioctl(fd,PERF_EVENT_IOC_RESET,0)||ioctl(fd,PERF_EVENT_IOC_ENABLE,0)||ioctl(fd,PERF_EVENT_IOC_DISABLE,0))return 1;
  uint64_t value[3]={0};if(read(fd,value,sizeof(value))!=sizeof(value)||value[0]!=0||value[1]<first[1]||value[2]<first[2]||value[2]>value[1]||close(fd))return 1;
  printf("%u,%llu,%llu,0,1,1\n",i,(unsigned long long)initial,(unsigned long long)period);
 }
 return 0;
}
