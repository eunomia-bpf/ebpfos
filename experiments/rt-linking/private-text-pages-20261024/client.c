/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "control.h"

static int fd,negative;
static unsigned long failures;
static uint64_t stamp(void) {struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void pin(unsigned cpu) {cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))exit(91);}
static void byte(int descriptor,char value) {if(write(descriptor,&value,1)!=1)exit(92);}
static void expect(int descriptor,char value) {char got;if(read(descriptor,&got,1)!=1||got!=value)exit(93);}

static struct text_page_request request(const char *phase,unsigned block,const char *kind,
 unsigned operation,unsigned mode,unsigned group,unsigned long iterations,int expected_errno)
{
 struct text_page_request r={.mode=mode,.group=group,.iterations=iterations};
 r.kind=!strcmp(kind,"trampoline");
 uint64_t begin=stamp();int rc=ioctl(fd,operation,&r),error=rc<0?errno:0;uint64_t end=stamp();
 unsigned long bad=error!=expected_errno;
 unsigned long wanted=iterations*(iterations-1)/2+iterations*(mode==2?9:7);
 if(!error&&operation==TV_RUN)bad+=r.sum!=wanted||r.cpu_begin!=r.cpu_end;
 if(!error&&operation==TV_CONTEXT)bad+=r.irq_result!=(mode==2?9:7)||r.irq_hard!=1||r.work_result!=7||r.work_has_mm||!r.work_init_mm||r.work_attached_result!=(mode==2?9:7)||r.work_detached_result!=7;
 if(!error&&operation==TV_SIBLING)bad+=r.errors!=(unsigned)negative;
 failures+=bad;
 printf("%s,%u,%s,%u,%u,%d,%d,%llu,%llu,%lu,%llu,%llu,%llu,%lu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%d,%lu\n",
  phase,block,kind,mode,group,getpid(),getpgrp(),(unsigned long long)begin,(unsigned long long)end,iterations,
  (unsigned long long)r.cycles,(unsigned long long)r.elapsed_ns,(unsigned long long)r.sum,wanted,
  (unsigned long long)r.cpu_begin,(unsigned long long)r.cpu_end,(unsigned long long)r.code_pfn,(unsigned long long)r.data_pfn,
  (unsigned long long)r.cr3,(unsigned long long)r.result,(unsigned long long)r.irq_result,(unsigned long long)r.irq_hard,
  (unsigned long long)r.work_result,(unsigned long long)r.work_has_mm,(unsigned long long)r.work_init_mm,
  (unsigned long long)r.work_attached_result,(unsigned long long)r.work_detached_result,
  (unsigned long long)r.original_flags,(unsigned long long)r.private_flags,(unsigned long long)r.errors,
  (unsigned long long)r.live_views,(unsigned long long)r.released_views,
  (unsigned long long)r.counts[0],(unsigned long long)r.counts[1],(unsigned long long)r.counts[2],error,bad);
 return r;
}

static void run_calls(const char *phase,unsigned block,unsigned mode,unsigned group,unsigned long iterations)
{ request(phase,block,"direct",TV_RUN,mode,group,iterations,0); }

struct clone_case {int ready[2],go[2];};
static int clone_child(void *argument)
{
 struct clone_case *test=argument;
 setpgid(0,0);byte(test->ready[1],'R');expect(test->go[0],'G');
 run_calls("shared-mm",0,2,1,1000);
 return failures?1:0;
}

static int lifecycle(void)
{
 int status;
 request("lifecycle",0,"select",TV_SELECT,2,1,0,0);
 pid_t child=fork();if(child<0)return 1;
 if(!child){
  failures=0;setpgid(0,0);run_calls("fork-inherited",0,2,1,1000);
  request("fork-change",0,"select",TV_SELECT,1,1,0,0);run_calls("fork-change",0,1,1,1000);
  _exit(failures?1:0);
 }
 if(waitpid(child,&status,0)!=child||status)return 1;
 run_calls("fork-parent",0,2,1,1000);
 child=fork();if(child<0)return 1;
 if(!child){execl("/client","/client","--exec-check",NULL);_exit(95);}
 if(waitpid(child,&status,0)!=child||status)return 1;
 run_calls("exec-parent",0,2,1,1000);
 struct clone_case shared;
 if(pipe(shared.ready)||pipe(shared.go))return 1;
 size_t size=512*1024;char *stack=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(stack==MAP_FAILED)return 1;
 child=clone(clone_child,stack+size,CLONE_VM|SIGCHLD,&shared);if(child<0)return 1;
 expect(shared.ready[0],'R');
 request("shared-mm-refusal",0,"select",TV_SELECT,0,1,0,EBUSY);
 byte(shared.go[1],'G');if(waitpid(child,&status,0)!=child||status)return 1;
 close(shared.ready[0]);close(shared.ready[1]);close(shared.go[0]);close(shared.go[1]);munmap(stack,size);
 run_calls("shared-mm-parent",0,2,1,1000);
 request("lifecycle",0,"select",TV_SELECT,0,1,0,0);
 return 0;
}

static int concurrent_groups(void)
{
 int ready[2],go[2],status;pid_t children[2];
 if(pipe(ready)||pipe(go))return 1;
 struct text_page_request before=request("co-running-before",0,"status",TV_STATUS,0,2,0,0);
 for(unsigned group=0;group<2;++group){
  children[group]=fork();if(children[group]<0)return 1;
  if(!children[group]){
   failures=0;close(ready[0]);close(go[1]);setpgid(0,0);pin(1+group);
   request("co-running",0,"select",TV_SELECT,1+group,2,0,0);
   byte(ready[1],'R');expect(go[0],'G');
   for(unsigned block=0;block<16;++block){pin(1+((group+block)%2));run_calls("co-running",block,1+group,2,500000);}
   request("co-running",16,"context",TV_CONTEXT,1+group,2,0,0);
   request("co-running",16,"sibling",TV_SIBLING,1+group,2,0,0);
   _exit(failures?1:0);
  }
 }
 close(ready[1]);close(go[0]);expect(ready[0],'R');expect(ready[0],'R');byte(go[1],'G');byte(go[1],'G');
 for(unsigned group=0;group<2;++group)if(waitpid(children[group],&status,0)!=children[group]||status)return 1;
 close(ready[0]);close(go[1]);
 struct text_page_request after=request("co-running-after",0,"status",TV_STATUS,0,2,0,0);
 if(after.counts[2]-before.counts[2]!=16000008UL)return 1;
 return 0;
}

static int measured_child(void)
{
 pin(1);setpgid(0,0);failures=0;
 for(unsigned block=0;block<16;++block){
  run_calls("native-global",block,0,0,250000);
  request("native-global",block,"trampoline",TV_RUN,0,0,250000,0);
 }
 request("prepare",0,"global-to-nonglobal",TV_GLOBAL,0,0,0,0);
 request("prepare",0,"prepare",TV_PREPARE,0,0,0,0);
 for(unsigned block=0;block<24;++block){
  if(block&1){
   request("price",block,"select",TV_SELECT,1,0,0,0);
   run_calls("price",block,1,0,250000);
   request("price",block,"trampoline",TV_RUN,1,0,250000,0);
   request("price",block,"select",TV_SELECT,0,0,0,0);
   request("price",block,"trampoline",TV_RUN,0,0,250000,0);
   run_calls("price",block,0,0,250000);
  }else{
   run_calls("price",block,0,0,250000);
   request("price",block,"trampoline",TV_RUN,0,0,250000,0);
   request("price",block,"select",TV_SELECT,1,0,0,0);
   request("price",block,"trampoline",TV_RUN,1,0,250000,0);
   run_calls("price",block,1,0,250000);
   request("price",block,"select",TV_SELECT,0,0,0,0);
  }
 }
 if(lifecycle()||concurrent_groups())return 1;
 request("final-child",0,"status",TV_STATUS,0,0,0,0);
 return failures?1:0;
}

int main(int argc,char **argv)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 fd=open("/dev/text-page-test",O_RDWR|O_CLOEXEC);if(fd<0){perror("text-page-test");return 2;}
 if(argc==2&&!strcmp(argv[1],"--exec-check")){run_calls("exec-new-mm",0,0,1,1000);return failures?1:0;}
 negative=argc==2&&!strcmp(argv[1],"--negative");
 puts("phase,block,kind,mode,group,pid,pgrp,begin_ns,end_ns,iterations,cycles,elapsed_ns,sum,expected,cpu_begin,cpu_end,code_pfn,data_pfn,cr3,counter_delta,irq_result,irq_hard,work_result,work_has_mm,work_init_mm,work_attached_result,work_detached_result,original_flags,private_flags,sibling_mismatch,live_views,released_views,count0,count1,count2,errno,errors");
 request("initial",0,"status",TV_STATUS,0,0,0,0);
 pid_t child=fork();if(child<0)return 3;
 if(!child)_exit(measured_child());
 int status;if(waitpid(child,&status,0)!=child||status)return 4;
 struct text_page_request final={};
 uint64_t deadline=stamp()+3000000000ULL;
 do{
  final=request("drain",0,"status",TV_STATUS,0,0,0,0);
  if(!final.live_views)break;
  struct timespec pause={0,1000000};nanosleep(&pause,NULL);
 }while(stamp()<deadline);
 if(final.live_views||final.released_views!=5)return 5;
 return failures?6:0;
}
