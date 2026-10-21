// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct shared_sighand_context;
static int sighand_exec_before(struct shared_sighand_context*);
#define RT_SIGHAND_CHILD_AFTER sighand_exec_before
#define RT_SIGHAND_MAIN retained_sighand_main
#include "../shared-sighand-views-20261021/reader.c"
#undef RT_SIGHAND_MAIN
static unsigned char exec_signal_stack[65536] __attribute__((aligned(4096)));
static volatile sig_atomic_t exec_signal_calls,exec_signal_errors;
static pid_t exec_signal_pid;
static uid_t exec_signal_uid;
static int exec_signal_payload;
#define EXEC_SIGHAND_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sighand exec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int sighand_exec_log(const char*phase,unsigned sequence,unsigned slot,pid_t parent,unsigned checks,unsigned errors,unsigned calls)
{char row[320];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%d,%u,%u,%u,%u\n",phase,sequence,slot,getpid(),parent,getpgrp(),getuid(),checks,errors,calls);return lazy_log("/output/sighand-exec.csv",row,n,sizeof(row))||errors?1:0;}
static int sighand_exec_before(struct shared_sighand_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;sigset_t mask,waiting;struct sigaction action;stack_t stack;
 EXEC_SIGHAND_CHECK("old-image identity survives shared-handler phase",getpid()==c->child&&getppid()==c->parent&&getuid()==c->uid);
 EXEC_SIGHAND_CHECK("old image remains its process-group leader",getpgrp()==c->child);
 EXEC_SIGHAND_CHECK("old image leaves real-time signal unblocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("old image has no pending real-time signal",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("caught disposition is still shared before exec",sigaction(SIGRTMIN,0,&action)==0&&action.sa_sigaction==shared_caught);
 EXEC_SIGHAND_CHECK("old image has disabled its child alternate stack",sigaltstack(0,&stack)==0&&(stack.ss_flags&SS_DISABLE));
 if(sighand_exec_log("before",sequence,slot,c->parent,checks,errors,c->calls))return 1;
 char seq[24],part[24],parent[24],pid[24],uid[24];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(parent,sizeof(parent),"%d",c->parent);snprintf(pid,sizeof(pid),"%d",c->child);snprintf(uid,sizeof(uid),"%u",c->uid);char*args[]={"/shared-test","--sighand-exec-child",seq,part,parent,pid,uid,0};syscall(SYS_execve,args[0],args,environ);perror("shared-handler child exec");return 127;
}
static void exec_caught(int number,siginfo_t*info,void*context)
{
 (void)context;char local;uintptr_t address=(uintptr_t)&local,begin=(uintptr_t)exec_signal_stack;exec_signal_calls++;
 if(number!=SIGRTMIN||info->si_code!=SI_QUEUE||info->si_pid!=exec_signal_pid||info->si_uid!=exec_signal_uid||info->si_value.sival_int!=exec_signal_payload||syscall(SYS_gettid)!=exec_signal_pid||address<begin||address>=begin+sizeof(exec_signal_stack))exec_signal_errors++;
 long raw=syscall(SYS_mmap,0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);volatile uint64_t*p=(volatile uint64_t*)raw;
 if(p==MAP_FAILED)exec_signal_errors++;else{p[0]=exec_signal_payload;p[511]=p[0]+29;if(p[0]!=(uint64_t)exec_signal_payload||p[511]!=p[0]+29)exec_signal_errors++;if(syscall(SYS_munmap,(void*)p,4096))exec_signal_errors++;}
}
#ifndef RT_SIGHAND_EXEC_AFTER
#define RT_SIGHAND_EXEC_AFTER(sequence,slot,parent,pid,uid) 0
#endif
static int sighand_exec_after(unsigned sequence,unsigned slot,pid_t parent,pid_t pid,uid_t uid)
{
 unsigned checks=0,errors=0;sigset_t mask,waiting;struct sigaction action;stack_t stack;
 EXEC_SIGHAND_CHECK("exec keeps child identity and original credentials",getpid()==pid&&getppid()==parent&&getuid()==uid);
 EXEC_SIGHAND_CHECK("exec keeps independent process group",getpgrp()==pid);
 EXEC_SIGHAND_CHECK("exec preserves unblocked signal mask",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("exec leaves empty pending queue",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("exec resets caught shared disposition only in child",sigaction(SIGRTMIN,0,&action)==0&&action.sa_handler==SIG_DFL);
 EXEC_SIGHAND_CHECK("exec starts without alternate stack registration",sigaltstack(0,&stack)==0&&(stack.ss_flags&SS_DISABLE));
 EXEC_SIGHAND_CHECK("exec discards old signal state and context pointer",shared_signal_context==0&&pending_calls==0&&signal_calls==0&&exec_signal_calls==0&&exec_signal_errors==0);
 exec_signal_pid=pid;exec_signal_uid=uid;exec_signal_payload=(int)(wanted(sequence,slot)+510000);stack=(stack_t){.ss_sp=exec_signal_stack,.ss_size=sizeof(exec_signal_stack)};
 EXEC_SIGHAND_CHECK("install new-image alternate stack",sigaltstack(&stack,0)==0);
 action=(struct sigaction){.sa_sigaction=exec_caught,.sa_flags=SA_SIGINFO|SA_ONSTACK|SA_RESTART};sigemptyset(&action.sa_mask);EXEC_SIGHAND_CHECK("install independent new-image caught disposition",sigaction(SIGRTMIN,&action,0)==0);
 union sigval payload={.sival_int=exec_signal_payload};EXEC_SIGHAND_CHECK("deliver new-image queued payload",sigqueue(pid,SIGRTMIN,payload)==0);
 EXEC_SIGHAND_CHECK("new-image handler completes with original sender",exec_signal_calls==1&&exec_signal_errors==0);
 EXEC_SIGHAND_CHECK("new-image queue drains",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("new-image mask stays unblocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);
 EXEC_SIGHAND_CHECK("new-image stack registration stays independent",sigaltstack(0,&stack)==0&&stack.ss_sp==exec_signal_stack&&stack.ss_size==sizeof(exec_signal_stack)&&stack.ss_flags==0);
 void*probe=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);EXEC_SIGHAND_CHECK("allocate new-image private page",probe!=MAP_FAILED);if(probe!=MAP_FAILED){volatile uint64_t*p=probe;p[0]=wanted(sequence,slot)+511000;EXEC_SIGHAND_CHECK("new-image private page is usable",p[0]==wanted(sequence,slot)+511000);EXEC_SIGHAND_CHECK("remove new-image private page",munmap(probe,4096)==0);}
 action=(struct sigaction){.sa_handler=SIG_IGN};sigemptyset(&action.sa_mask);EXEC_SIGHAND_CHECK("change only new-image disposition",sigaction(SIGRTMIN,&action,0)==0);EXEC_SIGHAND_CHECK("new-image disposition change is visible locally",sigaction(SIGRTMIN,0,&action)==0&&action.sa_handler==SIG_IGN);
 action=(struct sigaction){.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);EXEC_SIGHAND_CHECK("restore only new-image default disposition",sigaction(SIGRTMIN,&action,0)==0);
 stack=(stack_t){.ss_flags=SS_DISABLE};EXEC_SIGHAND_CHECK("remove only new-image stack registration",sigaltstack(&stack,0)==0);
 int logged=sighand_exec_log("after",sequence,slot,parent,checks,errors,exec_signal_calls);return logged?1:RT_SIGHAND_EXEC_AFTER(sequence,slot,parent,pid,uid);
}
#undef EXEC_SIGHAND_CHECK
#ifndef RT_SIGHAND_EXEC_MAIN
#define RT_SIGHAND_EXEC_MAIN __wrap_main
#endif
int RT_SIGHAND_EXEC_MAIN(int argc,char**argv)
{if(argc==7&&!strcmp(argv[1],"--sighand-exec-child"))return sighand_exec_after(strtoul(argv[2],0,10),strtoul(argv[3],0,10),strtoul(argv[4],0,10),strtoul(argv[5],0,10),strtoul(argv[6],0,10));if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_sighand_main(argc,argv)||lazy_init_file("/output/sighand-exec.csv",0,"phase,sequence,slot,pid,parent,pgrp,uid,checks,errors,handler_calls\n",0620);return retained_sighand_main(argc,argv);}
