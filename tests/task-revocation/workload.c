// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"hold")){
  int fd=atoi(getenv("RT_WORKLOAD_READY_FD"));int64_t pid=getpid();
  if(write(fd,&pid,sizeof(pid))!=sizeof(pid))return 3;close(fd);
  if(setuid(65534))return 6;
  uint64_t begin=now();errno=0;long first=syscall(SYS_sched_get_priority_min,SCHED_FIFO);int saved=errno;
  long second=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
  printf("fault_result,%ld,errno,%d,next_result,%ld,begin_ns,%llu,end_ns,%llu\n",first,saved,second,(unsigned long long)begin,(unsigned long long)now());
  return first!=-1||saved!=ERANGE||second!=1;
 }
 if(!strcmp(argv[1],"entered")){
  for(unsigned i=0;i<500;++i){FILE *f=fopen("/sys/module/rt_revoke_hold/parameters/entered","r");unsigned entered=0;if(f){fscanf(f,"%u",&entered);fclose(f);}if(entered){puts("entered,1");return 0;}usleep(1000);}
  return 4;
 }
 if(!strcmp(argv[1],"unrevocable")){
  for(unsigned i=0;i<2;++i){errno=0;long result=syscall(SYS_sched_get_priority_min,SCHED_FIFO);printf("refused_result,%ld,errno,%d\n",result,errno);if(result!=-1||errno!=EOPNOTSUPP)return 7;}return 0;
 }
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int pinned=!strcmp(argv[1],"pinned");
  for(unsigned attempt=0;attempt<500;++attempt){
   errno=0;int rc=syscall(SYS_delete_module,"rt_revoke_hold",O_NONBLOCK);int error=rc?-errno:0;
   printf("module_unload_attempt,%u,result,%d,observed_ns,%llu\n",attempt,error,(unsigned long long)now());fflush(stdout);
   if(pinned)return error!=-EWOULDBLOCK;
   if(!error)return 0;if(error!=-EWOULDBLOCK)return 8;usleep(10000);
  }return 9;
 }
 int peer=!strcmp(argv[1],"global");long expected=peer?1:strtol(argv[1],NULL,10);
 unsigned samples=peer?100:15,calls=peer?1000000:100000;
 for(unsigned sample=0;sample<samples;++sample){
  unsigned long sum=0;uint64_t begin=now();
  for(unsigned i=0;i<calls;++i)sum+=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
  uint64_t end=now();if(sum!=calls*(unsigned long)expected)return 5;
  printf("%ld,%u,%u,%llu,%llu\n",expected,sample,calls,(unsigned long long)begin,(unsigned long long)end);
 }
 return 0;
}
