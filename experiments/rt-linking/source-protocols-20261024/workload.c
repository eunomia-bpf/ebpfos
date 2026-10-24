/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "control.h"
static uint64_t stamp(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 long expected=strtol(argv[1],NULL,0);unsigned long bad=0;
 setvbuf(stdout,NULL,_IOLBF,0);alarm(60);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(expected==7?1:2,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 10;
 int fd=open("/dev/zero",O_RDONLY),ctl=open("/dev/seek-view-test",O_RDWR);if(fd<0||ctl<0)return 3;
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 4;int64_t pid=getpid();if(write(atoi(ready),&pid,sizeof(pid))!=sizeof(pid))return 5;
 while(access("/tmp/seek-go",F_OK)){struct timespec pause={0,1000000};nanosleep(&pause,NULL);}
 puts("phase,pid,pgrp,version,begin_ns,end_ns,calls,result,position,worker_new,worker_mm,irq_result,irq_hard,errors,worker_refs_before,worker_refs_after,worker_preempt_before,worker_preempt_after,irq_refs_before,irq_refs_after,irq_preempt_before,irq_preempt_after");
 for(unsigned block=0;block<16;++block){
  uint64_t begin=stamp();long last=0;for(unsigned i=0;i<4096;++i){last=lseek(fd,i,SEEK_SET);bad+=last!=expected;}
  uint64_t end=stamp();printf("co-running,%d,%d,%ld,%llu,%llu,4096,%ld,0,0,0,0,0,%lu,0,0,0,0,0,0,0,0\n",getpid(),getpgrp(),expected,(unsigned long long)begin,(unsigned long long)end,last,bad);
 }
 struct seek_context context={.descriptor=fd};if(ioctl(ctl,SEEK_CONTEXT,&context))return 6;
 bad+=context.worker_refs_before!=context.worker_refs_after||context.worker_preempt_before!=context.worker_preempt_after||context.irq_refs_before!=context.irq_refs_after||context.irq_preempt_before!=context.irq_preempt_after;
 bad+=context.result!=expected||context.position||context.worker_new_result||context.worker_mm||context.irq_result||context.irq_hard!=1;
 printf("context,%d,%d,%ld,0,0,1,%lld,%lld,%lld,%llu,%lld,%llu,%lu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",getpid(),getpgrp(),expected,(long long)context.result,(long long)context.position,(long long)context.worker_new_result,(unsigned long long)context.worker_mm,(long long)context.irq_result,(unsigned long long)context.irq_hard,bad,(unsigned long long)context.worker_refs_before,(unsigned long long)context.worker_refs_after,(unsigned long long)context.worker_preempt_before,(unsigned long long)context.worker_preempt_after,(unsigned long long)context.irq_refs_before,(unsigned long long)context.irq_refs_after,(unsigned long long)context.irq_preempt_before,(unsigned long long)context.irq_preempt_after);
 // Clear task selection; the existing object keeps its body.
 if(ioctl(ctl,SEEK_CLEAR,0))return 11;
 bad+=lseek(fd,555,SEEK_SET)!=expected;
 int fresh=open("/dev/zero",O_RDONLY);if(fresh<0)return 7;bad+=lseek(fresh,555,SEEK_SET)!=0;close(fresh);
 pid_t child=fork();if(child<0)return 8;if(!child)_exit(lseek(fd,777,SEEK_SET)!=expected);
 int status;if(waitpid(child,&status,0)!=child||status)bad++;
 long retained=lseek(fd,888,SEEK_SET);bad+=retained!=expected;
 printf("retained-file,%d,%d,%ld,0,0,3,%ld,0,0,0,0,0,%lu,0,0,0,0,0,0,0,0\n",getpid(),getpgrp(),expected,retained,bad);
 close(fd);close(ctl);return bad?9:0;
}
