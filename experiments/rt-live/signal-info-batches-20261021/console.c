// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"signal info case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,realtime,standard,coalesced,empty_errno,bad_pointer_errno,uncatchable_errno");
 for (unsigned index=0;index<64;index++) {
  unsigned checks=0;sigset_t mask,old,pending;struct sigaction action={0},saved;siginfo_t info;struct timespec zero={0};
  int low=SIGRTMIN,high=SIGRTMIN+1;sigemptyset(&mask);sigaddset(&mask,low);sigaddset(&mask,high);sigaddset(&mask,SIGUSR1);sigaddset(&mask,SIGUSR2);
  CHECK(sigprocmask(SIG_BLOCK,&mask,&old)==0);
  CHECK(sigaction(SIGUSR1,NULL,&saved)==0);action.sa_handler=SIG_DFL;sigemptyset(&action.sa_mask);CHECK(sigaction(SIGUSR1,&action,NULL)==0);
  for(int i=0;i<4;i++) {
   CHECK(sigqueue(getpid(),high,(union sigval){.sival_int=(int)index*100+40+i})==0);
   CHECK(sigqueue(getpid(),low,(union sigval){.sival_int=(int)index*100+20+i})==0);
  }
  CHECK(sigpending(&pending)==0&&sigismember(&pending,low)==1&&sigismember(&pending,high)==1);
  for(int i=0;i<8;i++) {
   int wanted=i<4?low:high,datum=(int)index*100+(i<4?20+i:40+i-4);
   CHECK(sigtimedwait(&mask,&info,&zero)==wanted&&info.si_signo==wanted&&info.si_code==SI_QUEUE&&info.si_pid==getpid()&&info.si_uid==getuid()&&info.si_value.sival_int==datum);
  }
  CHECK(sigpending(&pending)==0&&sigismember(&pending,low)==0&&sigismember(&pending,high)==0);
  pid_t child=fork();CHECK(child>=0);
  if(child==0) {
   pid_t parent=getppid();
   if(sigqueue(parent,SIGUSR1,(union sigval){.sival_int=11})||sigqueue(parent,SIGUSR1,(union sigval){.sival_int=22})||sigqueue(parent,SIGUSR2,(union sigval){.sival_int=33}))_exit(2);
   _exit(0);
  }
  int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(sigpending(&pending)==0&&sigismember(&pending,SIGUSR1)==1&&sigismember(&pending,SIGUSR2)==1);
  CHECK(sigtimedwait(&mask,&info,&zero)==SIGUSR1&&info.si_signo==SIGUSR1&&info.si_code==SI_QUEUE&&info.si_pid==child&&info.si_uid==getuid()&&info.si_value.sival_int==11);
  CHECK(sigpending(&pending)==0&&sigismember(&pending,SIGUSR1)==0&&sigismember(&pending,SIGUSR2)==1);
  CHECK(sigtimedwait(&mask,&info,&zero)==SIGUSR2&&info.si_signo==SIGUSR2&&info.si_code==SI_QUEUE&&info.si_pid==child&&info.si_uid==getuid()&&info.si_value.sival_int==33);
  errno=0;int rc=sigtimedwait(&mask,&info,&zero),empty_error=errno;CHECK(rc==-1&&empty_error==EAGAIN);
  errno=0;rc=syscall(SYS_rt_sigqueueinfo,getpid(),SIGUSR1,(void*)1);int pointer_error=errno;CHECK(rc==-1&&pointer_error==EFAULT);
  errno=0;rc=sigaction(SIGKILL,&action,NULL);int uncatchable_error=errno;CHECK(rc==-1&&uncatchable_error==EINVAL);
  CHECK(sigpending(&pending)==0&&sigismember(&pending,SIGUSR1)==0&&sigismember(&pending,SIGUSR2)==0);
  CHECK(sigaction(SIGUSR1,&saved,NULL)==0);CHECK(sigprocmask(SIG_SETMASK,&old,NULL)==0);
  printf("%u,%u,0,8,2,1,%d,%d,%d\n",index,checks,empty_error,pointer_error,uncatchable_error);
 }
 return 0;
}
