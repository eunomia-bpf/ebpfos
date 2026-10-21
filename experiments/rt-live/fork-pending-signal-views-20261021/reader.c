// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;
static int fork_pending(struct concurrent_context*);
#define RT_PENDING_BEFORE_AFTER fork_pending
#define RT_PENDING_MAIN retained_pending_main
#include "../pending-signal-exec-views-20261021/reader.c"
#undef RT_PENDING_MAIN
#define FORK_PENDING_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fork pending seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int fork_pending_log(const char*phase,unsigned sequence,unsigned slot,pid_t parent,pid_t child,unsigned checks,unsigned errors,uint64_t marker)
{char row[320];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%d,%u,%d,%u,%u,%d,%llu\n",phase,sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,pending_calls,(unsigned long long)marker);return lazy_log("/output/fork-pending.csv",row,n,sizeof(row))||errors?1:0;}
static int fork_pending_child(struct concurrent_context*c,pid_t parent)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;sigset_t mask,waiting;struct sigaction action;stack_t stack;
 FORK_PENDING_CHECK("fork inherits blocked mask",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==1);
 FORK_PENDING_CHECK("fork starts without parent's pending signals",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==0);
 FORK_PENDING_CHECK("fork inherits caught disposition",sigaction(pending_signo,0,&action)==0&&action.sa_sigaction==pending_handler&&(action.sa_flags&SA_SIGINFO));
 FORK_PENDING_CHECK("fork inherits alternate stack in copied mm",sigaltstack(0,&stack)==0&&stack.ss_sp==signal_stack&&stack.ss_size==sizeof(signal_stack)&&stack.ss_flags==0);
 FORK_PENDING_CHECK("fork copies untouched handler state",pending_calls==0&&pending_errors==0&&pending_values[0]==0);
 FORK_PENDING_CHECK("fork copies private marker",c->private[5]==wanted(sequence,slot)+490000);
 FORK_PENDING_CHECK("fork child creates a different process group",setpgid(0,0)==0&&getpgrp()==getpid()&&getpid()!=parent);
 pending_pid=getpid();pending_uid=getuid();pending_base=wanted(sequence,slot)+492000;union sigval value={.sival_int=pending_base};
 FORK_PENDING_CHECK("queue child-only real-time payload",sigqueue(pending_pid,pending_signo,value)==0);
 FORK_PENDING_CHECK("child-only payload becomes pending",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==1);
 FORK_PENDING_CHECK("child handler remains blocked",pending_calls==0&&pending_errors==0);
 sigset_t set;sigemptyset(&set);sigaddset(&set,pending_signo);
 FORK_PENDING_CHECK("unblock child-only payload",sigprocmask(SIG_UNBLOCK,&set,0)==0);
 FORK_PENDING_CHECK("inherited handler receives only child's payload",pending_calls==1&&pending_errors==0&&pending_values[0]==pending_base&&pending_pids[0]==pending_pid&&pending_uids[0]==(int)pending_uid&&pending_codes[0]==SI_QUEUE);
 FORK_PENDING_CHECK("child queue drains",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==0);
 FORK_PENDING_CHECK("child signal mask stays unblocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==0);
 FORK_PENDING_CHECK("inherited stack keeps old nested-signal data",signal_calls==6&&signal_errors==0&&signals_sentinel()==signal_word);
 c->private[5]=wanted(sequence,slot)+491000;FORK_PENDING_CHECK("child writes its private marker",c->private[5]==wanted(sequence,slot)+491000);
 return fork_pending_log("child",sequence,slot,parent,0,checks,errors,c->private[5]);
}
#ifndef RT_FORK_PENDING_AFTER
#define RT_FORK_PENDING_AFTER(context) 0
#endif
static int fork_pending(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;pid_t parent=getpid();c->private[5]=wanted(sequence,slot)+490000;FORK_PENDING_CHECK("prepare parent private marker",c->private[5]==wanted(sequence,slot)+490000);
 pid_t child=syscall(SYS_fork);if(child==0)syscall(SYS_exit,fork_pending_child(c,parent)?121:0);
 FORK_PENDING_CHECK("fork child with pending signals",child>0);if(child<0)return 1;
 int status=0;FORK_PENDING_CHECK("drain child after private delivery",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 sigset_t mask,waiting;struct sigaction action;stack_t stack;
 FORK_PENDING_CHECK("child unblocking leaves parent mask blocked",sigprocmask(SIG_SETMASK,0,&mask)==0&&sigismember(&mask,pending_signo)==1);
 FORK_PENDING_CHECK("parent pending queue remains present",sigpending(&waiting)==0&&sigismember(&waiting,pending_signo)==1);
 FORK_PENDING_CHECK("parent handler state stays untouched",pending_calls==0&&pending_errors==0&&pending_values[0]==0&&pending_values[1]==0&&pending_values[2]==0);
 FORK_PENDING_CHECK("parent caught disposition survives",sigaction(pending_signo,0,&action)==0&&action.sa_sigaction==pending_handler);
 FORK_PENDING_CHECK("parent alternate stack survives",sigaltstack(0,&stack)==0&&stack.ss_sp==signal_stack&&stack.ss_size==sizeof(signal_stack)&&stack.ss_flags==0);
 FORK_PENDING_CHECK("child private write stays out of parent mm",c->private[5]==wanted(sequence,slot)+490000);
 FORK_PENDING_CHECK("parent keeps original expected sender",pending_pid==parent&&pending_uid==getuid()&&pending_base==(int)(wanted(sequence,slot)+480000));
 FORK_PENDING_CHECK("child handler leaves parent stack data intact",signal_calls==6&&signal_errors==0&&signals_sentinel()==signal_word);
 int logged=fork_pending_log("parent",sequence,slot,parent,child,checks,errors,c->private[5]);return logged?1:RT_FORK_PENDING_AFTER(c);
}
#undef FORK_PENDING_CHECK
#ifndef RT_FORK_PENDING_MAIN
#define RT_FORK_PENDING_MAIN __wrap_main
#endif
int RT_FORK_PENDING_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pending_main(argc,argv)||lazy_init_file("/output/fork-pending.csv",0,"phase,sequence,slot,pid,parent,pgrp,uid,child,checks,errors,handler_calls,marker\n",0620);return retained_pending_main(argc,argv);}
