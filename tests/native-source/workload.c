// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(void){
 unsigned generation=atoi(getenv("RT_NATIVE_GENERATION"));long expected=generation?generation+1:1;
 FILE *out=fopen("/output/source-cost.csv","a");if(!out)return 2;
 int policies[]={SCHED_FIFO,SCHED_RR,SCHED_OTHER,SCHED_BATCH,SCHED_IDLE,100000};
 for(unsigned i=0;i<sizeof(policies)/sizeof(*policies);++i){
  errno=0;long value=syscall(SYS_sched_get_priority_min,policies[i]);
  long wanted=i<2?expected:i<5?0:-1;int error=i==5?EINVAL:0;
  printf("generation,%u,policy,%d,actual,%ld,expected,%ld,errno,%d\n",generation,policies[i],value,wanted,errno);
  if(value!=wanted||errno!=error)return 3;
 }
 for(unsigned sample=0;sample<15;++sample){
  const unsigned calls=100000;uint64_t begin=now();unsigned long sum=0;
  for(unsigned i=0;i<calls;++i)sum+=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
  uint64_t elapsed=now()-begin;if(sum!=calls*(unsigned long)expected)return 4;
  fprintf(out,"%u,%u,%u,%llu\n",generation,sample,calls,(unsigned long long)elapsed);fflush(out);
 }
 return fclose(out)?5:0;
}
