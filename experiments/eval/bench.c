// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000ULL+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"heartbeat")){
  FILE *out=fopen("/output/heartbeat.csv","w");if(!out)return 1;fprintf(out,"sequence,deadline_ns,actual_ns,lateness_ns,gap_ns\n");
  uint64_t previous=now(),deadline=previous;unsigned sequence=0;
  while(access("/tmp/heartbeat-stop",F_OK)){
   deadline+=1000000;struct timespec t={deadline/1000000000,deadline%1000000000};int rc;
   do{rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&t,0);}while(rc==EINTR);if(rc)return 1;
   uint64_t actual=now();fprintf(out,"%u,%llu,%llu,%llu,%llu\n",sequence++,(unsigned long long)deadline,(unsigned long long)actual,(unsigned long long)(actual-deadline),(unsigned long long)(actual-previous));previous=actual;
   // Avoid counting catch-up wakes as independent 1ms periods.
   if(actual>deadline+1000000)deadline=actual;
  }return fclose(out)!=0;
 }
 uint64_t sum=0;for(unsigned i=0;i<100000;++i)sum+=syscall(SYS_getpid);
 int fd[2];if(pipe(fd))return 1;char value='x',copy=0;
 for(unsigned i=0;i<10000;++i)if(write(fd[1],&value,1)!=1||read(fd[0],&copy,1)!=1||copy!=value)return 1;
 close(fd[0]);close(fd[1]);if(!sum)return 1;puts("100000 getpid; 10000 pipe write/read pairs; checked");return 0;
}
