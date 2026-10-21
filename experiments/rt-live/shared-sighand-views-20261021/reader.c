// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;
static int shared_sighand(struct concurrent_context*);
#define RT_FORK_PENDING_AFTER shared_sighand
#define RT_FORK_PENDING_MAIN retained_fork_pending_main
#include "../fork-pending-signal-views-20261021/reader.c"
#undef RT_FORK_PENDING_MAIN
struct shared_sighand_context {unsigned sequence,slot;pid_t parent,child;uid_t uid;void*area,*alternate;atomic_uint stage;volatile sig_atomic_t calls,errors;};
static struct shared_sighand_context*shared_signal_context;
#define SIGHAND_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"shared sighand seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int sighand_wait(struct shared_sighand_context*c,unsigned mask)
{struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;for(;;){if((atomic_load_explicit(&c->stage,memory_order_acquire)&mask)==mask)return 0;if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>5)return 1;syscall(SYS_sched_yield);}}
static void shared_caught(int number,siginfo_t*info,void*context)
{
 (void)context;char local;struct shared_sighand_context*c=shared_signal_context;if(!c)return;
 c->calls++;uintptr_t address=(uintptr_t)&local,begin=(uintptr_t)c->alternate;int payload=(int)(wanted(c->sequence,c->slot)+500000);
 if(number!=SIGRTMIN||info->si_code!=SI_QUEUE||info->si_pid!=c->child||info->si_uid!=c->uid||info->si_value.sival_int!=payload||syscall(SYS_gettid)!=c->child||address<begin||address>=begin+65536)c->errors++;
 long raw=syscall(SYS_mmap,0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);volatile uint64_t*p=(volatile uint64_t*)raw;
 if(p==MAP_FAILED)c->errors++;else{p[0]=payload;p[511]=p[0]+17;if(p[0]!=(uint64_t)payload||p[511]!=p[0]+17)c->errors++;if(syscall(SYS_munmap,(void*)p,4096))c->errors++;}
}
static int sighand_log(const char*phase,struct shared_sighand_context*c,unsigned checks,unsigned errors)
{char row[320];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%d,%u,%d,%u,%u,%d\n",phase,c->sequence,c->slot,getpid(),c->parent,getpgrp(),getuid(),c->child,checks,errors,c->calls);return lazy_log("/output/shared-sighand.csv",row,n,sizeof(row))||errors?1:0;}
#ifndef RT_SIGHAND_CHILD_AFTER
#define RT_SIGHAND_CHILD_AFTER(context) 0
#endif
static int shared_sighand_child(void*argument)
{
 struct shared_sighand_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;c->child=getpid();sigset_t mask,waiting;struct sigaction action;stack_t stack;
 SIGHAND_CHECK("child identity and credentials",getppid()==c->parent&&c->child!=c->parent&&getuid()==c->uid);
 SIGHAND_CHECK("child creates an independent process group",setpgid(0,0)==0&&getpgrp()==c->child);
 SIGHAND_CHECK("child inherits blocked mask",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==1);
 SIGHAND_CHECK("child starts with empty pending queue",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);
 SIGHAND_CHECK("child initially shares caught disposition",sigaction(SIGRTMIN,0,&action)==0&&action.sa_sigaction==pending_handler);
 SIGHAND_CHECK("shared-mm clone clears child alternate stack",sigaltstack(0,&stack)==0&&(stack.ss_flags&SS_DISABLE));
 stack=(stack_t){.ss_sp=c->alternate,.ss_size=65536};SIGHAND_CHECK("install child-specific alternate stack",sigaltstack(&stack,0)==0);
 action=(struct sigaction){.sa_sigaction=shared_caught,.sa_flags=SA_SIGINFO|SA_ONSTACK|SA_RESTART};sigemptyset(&action.sa_mask);SIGHAND_CHECK("publish shared caught disposition",sigaction(SIGRTMIN,&action,0)==0);
 union sigval payload={.sival_int=(int)(wanted(sequence,slot)+500000)};SIGHAND_CHECK("queue child-only blocked payload",sigqueue(c->child,SIGRTMIN,payload)==0);
 SIGHAND_CHECK("child queue stays blocked",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==1&&c->calls==0);
 atomic_fetch_or_explicit(&c->stage,1,memory_order_release);
 SIGHAND_CHECK("parent observes shared action before delivery",sighand_wait(c,2)==0);
 if(!errors){sigemptyset(&mask);sigaddset(&mask,SIGRTMIN);SIGHAND_CHECK("unblock child-only payload",sigprocmask(SIG_UNBLOCK,&mask,0)==0);
 SIGHAND_CHECK("child handler completes on child stack",c->calls==1&&c->errors==0);
 SIGHAND_CHECK("child queue drains",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==0);
 SIGHAND_CHECK("child mask stays unblocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==0);
 SIGHAND_CHECK("child retains its own stack registration",sigaltstack(0,&stack)==0&&stack.ss_sp==c->alternate&&stack.ss_size==65536&&stack.ss_flags==0);
 stack=(stack_t){.ss_flags=SS_DISABLE};SIGHAND_CHECK("disable only child alternate stack",sigaltstack(&stack,0)==0);}
 atomic_fetch_or_explicit(&c->stage,4,memory_order_release);int logged=sighand_log("child",c,checks,errors);return logged?1:RT_SIGHAND_CHILD_AFTER(c);
}
static int shared_sighand(struct concurrent_context*original)
{
 unsigned sequence=original->sequence,slot=original->slot,checks=0,errors=0;struct shared_sighand_context c={.sequence=sequence,.slot=slot,.parent=getpid(),.uid=getuid()};
 c.area=mmap(0,131072,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);SIGHAND_CHECK("allocate separate child and signal stacks",c.area!=MAP_FAILED);if(c.area==MAP_FAILED)return 1;c.alternate=(char*)c.area+65536;shared_signal_context=&c;
 pid_t child=clone(shared_sighand_child,(char*)c.area+65536,CLONE_VM|CLONE_SIGHAND|SIGCHLD,&c);SIGHAND_CHECK("clone shared signal-handler table",child>0);if(child<0){shared_signal_context=0;munmap(c.area,131072);return 1;}
 SIGHAND_CHECK("child publishes shared handler",sighand_wait(&c,1)==0);sigset_t mask,waiting;struct sigaction action;stack_t stack;
 SIGHAND_CHECK("parent sees child handler change",sigaction(SIGRTMIN,0,&action)==0&&action.sa_sigaction==shared_caught);
 SIGHAND_CHECK("parent mask stays blocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==1);
 SIGHAND_CHECK("parent pending queue stays present",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==1);
 SIGHAND_CHECK("parent keeps old stack registration",sigaltstack(0,&stack)==0&&stack.ss_sp==signal_stack&&stack.ss_size==sizeof(signal_stack)&&stack.ss_flags==0);
 SIGHAND_CHECK("parent original handler data is untouched",pending_calls==0&&pending_errors==0&&c.calls==0);
 atomic_fetch_or_explicit(&c.stage,2,memory_order_release);SIGHAND_CHECK("child completes independent delivery",sighand_wait(&c,4)==0);int status=0;SIGHAND_CHECK("drain shared-table child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 SIGHAND_CHECK("shared disposition survives child exit",sigaction(SIGRTMIN,0,&action)==0&&action.sa_sigaction==shared_caught);
 SIGHAND_CHECK("child unblocking leaves parent blocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,SIGRTMIN)==1);
 SIGHAND_CHECK("parent queue survives child delivery",sigpending(&waiting)==0&&sigismember(&waiting,SIGRTMIN)==1);
 SIGHAND_CHECK("child stack removal leaves parent registration",sigaltstack(0,&stack)==0&&stack.ss_sp==signal_stack&&stack.ss_size==sizeof(signal_stack)&&stack.ss_flags==0);
 SIGHAND_CHECK("child handler never consumes parent payload",pending_calls==0&&pending_errors==0&&c.calls==1&&c.errors==0);
 SIGHAND_CHECK("restore original caught disposition",pending_install()==0);SIGHAND_CHECK("inverse restores original handler",sigaction(SIGRTMIN,0,&action)==0&&action.sa_sigaction==pending_handler);
 SIGHAND_CHECK("remove child stack allocation after drain",munmap(c.area,131072)==0);shared_signal_context=0;return sighand_log("parent",&c,checks,errors);
}
#undef SIGHAND_CHECK
#ifndef RT_SIGHAND_MAIN
#define RT_SIGHAND_MAIN __wrap_main
#endif
int RT_SIGHAND_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_fork_pending_main(argc,argv)||lazy_init_file("/output/shared-sighand.csv",0,"phase,sequence,slot,pid,parent,pgrp,uid,child,checks,errors,handler_calls\n",0620);return retained_fork_pending_main(argc,argv);}
