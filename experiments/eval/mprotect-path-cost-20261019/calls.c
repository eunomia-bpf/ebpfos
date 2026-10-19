// SPDX-License-Identifier: GPL-2.0-only
// Ordinary Linux mprotect paths; no timing observer in this process.
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
enum {PAGE=4096,PAIRS=4096,WARM=32};
static void fail(const char *what){perror(what);exit(70);}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))fail("clock");return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int vmas(uintptr_t area,size_t size){FILE *f=fopen("/proc/self/maps","r");if(!f)fail("maps");char line[1024];unsigned long a,b;int count=0;while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&a,&b)==2&&(!area||(a<area+size&&b>area)))count++;if(fclose(f))fail("close maps");return count;}
static long locked(void){FILE *f=fopen("/proc/self/status","r");if(!f)fail("status");char line[256];long n=-1;while(fgets(line,sizeof(line),f))if(sscanf(line,"VmLck: %ld kB",&n)==1)break;if(fclose(f)||n<0)fail("locked");return n;}
static int protect(void *p,int flags){return syscall(SYS_mprotect,p,PAGE,flags);}
int main(int argc,char **argv){
 if(argc!=3)return 2;int is_locked=!strcmp(argv[2],"locked"),noop=!strcmp(argv[2],"noop");
 if(!is_locked&&!noop&&strcmp(argv[2],"unlocked"))return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);struct rlimit core={0,0};
 if(sched_setaffinity(0,sizeof(cpu),&cpu)||setrlimit(RLIMIT_CORE,&core)||sysconf(_SC_PAGESIZE)!=PAGE)return 3;
 unsigned char *area=mmap(NULL,5*PAGE,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)fail("mmap");
 unsigned char *data=area+PAGE,*middle=area+2*PAGE;
 if(mprotect(data,3*PAGE,PROT_READ|PROT_WRITE))fail("initial protection");
 memset(data,0x5a,3*PAGE);if(is_locked&&mlock(data,3*PAGE))fail("mlock");
 // Establish a real anon-vma/COW history before the repeated source calls.
 pid_t child=fork();if(child<0)fail("fork");if(!child){middle[0]=0x6b;_exit(middle[0]!=0x6b);}
 int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||middle[0]!=0x5a)return 4;
 int first=noop?PROT_READ|PROT_WRITE:PROT_NONE;
 for(unsigned i=0;i<WARM;i++)if(protect(middle,first)||protect(middle,PROT_READ|PROT_WRITE))return 5;
 int before_vmas=vmas((uintptr_t)data,3*PAGE),before_maps=vmas(0,0);long before_locked=locked();
 unsigned errors=0;int begin_cpu=sched_getcpu();uint64_t begin=now();
 for(unsigned i=0;i<PAIRS;i++){
  if(protect(middle,first))errors++;
  if(protect(middle,PROT_READ|PROT_WRITE))errors++;
 }
 uint64_t end=now();int end_cpu=sched_getcpu();
 int after_vmas=vmas((uintptr_t)data,3*PAGE),after_maps=vmas(0,0);long after_locked=locked();
 for(unsigned i=0;i<3*PAGE;i++)if(data[i]!=0x5a)errors++;
 if(begin_cpu!=1||end_cpu!=1||before_locked!=(is_locked?12:0)||after_locked!=before_locked)errors++;
 if(protect(middle,PROT_NONE))return 6;
 child=fork();if(child<0)fail("fault fork");if(!child){volatile unsigned char c=middle[0];(void)c;_exit(2);}
 if(waitpid(child,&status,0)!=child||!WIFSIGNALED(status)||(WTERMSIG(status)!=SIGSEGV&&WTERMSIG(status)!=SIGBUS))return 7;
 if(protect(middle,PROT_READ|PROT_WRITE)||middle[0]!=0x5a)return 8;
 if(is_locked&&munlock(data,3*PAGE))fail("munlock");
 uintptr_t old=(uintptr_t)area;if(munmap(area,5*PAGE))fail("munmap");
 int remaining=vmas(old,5*PAGE);long final_locked=locked();
 if(errors||remaining||final_locked||end<=begin)return 9;
 char path[4096];if(snprintf(path,sizeof(path),"%s-calls.csv",argv[1])>=(int)sizeof(path))return 10;
 FILE *out=fopen(path,"w");if(!out)fail("output");
 fprintf(out,"mode,pid,pairs,syscalls,warm_pairs,begin_ns,end_ns,elapsed_ns,cpu_begin,cpu_end,region_vmas_before,region_vmas_after,maps_before,maps_after,locked_kb_before,locked_kb_after,COW_checks,expected_faults,data_ok,remaining_vmas,final_locked_kb,errors,clock\n%s,%ld,%d,%d,%d,%llu,%llu,%llu,%d,%d,%d,%d,%d,%d,%ld,%ld,1,1,1,%d,%ld,%u,CLOCK_MONOTONIC\n",argv[2],(long)getpid(),PAIRS,2*PAIRS,WARM,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),begin_cpu,end_cpu,before_vmas,after_vmas,before_maps,after_maps,before_locked,after_locked,remaining,final_locked,errors);
 return fclose(out)?11:0;
}
