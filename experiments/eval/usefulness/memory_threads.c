// SPDX-License-Identifier: GPL-2.0-only
// Concurrent ordinary mprotect calls on disjoint anonymous memory regions.
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <time.h>
#include <errno.h>
#include <string.h>
struct worker {unsigned char *p;size_t page;unsigned rounds,completed,cpu;int error;pthread_barrier_t *barrier;};
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static void *protect(void *argument) {
 struct worker *w=argument;cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(w->cpu,&cpus);
 w->error=pthread_setaffinity_np(pthread_self(),sizeof(cpus),&cpus);pthread_barrier_wait(w->barrier);
 for(unsigned i=0;!w->error&&i<w->rounds;++i){
  if(mprotect(w->p+w->page,w->page,PROT_READ)||mprotect(w->p+w->page,w->page,PROT_READ|PROT_WRITE)){w->error=errno;break;}
  if(w->p[0]!=17||w->p[w->page]!=29||w->p[2*w->page]!=43){w->error=-1;break;}
  ++w->completed;
 }
 pthread_barrier_wait(w->barrier);pthread_barrier_wait(w->barrier);return NULL;
}
static int mappings(unsigned char *area,size_t size,int *total) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long lo,hi;int count=0;*total=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2){++*total;if(lo<(uintptr_t)area+size&&hi>(uintptr_t)area)++count;}
 int failed=ferror(f);if(fclose(f))failed=1;return failed?-1:count;
}
static int measure(FILE *out,unsigned threads) {
 size_t page=sysconf(_SC_PAGESIZE),size=5*(size_t)threads*page;unsigned rounds=200;long online=sysconf(_SC_NPROCESSORS_ONLN);if(online<1||online>CPU_SETSIZE)return 3;
 unsigned char *area=mmap(NULL,size,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 3;
 struct worker workers[32]={0};pthread_t ids[32];pthread_barrier_t barrier;
 if(pthread_barrier_init(&barrier,NULL,threads+1))return 4;
 for(unsigned i=0;i<threads;++i){unsigned char *p=area+(5*i+1)*page;
  if(mprotect(p,3*page,PROT_READ|PROT_WRITE))return 5;
  p[0]=17;p[page]=29;p[2*page]=43;
  workers[i]=(struct worker){.p=p,.page=page,.rounds=rounds,.cpu=i%(unsigned)online,.barrier=&barrier};
  if(pthread_create(&ids[i],NULL,protect,&workers[i]))return 6;
 }
 int total_before=0,total_after=0,total_end=0;int before=mappings(area,size,&total_before);if(before<1)return 7;
 uint64_t begin=now();pthread_barrier_wait(&barrier);pthread_barrier_wait(&barrier);uint64_t duration=now()-begin;
 int after=mappings(area,size,&total_after);unsigned completed=0,failed=0;
 for(unsigned i=0;i<threads;++i){completed+=workers[i].completed;failed+=workers[i].error!=0;}
 // Workers remain alive until map counts are read, preserving their stack VMAs.
 pthread_barrier_wait(&barrier);
 for(unsigned i=0;i<threads;++i)if(pthread_join(ids[i],NULL))return 8;
 if(pthread_barrier_destroy(&barrier)||after<1||failed||completed!=threads*rounds)return 9;
 if(munmap(area,size))return 10;int remaining=mappings(area,size,&total_end);if(remaining!=0)return 11;
 fprintf(out,"%u,%ld,%u,%u,%u,%llu,%.3f,%d,%d,%d,%d,%d\n",threads,online,rounds,completed,failed,(unsigned long long)duration,(double)duration/completed,before,after,total_before,total_after,remaining);
 return ferror(out)?12:0;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;char path[512];if(snprintf(path,sizeof(path),"%s-threads.csv",argv[1])>=(int)sizeof(path))return 2;
 FILE *out=fopen(path,"w");if(!out)return 2;
 fputs("threads,online_cpus,rounds_per_thread,completed_pairs,failed_workers,duration_ns,ns_per_pair,vmas_before,vmas_after,total_before,total_after,remaining_vmas\n",out);
 const unsigned cases[]={1,4,16,32};int rc=0;
 for(unsigned i=0;!rc&&i<sizeof(cases)/sizeof(cases[0]);++i)rc=measure(out,cases[i]);
 if(fclose(out)&&!rc)rc=13;if(!rc)puts("EV_MEMORY_THREADS_OK threads=1,4,16,32 pairs=10600 data_checked=1");return rc;
}
