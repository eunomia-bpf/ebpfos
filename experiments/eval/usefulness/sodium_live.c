// SPDX-License-Identifier: GPL-2.0-only
// Public guarded-memory APIs from an unmodified libsodium shared library.
#define _GNU_SOURCE
#include <sodium.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "live_records.h"

enum { WORDS=32 };
struct secret {
 uint64_t *data,expected[WORDS],transactions,snapshots;
 unsigned char *page;size_t page_size;
 FILE *access,*states;const char *mode;
};
static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int maps(unsigned char *area,size_t size) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long lo,hi;int count=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2&&(!area||(lo<(uintptr_t)area+size&&hi>(uintptr_t)area)))++count;
 int bad=ferror(f);if(fclose(f)||bad)return -1;return count;
}
static long locked_kb(void) {
 FILE *f=fopen("/proc/self/status","r");if(!f)return -1;
 char line[256];long value=-1;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"VmLck: %ld kB",&value)==1)break;
 if(fclose(f))return -1;return value;
}
static int equal(struct secret *s) {return !sodium_memcmp(s->data,s->expected,sizeof(s->expected));}
static uint64_t checksum(struct secret *s) {
 uint64_t h=1469598103934665603ULL;
 for(unsigned i=0;i<WORDS;++i)h=(h^s->data[i])*1099511628211ULL;return h;
}
static int protect(struct secret *s,int mode) {
 return mode==0?sodium_mprotect_noaccess(s->data):mode==1?sodium_mprotect_readonly(s->data):sodium_mprotect_readwrite(s->data);
}
static int child_status(pid_t child,int *status) {
 pid_t result;do{result=waitpid(child,status,0);}while(result<0&&errno==EINTR);return result==child?0:-1;
}
static int fault(struct secret *s,const char *phase,unsigned which) {
 pid_t child=fork();if(child<0)return -1;
 if(!child){
  if(prctl(PR_SET_NAME,"ev-sodium-test",0,0,0))_exit(96);
  volatile unsigned char *p=(void *)s->data;
  if(which==1)p[0]^=1;else {volatile unsigned char value=p[which==2?sizeof(s->expected):0];(void)value;}
  _exit(97);
 }
 int status=0;if(child_status(child,&status))return -1;
 int signum=WIFSIGNALED(status)?WTERMSIG(status):0;
 int okay=signum==SIGSEGV||signum==SIGBUS;
 fprintf(s->access,"%s,%u,%s,%d,%d,%d\n",phase,which,which==0?"noaccess-read":which==1?"readonly-write":"guard-read",signum,status,okay);
 return okay?0:-1;
}
static int access_checks(struct secret *s,const char *phase) {
 if(protect(s,0)||fault(s,phase,0)||protect(s,1)||fault(s,phase,1)||protect(s,2)||fault(s,phase,2)||!equal(s)||protect(s,0))return -1;
 return fflush(s->access)?-1:0;
}
static int snapshot(struct secret *s) {
 if(protect(s,2))return -1;
 pid_t child=fork();if(child<0)return -1;
 if(!child){
  if(prctl(PR_SET_NAME,"ev-sodium-copy",0,0,0)||!equal(s))_exit(1);
  s->data[0]^=0x8000000000000000ULL;
  if(s->data[0]!=(s->expected[0]^0x8000000000000000ULL)||protect(s,0))_exit(2);
  _exit(0);
 }
 int status=0;if(child_status(child,&status)||!WIFEXITED(status)||WEXITSTATUS(status)||!equal(s)||protect(s,0))return -1;
 ++s->snapshots;return 0;
}
static void update(struct secret *s) {
 for(unsigned i=0;i<WORDS;++i){
  s->data[i]=s->data[i]*6364136223846793005ULL+s->transactions+i+1;
  s->expected[i]=s->expected[i]*6364136223846793005ULL+s->transactions+i+1;
 }
 ++s->transactions;
}
static struct ev_live_sample sample(struct secret *s,unsigned phase,uint64_t sequence,uint64_t begin,uint64_t end,int opened) {
 struct ev_live_sample out={.phase=phase,.sequence=sequence,.pid=(uint64_t)getpid(),.arena=(uintptr_t)s->data,
  .begin_ns=begin,.end_ns=end,.transactions=s->transactions,.snapshots=s->snapshots,.remaining=-1};
 if(!opened&&protect(s,1))exit(30);
 out.data_ok=equal(s);out.checksum=checksum(s);
 if(!opened&&protect(s,0))exit(31);
 out.vmas=maps(s->page,s->page_size);
 fprintf(s->states,"%u,%llu,%llu,%s,%lld,%d,%ld,%d\n",phase,(unsigned long long)sequence,(unsigned long long)s->transactions,s->mode,(long long)out.vmas,maps(NULL,0),locked_kb(),(int)out.data_ok);
 if(fflush(s->states))exit(32);return out;
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core)||prctl(PR_SET_NAME,"ev-sodium",0,0,0))return 3;
 int commands=atoi(argv[1]),reports=atoi(argv[2]);char path[512];
 if(sodium_init()<0)return 4;
 struct secret state={0},*s=&state;s->page_size=(size_t)sysconf(_SC_PAGESIZE);
 if(s->page_size<sizeof(s->expected)||!s->page_size)return 5;
 s->mode=getenv("EV_SODIUM_UNLOCK")&&!strcmp(getenv("EV_SODIUM_UNLOCK"),"1")?"explicit-unlock":"default-locked";
 FILE **streams[]={&s->access,&s->states};const char *suffixes[]={"access","states"};
 for(unsigned i=0;i<2;++i){if(snprintf(path,sizeof(path),"%s-sodium-%s.csv",argv[3],suffixes[i])>=(int)sizeof(path))return 6;*streams[i]=fopen(path,"w");if(!*streams[i])return 7;}
 fputs("phase,case,access,signal,wait_status,passed\n",s->access);
 fputs("phase,sequence,transactions,mode,user_page_vmas,process_vmas,locked_kb,data_ok\n",s->states);
 if(snprintf(path,sizeof(path),"%s-blocks.csv",argv[3])>=(int)sizeof(path))return 6;
 FILE *blocks=fopen(path,"w");if(!blocks)return 7;
 fputs("first_transaction,last_transaction,begin_ns,end_ns,transaction_count,transaction_total_ns,maximum_ns,maximum_begin_ns,maximum_end_ns,sample_begin_ns,sample_end_ns,sample_ns\n",blocks);
 s->data=sodium_malloc(sizeof(s->expected));if(!s->data)return 8;
 s->page=(void *)((uintptr_t)s->data-((uintptr_t)s->data%s->page_size));
 // The unlocked arm is an explicit public-API control. It makes no locking claim.
 if(!strcmp(s->mode,"explicit-unlock")&&sodium_munlock(s->data,sizeof(s->expected)))return 9;
 long initial_locked=locked_kb();
 if(initial_locked<0||(!strcmp(s->mode,"default-locked")&&initial_locked==0)||(!strcmp(s->mode,"explicit-unlock")&&initial_locked!=0))return 10;
 for(unsigned i=0;i<WORDS;++i)s->data[i]=s->expected[i]=0x123456789abcdef0ULL+i;
 if(protect(s,0)||access_checks(s,"ready"))return 11;
 fprintf(s->states,"0,0,0,%s,%d,%d,%ld,1\n",s->mode,maps(s->page,s->page_size),maps(NULL,0),initial_locked);
 struct ev_live_sample out=sample(s,EV_LR_READY,0,0,ns(),0);
 if(ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 12;
 uint64_t open_begin=0,open_done=0,wait_begin=0;int opened=0;
 for(;;){
  struct ev_live_command command;if(ev_lifecycle_transfer(commands,&command,sizeof(command),0))return 13;
  uint64_t received=ns(),begin=received,end=received;
  if(command.operation==EV_LR_STREAM||command.operation==EV_LR_BATCH){
   if(opened||!command.rounds||command.rounds>1048576)return 14;
   int streaming=command.operation==EV_LR_STREAM;
   if(streaming){out=sample(s,EV_LR_STREAM_BEGIN,command.sequence,begin,begin,0);if(ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 15;}
   uint64_t block_begin=0,block_total=0,maximum=0,max_begin=0,max_end=0,first=0;
   begin=ns();
   for(uint64_t op=0;op<command.rounds;++op){
    uint64_t start=streaming?ns():0;
    if(protect(s,2))return 16;update(s);if(protect(s,0))return 17;
    uint64_t stop=streaming?ns():0;
    if(streaming){
     if(op%64==0){block_begin=start;block_total=0;maximum=0;first=s->transactions;}
     uint64_t duration=stop-start;block_total+=duration;
     if(duration>maximum){maximum=duration;max_begin=start;max_end=stop;}
     if(op%64==63||op+1==command.rounds){
      fprintf(blocks,"%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",(unsigned long long)first,(unsigned long long)s->transactions,(unsigned long long)block_begin,(unsigned long long)stop,(unsigned long long)(s->transactions-first+1),(unsigned long long)block_total,(unsigned long long)maximum,(unsigned long long)max_begin,(unsigned long long)max_end,(unsigned long long)start,(unsigned long long)stop,(unsigned long long)duration);
      if(protect(s,1)||!equal(s)||protect(s,0))return 18;
     }
    }else if((op+1)%1024==0){if(snapshot(s))return 19;}
   }
   if(fflush(blocks))return 20;end=ns();
   out=sample(s,streaming?EV_LR_STREAM_DONE:EV_LR_BATCH_DONE,command.sequence,begin,end,0);
  }else if(command.operation==EV_LR_OPEN){
   if(opened)return 21;open_begin=ns();if(protect(s,2))return 22;open_done=ns();opened=1;
   out=sample(s,EV_LR_OPENED,command.sequence,open_begin,open_done,1);wait_begin=ns();
  }else if(command.operation==EV_LR_FINISH){
   if(!opened)return 23;update(s);if(protect(s,0))return 24;end=ns();opened=0;
   if(snapshot(s)||access_checks(s,"committed"))return 25;
   out=sample(s,EV_LR_COMMITTED,command.sequence,open_begin,end,0);
   out.transaction_ns=end-open_begin;out.wait_ns=received-wait_begin;out.open_ns=open_done-open_begin;out.finish_ns=end-received;
  }else if(command.operation==EV_LR_STATE){out=sample(s,EV_LR_STATE_SAMPLE,command.sequence,begin,ns(),opened);
  }else if(command.operation==EV_LR_CLOSE){
   if(opened||access_checks(s,"cleanup"))return 26;
   out=sample(s,EV_LR_CLEANUP,command.sequence,begin,begin,0);
   sodium_free(s->data);out.remaining=maps(s->page,s->page_size);out.vmas=out.remaining;out.end_ns=ns();
   fprintf(s->states,"%u,%llu,%llu,%s,%lld,%d,%ld,%d\n",EV_LR_CLEANUP,(unsigned long long)command.sequence,(unsigned long long)s->transactions,s->mode,(long long)out.remaining,maps(NULL,0),locked_kb(),(int)out.data_ok);
   if(snprintf(path,sizeof(path),"%s-sodium-method.csv",argv[3])>=(int)sizeof(path))return 6;
   FILE *method=fopen(path,"w");if(!method)return 27;
   fprintf(method,"library,version,mode,secret_bytes,initial_locked_kb,final_locked_kb,transactions,cow_snapshots,remaining_user_page_vmas\nlibsodium,%s,%s,%zu,%ld,%ld,%llu,%llu,%lld\n",sodium_version_string(),s->mode,sizeof(s->expected),initial_locked,locked_kb(),(unsigned long long)s->transactions,(unsigned long long)s->snapshots,(long long)out.remaining);
   if(fclose(method)||out.remaining||fflush(s->states)||fclose(s->states)||fclose(s->access)||fclose(blocks)||ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 28;
   return 0;
  }else return 29;
  if(!out.data_ok||out.vmas<1||ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 30;
 }
}
