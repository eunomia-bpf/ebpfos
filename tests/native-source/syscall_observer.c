// SPDX-License-Identifier: GPL-2.0-only
// Test-only stock ptrace observation; never changes syscall registers.
#define _GNU_SOURCE
#include <sys/ptrace.h>
#include <linux/ptrace.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
struct task {pid_t pid;long long number;struct task *next;};
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 char path[160];snprintf(path,sizeof(path),"/output/syscalls-generation-%s.csv",
  getenv("RT_NATIVE_GENERATION")?getenv("RT_NATIVE_GENERATION"):"0");
 FILE *log=fopen(path,"w");if(!log)return 2;
 fprintf(log,"pid,event,syscall,result\n");
 pid_t root=fork();if(root<0)return 2;
 if(!root){if(ptrace(PTRACE_TRACEME,0,0,0))_exit(2);raise(SIGSTOP);execvp(argv[1],argv+1);_exit(127);}
 int status,rc=2;struct task *tasks=NULL;
 if(waitpid(root,&status,0)!=root||!WIFSTOPPED(status))return 2;
 long options=PTRACE_O_TRACESYSGOOD|PTRACE_O_TRACEFORK|PTRACE_O_TRACEVFORK|
  PTRACE_O_TRACECLONE|PTRACE_O_TRACEEXEC|PTRACE_O_EXITKILL;
 if(ptrace(PTRACE_SETOPTIONS,root,0,options)||ptrace(PTRACE_SYSCALL,root,0,0))return 2;
 for(;;){
  pid_t pid=waitpid(-1,&status,__WALL);
  if(pid<0){if(errno==EINTR)continue;if(errno==ECHILD)break;return 2;}
  if(WIFEXITED(status)||WIFSIGNALED(status)){
   if(pid==root)rc=WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);
   continue;
  }
  if(!WIFSTOPPED(status))continue;
  struct task *task=tasks;
  while(task&&task->pid!=pid)task=task->next;
  if(!task){task=calloc(1,sizeof(*task));if(!task)return 2;task->pid=pid;task->number=-1;task->next=tasks;tasks=task;}
  int signal=WSTOPSIG(status);
  if(signal==(SIGTRAP|0x80)){
   struct ptrace_syscall_info info={};
   if(ptrace(PTRACE_GET_SYSCALL_INFO,pid,sizeof(info),&info)<0)return 2;
   /* Only one tracer can own a task. Let an explicit nested tracer take it. */
   if(info.op==PTRACE_SYSCALL_INFO_ENTRY&&info.entry.nr==SYS_ptrace&&info.entry.args[0]==PTRACE_TRACEME){
    fprintf(log,"%d,detach,%llu,\n",pid,(unsigned long long)info.entry.nr);
    if(ptrace(PTRACE_DETACH,pid,0,0)<0)return 2;
    continue;
   }
   if(info.op==PTRACE_SYSCALL_INFO_ENTRY){task->number=info.entry.nr;fprintf(log,"%d,enter,%lld,\n",pid,task->number);}
   else if(info.op==PTRACE_SYSCALL_INFO_EXIT)fprintf(log,"%d,exit,%lld,%lld\n",pid,task->number,(long long)info.exit.rval);
   signal=0;
  }else if(signal==SIGSTOP||signal==SIGTRAP)signal=0;
  if(ptrace(PTRACE_SYSCALL,pid,0,signal)<0&&errno!=ESRCH)return 2;
 }
 fclose(log);while(tasks){struct task *next=tasks->next;free(tasks);tasks=next;}
 return rc;
}
