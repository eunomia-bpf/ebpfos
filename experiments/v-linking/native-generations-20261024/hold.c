// SPDX-License-Identifier: GPL-2.0-only
// Keep a real module frame asleep while RT restores its entry and retires it.
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
static unsigned long long now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000ULL+t.tv_nsec;}
int main(void){
 const char *module=getenv("RT_NATIVE_MODULE"),*version=getenv("RT_NATIVE_GENERATION"),*ready=getenv("RT_WORKLOAD_READY_FD");
 if(!module||!version||!ready)return 1;
 int replies[2];if(pipe(replies))return 2;
 unsigned long long begin=now();pid_t held=fork();if(held<0)return 3;
 if(!held){close(replies[0]);long value=syscall(SYS_sched_get_priority_max,-19003);
  int ok=write(replies[1],&value,sizeof(value))==sizeof(value);close(replies[1]);_exit(ok?0:1);}
 close(replies[1]);int entered=0;char path[256];snprintf(path,sizeof(path),"/sys/module/%s/parameters/entered",module);
 for(unsigned i=0;i<1000&&!entered;++i){FILE *in=fopen(path,"r");if(!in)return 4;
  int parsed=fscanf(in,"%d",&entered);fclose(in);if(parsed!=1)return 5;if(!entered)usleep(1000);}
 if(!entered)return 6;
 long long pid=getpid();if(write(atoi(ready),&pid,sizeof(pid))!=sizeof(pid))return 7;close(atoi(ready));
 while(access("/tmp/rt-native-stop",F_OK))usleep(1000);
 long value;int status;if(read(replies[0],&value,sizeof(value))!=sizeof(value)||waitpid(held,&status,0)!=held||status)return 8;
 long expected=0xabc001+strtol(version,0,10);printf("held_module,%s,generation,%s,result,%ld,expected,%ld,begin_ns,%llu,end_ns,%llu\n",module,version,value,expected,begin,now());
 return value==expected?0:9;
}
