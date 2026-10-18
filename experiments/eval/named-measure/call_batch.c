// SPDX-License-Identifier: GPL-2.0-only
// A syscall control,not an isolated ordinary-function-call cost.
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=2)return 2;unsigned errors=0;uint64_t begin=now();
 for(unsigned i=0;i<32768;i++){errno=0;long rc=syscall(SYS_munmap,(void*)1,4096);errors+=rc!=-1||errno!=EINVAL;}
 uint64_t end=now();char name[4096];snprintf(name,sizeof(name),"%s-calls.csv",argv[1]);FILE *f=fopen(name,"w");if(!f)return 3;
 fprintf(f,"calls,errors,begin_ns,end_ns,elapsed_ns,clock\n32768,%u,%llu,%llu,%llu,CLOCK_MONOTONIC_RAW\n",errors,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));fclose(f);return errors?1:0;
}
