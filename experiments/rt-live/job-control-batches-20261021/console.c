// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>
struct result {unsigned checks,errors;int first_error;};
#define CHILD_CHECK(x) do {result.checks++;if(!(x)){result.errors++;if(!result.first_error)result.first_error=errno?errno:-1;}}while(0)
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"job control case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
static void child(int gate,int acknowledgement) {
 struct result result={0};
 CHILD_CHECK(setpgid(0,0)==0);CHILD_CHECK(getpgrp()==getpid());
 CHILD_CHECK(raise(SIGSTOP)==0);CHILD_CHECK(write(acknowledgement,"a",1)==1);
 char byte;CHILD_CHECK(read(gate,&byte,1)==1&&byte=='x');CHILD_CHECK(write(acknowledgement,"b",1)==1);
 CHILD_CHECK(raise(SIGSTOP)==0);
 if(write(acknowledgement,&result,sizeof(result))!=sizeof(result))_exit(2);
 _exit(result.errors?1:0);
}
int main(void) {
 puts("case,checks,errors,child_checks,child_errors,first_stop,second_stop,third_stop,continues,exit_code,dead_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;int gate[2],acknowledgement[2];CHECK(pipe(gate)==0);CHECK(pipe(acknowledgement)==0);
  pid_t pid=fork();CHECK(pid>=0);
  if(pid==0){close(gate[1]);close(acknowledgement[0]);child(gate[0],acknowledgement[1]);}
  CHECK(close(gate[0])==0);CHECK(close(acknowledgement[1])==0);int status;siginfo_t event={0};
  CHECK(waitid(P_PID,pid,&event,WSTOPPED|WNOWAIT)==0&&event.si_pid==pid&&event.si_signo==SIGCHLD&&event.si_code==CLD_STOPPED&&event.si_status==SIGSTOP);
  CHECK(waitpid(pid,&status,WUNTRACED)==pid&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGSTOP);int first=WSTOPSIG(status);
  CHECK(getpgid(pid)==pid);CHECK(kill(pid,SIGCONT)==0);CHECK(waitid(P_PID,pid,&event,WCONTINUED|WNOWAIT)==0&&event.si_pid==pid&&event.si_signo==SIGCHLD&&event.si_code==CLD_CONTINUED&&event.si_status==SIGCONT);
  CHECK(waitpid(pid,&status,WCONTINUED)==pid&&WIFCONTINUED(status));char byte;
  CHECK(read(acknowledgement[0],&byte,1)==1&&byte=='a');CHECK(kill(-pid,SIGSTOP)==0);
  CHECK(waitpid(pid,&status,WUNTRACED)==pid&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGSTOP);int second=WSTOPSIG(status);
  CHECK(getpgid(pid)==pid);CHECK(kill(-pid,SIGCONT)==0);CHECK(waitpid(pid,&status,WCONTINUED)==pid&&WIFCONTINUED(status));
  CHECK(write(gate[1],"x",1)==1);CHECK(read(acknowledgement[0],&byte,1)==1&&byte=='b');
  CHECK(waitpid(pid,&status,WUNTRACED)==pid&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGSTOP);int third=WSTOPSIG(status);
  CHECK(kill(-pid,SIGCONT)==0);struct result result;CHECK(read(acknowledgement[0],&result,sizeof(result))==sizeof(result));
  CHECK(result.errors==0);CHECK(waitid(P_PID,pid,&event,WEXITED|WNOWAIT)==0&&event.si_pid==pid&&event.si_signo==SIGCHLD&&event.si_code==CLD_EXITED&&event.si_status==0);CHECK(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(close(gate[1])==0);CHECK(close(acknowledgement[0])==0);
  errno=0;int rc=kill(pid,0),dead_error=errno;CHECK(rc==-1&&dead_error==ESRCH);
  printf("%u,%u,0,%u,%u,%d,%d,%d,3,0,%d\n",index,checks,result.checks,result.errors,first,second,third,dead_error);
 }
 return 0;
}
