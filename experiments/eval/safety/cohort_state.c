// SPDX-License-Identifier: GPL-2.0-only
// Retain VMAs across full-cohort code restoration and sweep allocation limits.
#define _GNU_SOURCE
#include "../usefulness/lifecycle.h"
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static uint64_t saved_limit;
static uint64_t now_ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static const char *limit_path="/proc/sys/vm/max_map_count";
static uint64_t read_limit(void){unsigned long long n=0;FILE *f=fopen(limit_path,"r");if(!f)return 0;int ok=fscanf(f,"%llu",&n)==1;fclose(f);return ok?n:0;}
static int write_limit(uint64_t n){FILE *f=fopen(limit_path,"w");if(!f)return -1;int bad=fprintf(f,"%llu\n",(unsigned long long)n)<0;return fclose(f)||bad?-1:0;}
static void restore(void){if(saved_limit)write_limit(saved_limit);}
static int count_maps(unsigned char *area,size_t size,int *total) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long lo,hi;int n=0;*total=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2){++*total;if(lo<(uintptr_t)area+size&&hi>(uintptr_t)area)++n;}
 int bad=ferror(f);if(fclose(f))bad=1;return bad?-1:n;
}
static int data_ok(unsigned char *area,size_t page) {
 for(unsigned i=0;i<8;++i){unsigned char *p=area+(5*i+1)*page;if(p[0]!=17+i||p[page]!=29||p[2*page]!=43)return 0;}return 1;
}
static int probe(size_t page) {
 void *p=mmap(NULL,page,PROT_READ,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(p==MAP_FAILED)return errno;
 return munmap(p,page)?errno:0;
}
static int sweep(FILE *out,unsigned phase,unsigned char *area,size_t size,size_t page,int baseline) {
 uint64_t previous=read_limit();int total=0,arena=count_maps(area,size,&total);
 if(!previous||arena<0)return -1;
 const int limits[]={baseline,baseline+8,baseline+16,baseline+24,baseline+32,total-1,total,total+1};
 for(unsigned i=0;i<sizeof(limits)/sizeof(limits[0]);++i){
  if(limits[i]<1||write_limit((uint64_t)limits[i]))return -1;
  int error=probe(page),after_total=0,after_arena=count_maps(area,size,&after_total);
  if(after_arena<0)return -1;
  fprintf(out,"%u,%ld,%u,%d,%d,%d,%d,%d,%d,%llu\n",phase,(long)getpid(),i,limits[i],total,arena,error,after_total,after_arena,(unsigned long long)previous);
 }
 return fflush(out)||write_limit(previous)?-1:0;
}
static int cow_check(unsigned char *area,size_t page,pid_t *child) {
 *child=fork();if(*child<0)return 0;
 if(!*child){
  if(prctl(PR_SET_NAME,"ev-state-cow"))_exit(2);
  for(unsigned i=0;i<8;++i)for(unsigned j=0;j<3;++j){
   unsigned char *p=area+(5*i+1+j)*page;
   unsigned char expected=j==0?17+i:j==1?29:43;
   if(*p!=expected)_exit(3);
   *p=expected^0x5a;if(*p!=(unsigned char)(expected^0x5a))_exit(4);
  }
  _exit(0);
 }
 int status=0;pid_t done;do{done=waitpid(*child,&status,0);}while(done<0&&errno==EINTR);
 return done==*child&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&data_ok(area,page);
}
int main(int argc,char **argv) {
 if(argc!=3||prctl(PR_SET_NAME,"ev-state"))return 2;
 FILE *cow=fopen("/output/state-cow.csv","w");if(!cow)return 2;
 fprintf(cow,"phase,parent_pid,child_pid,pages_checked,cow_ok\n");
 FILE *pressure=fopen("/output/state-pressure.csv","w");if(!pressure)return 2;
 fputs("phase,parent_pid,sample,limit,total_before,arena_before,probe_errno,total_after,arena_after,restore_target_limit\n",pressure);
 int commands=atoi(argv[1]),reports=atoi(argv[2]);
 saved_limit=read_limit();if(!saved_limit||atexit(restore))return 3;
 size_t page=(size_t)sysconf(_SC_PAGESIZE),size=40*page;
 unsigned char *area=mmap(NULL,size,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 4;
 for(unsigned i=0;i<8;++i){unsigned char *p=area+(5*i+1)*page;if(mprotect(p,3*page,PROT_READ|PROT_WRITE))return 5;p[0]=17+i;p[page]=29;p[2*page]=43;}
 struct ev_lifecycle_sample s={0};s.arena_before=count_maps(area,size,&s.total_before);s.original_limit=saved_limit;
 if(s.arena_before<1)return 6;
 uint64_t warm_begin=now_ns();
 for(unsigned i=0;i<8;++i){unsigned char *p=area+(5*i+2)*page;if(mprotect(p,page,PROT_READ)||mprotect(p,page,PROT_READ|PROT_WRITE))return 7;}
 uint64_t warm_ns=now_ns()-warm_begin;int rc=0;
 for(unsigned phase=EV_LC_WARM;phase<=EV_LC_CLEANUP;++phase){
  if(phase){char command=0;if(ev_lifecycle_transfer(commands,&command,1,0)){rc=8;break;}}
  s.phase=phase;s.probe_errno=0;s.repair_errno=0;s.remaining=-1;uint64_t begin=now_ns();
  if(phase==EV_LC_PRESSURE&&write_limit((uint64_t)s.total_before+8)){rc=9;break;}
  if(phase==EV_LC_RECOVERED&&write_limit(saved_limit)){rc=10;break;}
  if(phase==EV_LC_SOURCE_REPAIR)for(unsigned i=0;i<8;++i){
   unsigned char *p=area+(5*i+1)*page;
   if(mprotect(p,3*page,PROT_READ)||mprotect(p,3*page,PROT_READ|PROT_WRITE)){s.repair_errno=errno;break;}
  }
  if(phase==EV_LC_PRESSURE||phase==EV_LC_AFTER_CODE_ACTION||phase==EV_LC_SOURCE_REPAIR||phase==EV_LC_RECOVERED)s.probe_errno=probe(page);
  if((phase==EV_LC_PRESSURE||phase==EV_LC_AFTER_CODE_ACTION||phase==EV_LC_SOURCE_REPAIR)&&sweep(pressure,phase,area,size,page,s.total_before)){rc=16;break;}
  pid_t child=0;int cow_ok=cow_check(area,page,&child);
  fprintf(cow,"%u,%d,%d,24,%d\n",phase,getpid(),child,cow_ok);fflush(cow);
  s.data_ok=cow_ok&&data_ok(area,page);if(!s.data_ok){rc=11;break;}
  if(phase==EV_LC_CLEANUP){if(munmap(area,size)){rc=12;break;}s.remaining=count_maps(area,size,&s.total_now);s.arena_now=s.remaining;}
  else s.arena_now=count_maps(area,size,&s.total_now);
  s.operation_ns=phase==EV_LC_WARM?warm_ns:now_ns()-begin;
  s.current_limit=read_limit();if(s.arena_now<0||!s.current_limit){rc=13;break;}
  if(ev_lifecycle_transfer(reports,&s,sizeof(s),1)){rc=14;break;}
 }
 restore();if(fclose(cow)&&!rc)rc=15;if(fclose(pressure)&&!rc)rc=17;return rc;
}
