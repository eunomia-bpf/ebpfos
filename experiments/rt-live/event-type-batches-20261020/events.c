// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <unistd.h>
static int make(int group,uint64_t format)
{
 struct perf_event_attr attr={.type=PERF_TYPE_SOFTWARE,.size=sizeof(attr),
  .config=PERF_COUNT_SW_DUMMY,.read_format=format,.disabled=1,.exclude_kernel=1,.exclude_hv=1};
 return syscall(SYS_perf_event_open,&attr,0,-1,group,PERF_FLAG_FD_CLOEXEC);
}
static int check(int leader,const int *fds,unsigned count,uint64_t format)
{
 uint64_t data[4096]={0},ids[1024];
 for(unsigned i=0;i<count;i++)if(ioctl(fds[i],PERF_EVENT_IOC_ID,&ids[i]))return 1;
 unsigned words=1+!!(format&PERF_FORMAT_TOTAL_TIME_ENABLED)+!!(format&PERF_FORMAT_TOTAL_TIME_RUNNING);
 words+=count*(1+!!(format&PERF_FORMAT_ID)+!!(format&PERF_FORMAT_LOST));
 if(read(leader,data,sizeof(data))!=(ssize_t)(words*8)||data[0]!=count)return 2;
 unsigned at=1;uint64_t enabled=0,running=0;
 if(format&PERF_FORMAT_TOTAL_TIME_ENABLED)enabled=data[at++];
 if(format&PERF_FORMAT_TOTAL_TIME_RUNNING)running=data[at++];
 if((format&PERF_FORMAT_TOTAL_TIME_ENABLED)&&(format&PERF_FORMAT_TOTAL_TIME_RUNNING)&&running>enabled)return 3;
 for(unsigned i=0;i<count;i++){
  if(data[at++])return 4;
  if(format&PERF_FORMAT_ID){uint64_t id=data[at++];unsigned n=0;while(n<count&&ids[n]!=id)n++;if(n==count)return 5;ids[n]=0;}
  if((format&PERF_FORMAT_LOST)&&data[at++])return 6;
 }
 errno=0;if(read(leader,data,8)!=-1||errno!=ENOSPC)return 7;
 return 0;
}
int main(void)
{
 puts("case,members,format,first_rejected,leader_rejected,readback");
 for(unsigned round=0;round<32;round++){
  unsigned count=1+round%5;uint64_t format=PERF_FORMAT_GROUP;
  if(round&1)format|=PERF_FORMAT_TOTAL_TIME_ENABLED;
  if(round&2)format|=PERF_FORMAT_TOTAL_TIME_RUNNING;
  if(round&4)format|=PERF_FORMAT_ID;
  if(round&8)format|=PERF_FORMAT_LOST;
  int fd[5];for(unsigned i=0;i<count;i++){fd[i]=make(i?fd[0]:-1,i?0:format);if(fd[i]<0){perror("small event");return 10;}}
  if(ioctl(fd[0],PERF_EVENT_IOC_RESET,PERF_IOC_FLAG_GROUP)||ioctl(fd[0],PERF_EVENT_IOC_ENABLE,PERF_IOC_FLAG_GROUP)||ioctl(fd[0],PERF_EVENT_IOC_DISABLE,PERF_IOC_FLAG_GROUP))return 11;
  int rc=check(fd[0],fd,count,format);if(rc){fprintf(stderr,"small read %u rc %d\n",round,rc);return 12;}
  printf("%u,%u,%llu,0,0,1\n",round,count,(unsigned long long)format);
  for(unsigned i=count;i--;)close(fd[i]);
 }
 uint64_t format=PERF_FORMAT_GROUP|PERF_FORMAT_ID|PERF_FORMAT_LOST;int fd[1024];unsigned count=0;
 for(;count<1024;count++){
  fd[count]=make(count?fd[0]:-1,count?0:format);
  if(fd[count]<0)break;
 }
 if(count!=682||errno!=E2BIG){fprintf(stderr,"limit count %u errno %d\n",count,errno);return 13;}
 errno=0;int bad=make(fd[0],format);if(bad>=0||errno!=E2BIG)return 14;
 if(check(fd[0],fd,count,format))return 15;
 close(fd[--count]);fd[count]=make(fd[0],0);if(fd[count]<0)return 16;count++;
 if(check(fd[0],fd,count,format))return 17;
 printf("32,%u,%llu,1,1,1\n",count,(unsigned long long)format);
 for(unsigned i=count;i--;)close(fd[i]);
 return 0;
}
