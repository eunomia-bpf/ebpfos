// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;
static int pending_before(struct concurrent_context*),pending_live(struct concurrent_context*),pending_drained(struct concurrent_context*);
static int pending_new_before(unsigned,unsigned),pending_new_after(unsigned,unsigned),pending_child_live(unsigned,unsigned);
#define RT_SIGNAL_MASK_PREPARE(mask) sigaddset(mask,SIGRTMIN)
#define RT_SIGNAL_BEFORE_AFTER pending_before
#define RT_SIGNAL_NEW_MM_BEFORE pending_new_before
#define RT_SIGNAL_NEW_MM_AFTER pending_new_after
#define RT_SIGNAL_LIVE_AFTER pending_live
#define RT_SIGNAL_CHILD_AFTER pending_child_live
#define RT_SIGNAL_DRAINED_AFTER pending_drained
#define RT_SIGNAL_MAIN retained_signal_main
#include "../nested-signal-exec-views-20261021/reader.c"
#undef RT_SIGNAL_MAIN
static volatile sig_atomic_t pending_calls,pending_errors,pending_values[4],pending_pids[4],pending_uids[4],pending_codes[4];
static int pending_signo,pending_base;
static pid_t pending_pid;
static uid_t pending_uid;
#define PENDING_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pending signal seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static void pending_handler(int number,siginfo_t*info,void*context)
{
 (void)context;char local;uintptr_t address=(uintptr_t)&local,first=(uintptr_t)signal_stack;unsigned index=pending_calls++;
 if(number!=pending_signo||info->si_code!=SI_QUEUE||info->si_pid!=pending_pid||info->si_uid!=pending_uid||address<first||address>=first+sizeof(signal_stack)||syscall(SYS_gettid)!=pending_pid)pending_errors++;
 if(index>=4){pending_errors++;return;}
 pending_values[index]=info->si_value.sival_int;pending_pids[index]=info->si_pid;pending_uids[index]=info->si_uid;pending_codes[index]=info->si_code;
 if(pending_values[index]!=pending_base+(int)index)pending_errors++;
 long raw=syscall(SYS_mmap,0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);volatile uint64_t*p=(volatile uint64_t*)raw;
 if(p==MAP_FAILED)pending_errors++;else {p[0]=pending_values[index];p[511]=p[0]+100;if(p[0]!=(uint64_t)pending_values[index]||p[511]!=p[0]+100)pending_errors++;if(syscall(SYS_munmap,(void*)p,4096))pending_errors++;}
}
static int pending_install(void)
{struct sigaction action={.sa_sigaction=pending_handler,.sa_flags=SA_SIGINFO|SA_ONSTACK|SA_RESTART};sigemptyset(&action.sa_mask);return sigaction(pending_signo,&action,0);}
static int pending_log(const char*phase,unsigned sequence,unsigned slot,unsigned checks,unsigned errors)
{char row[256];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%u,%u,%u,%d,%d\n",phase,sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,pending_calls,pending_signo);return lazy_log("/output/pending-signals.csv",row,n,sizeof(row))||errors?1:0;}
static int pending_payloads(unsigned sequence,unsigned slot,unsigned first,unsigned end)
{for(unsigned i=first;i<end;i++){char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%d,%d,%d,%d\n",sequence,slot,getpid(),getpgrp(),getuid(),i,pending_values[i],pending_pids[i],pending_uids[i],pending_codes[i]);if(lazy_log("/output/pending-payloads.csv",row,n,sizeof(row)))return 1;}return 0;}
#ifndef RT_PENDING_BEFORE_AFTER
#define RT_PENDING_BEFORE_AFTER(context) 0
#endif
static int pending_before(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;pending_signo=SIGRTMIN;pending_base=wanted(sequence,slot)+480000;pending_pid=getpid();pending_uid=getuid();sigset_t mask,waiting;
 PENDING_CHECK("real-time signal starts blocked in child",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==1);PENDING_CHECK("install old-image caught disposition",pending_install()==0);
 for(unsigned i=0;i<3;i++){union sigval value={.sival_int=pending_base+(int)i};PENDING_CHECK("queue blocked payload before exec",sigqueue(pending_pid,pending_signo,value)==0);}
 PENDING_CHECK("queued signal is pending before exec",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==1);PENDING_CHECK("blocked old-image handler has not run",pending_calls==0&&pending_errors==0);c->private[4]=wanted(sequence,slot)+481000;PENDING_CHECK("publish queued phase through shared memory",c->private[4]==wanted(sequence,slot)+481000);int logged=pending_log("before",sequence,slot,checks,errors);return logged?1:RT_PENDING_BEFORE_AFTER(c);
}
static int pending_new_before(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;pending_signo=SIGRTMIN;sigset_t mask,waiting;struct sigaction action;
 PENDING_CHECK("exec preserves blocked real-time mask",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==1);PENDING_CHECK("exec preserves pending real-time signal",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==1);PENDING_CHECK("exec resets caught real-time disposition",sigaction(pending_signo,0,&action)==0&&action.sa_handler==SIG_DFL);PENDING_CHECK("new image starts with fresh handler data",pending_calls==0&&pending_errors==0&&pending_values[0]==0&&pending_values[1]==0&&pending_values[2]==0);return pending_log("new-before",sequence,slot,checks,errors);
}
static int pending_new_after(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;pending_base=wanted(sequence,slot)+480000;pending_pid=getpid();pending_uid=getuid();PENDING_CHECK("install new-image real-time disposition",pending_install()==0);sigset_t set,mask,waiting;sigemptyset(&set);sigaddset(&set,pending_signo);PENDING_CHECK("unblock inherited queued signals",sigprocmask(SIG_UNBLOCK,&set,0)==0);PENDING_CHECK("three queued handlers complete without errors",pending_calls==3&&pending_errors==0);
 for(unsigned i=0;i<3;i++)PENDING_CHECK("queued payload and sender survive exec in order",pending_values[i]==pending_base+(int)i&&pending_pids[i]==pending_pid&&pending_uids[i]==(int)pending_uid&&pending_codes[i]==SI_QUEUE);
 PENDING_CHECK("inherited queue is drained",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==0);PENDING_CHECK("new image leaves real-time signal unblocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==0);int logged=pending_log("new-after",sequence,slot,checks,errors);return logged?1:pending_payloads(sequence,slot,0,3);
}
static int pending_live(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;sigset_t mask,waiting;struct sigaction action;
 PENDING_CHECK("child blocking leaves parent mask unchanged",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);PENDING_CHECK("child pending queue never enters parent",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);PENDING_CHECK("child disposition leaves parent unchanged",sigaction(SIGRTMIN,0,&action)==0&&action.sa_handler==SIG_DFL);PENDING_CHECK("parent retains untouched old handler data",pending_calls==0&&pending_errors==0&&pending_values[0]==0);PENDING_CHECK("parent retains queued shared-memory marker",c->private[4]==wanted(sequence,slot)+481000);return pending_log("live",sequence,slot,checks,errors);
}
static int pending_child_live(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;union sigval value={.sival_int=pending_base+3};PENDING_CHECK("queue new-image payload while old stack is inaccessible",sigqueue(pending_pid,pending_signo,value)==0);PENDING_CHECK("new-image handler preserves payload and sender",pending_calls==4&&pending_errors==0&&pending_values[3]==pending_base+3&&pending_pids[3]==pending_pid&&pending_uids[3]==(int)pending_uid&&pending_codes[3]==SI_QUEUE);sigset_t mask,waiting;PENDING_CHECK("signal stays unblocked after late delivery",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==0);PENDING_CHECK("late delivery drains queue",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==0);int logged=pending_log("child-live",sequence,slot,checks,errors);return logged?1:pending_payloads(sequence,slot,3,4);
}
static int pending_drained(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;sigset_t mask,waiting;PENDING_CHECK("parent never runs old queued handler",pending_calls==0&&pending_errors==0&&pending_values[0]==0&&pending_values[1]==0&&pending_values[2]==0);PENDING_CHECK("parent mask stays unblocked after child exit",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);PENDING_CHECK("parent pending set stays empty after child exit",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);return pending_log("drained",sequence,slot,checks,errors);
}
#undef PENDING_CHECK
static int pending_init(void)
{return lazy_init_file("/output/pending-signals.csv",0,"phase,sequence,slot,pid,pgrp,uid,checks,errors,handler_calls,signal\n",0620)||lazy_init_file("/output/pending-payloads.csv",0,"sequence,slot,pid,pgrp,uid,index,value,source_pid,source_uid,code\n",0620);}
#ifndef RT_PENDING_MAIN
#define RT_PENDING_MAIN __wrap_main
#endif
int RT_PENDING_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_signal_main(argc,argv)||pending_init();return retained_signal_main(argc,argv);}
