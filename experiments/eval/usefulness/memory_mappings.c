// SPDX-License-Identifier: GPL-2.0-only
// Normal userspace system calls; no call to a selected kernel function.
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <time.h>
static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int exercise(unsigned char *p,size_t page,unsigned rounds) {
 for(unsigned i=0;i<rounds;++i) {
  if(mprotect(p+page,page,PROT_READ)||mprotect(p+page,page,PROT_READ|PROT_WRITE))return 1;
  if(p[0]!=17||p[page]!=29||p[2*page]!=43)return 2;
 }
 return 0;
}
static int mappings(unsigned char *p,size_t page) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long low,high;int count=0;
 while(fgets(line,sizeof(line),f))
  if(sscanf(line,"%lx-%lx",&low,&high)==2&&low<(uintptr_t)(p+3*page)&&high>(uintptr_t)p)++count;
 if(ferror(f)||fclose(f))return -1;return count;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;size_t page=sysconf(_SC_PAGESIZE);unsigned rounds=200000;
 unsigned char *area=mmap(NULL,5*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(area==MAP_FAILED)return 3;unsigned char *p=area+page;
 if(mprotect(p,3*page,PROT_READ|PROT_WRITE))return 4;
 p[0]=17;p[page]=29;p[2*page]=43;
 int before=mappings(p,page);if(before<1)return 12;
 uint64_t begin=ns();int rc=exercise(p,page,rounds);uint64_t end=ns();if(rc)return 5;
 int after=mappings(p,page);if(after<1||after>3)return 13;
 // Exercise fork-shared anon_vma chains and COW, beyond the timed common case.
 pid_t child=fork();if(child<0)return 6;
 if(!child){int bad=exercise(p,page,1000);p[0]=99;_exit(bad);}
 int status=0;if(waitpid(child,&status,0)!=child||status||p[0]!=17)return 7;
 if(exercise(p,page,1000))return 8;
 char file[512];if(snprintf(file,sizeof(file),"%s-memory.csv",argv[1])>=(int)sizeof(file))return 9;
 FILE *out=fopen(file,"w");if(!out)return 10;
 fprintf(out,"rounds,mprotect_calls,duration_ns,ns_per_pair,fork_cow_checks,vmas_before,vmas_after\n%u,%u,%llu,%.3f,1,%d,%d\n",rounds,2*rounds,(unsigned long long)(end-begin),(double)(end-begin)/rounds,before,after);
 if(fclose(out)||munmap(area,5*page))return 11;
 puts("EV_MEMORY_OK rounds=200000 mprotect_calls=400000 fork_cow=1");return 0;
}
