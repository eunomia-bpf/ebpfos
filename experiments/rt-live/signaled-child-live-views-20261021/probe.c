// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <signal.h>
#include <sched.h>
#include <string.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
static int leave_child(void) {
 int rc=rt_mapping_probe();if(rc||fflush(stdout))return 2;
 pid_t parent=getpid(),child=fork();if(child<0)return 3;
 if(!child) {
  if(setsid()<0)_exit(12);
  while(getppid()==parent)if(sched_yield())_exit(4);
  pid_t adopter=getppid();usleep(50000);char old_parent[32],owner[32];
  snprintf(old_parent,sizeof(old_parent),"%d",parent);snprintf(owner,sizeof(owner),"%d",adopter);
  execl("/failure-probe","failure-probe","--adopted",old_parent,owner,(char*)NULL);_exit(13);
 }
 _exit(0);
}
int main(int argc,char **argv) {
 if(argc==4&&!strcmp(argv[1],"--adopted")) {
  pid_t parent=atoi(argv[2]),adopter=atoi(argv[3]);
  if(parent<=0||getppid()!=adopter||getpgrp()!=getpid()||getsid(0)!=getpid())return 14;
  int rc=rt_mapping_probe();if(rc||fflush(stdout))return 15;
  fprintf(stderr,"orphan parent=%d child=%d adopter=%d pgrp=%d sid=%d exec=1\n",parent,getpid(),adopter,getpgrp(),getsid(0));
  struct sigaction action={.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);
  if(sigaction(SIGTERM,&action,NULL))return 16;sigset_t unblocked;sigemptyset(&unblocked);sigaddset(&unblocked,SIGTERM);
  if(sigprocmask(SIG_UNBLOCK,&unblocked,NULL)||kill(getpid(),SIGTERM))return 17;return 18;
 }
 if(argc==2&&!strcmp(argv[1],"--orphan"))return leave_child();
 if(argc==2&&!strcmp(argv[1],"--supervise")) {
  if(prctl(PR_SET_CHILD_SUBREAPER,1))return 6;
  pid_t child=fork();if(child<0)return 8;
  if(!child)_exit(leave_child());
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)!=0)return 9;
  pid_t adopted=waitpid(-1,&status,0);if(adopted<=0||!WIFSIGNALED(status)||WTERMSIG(status)!=SIGTERM)return 10;
  errno=0;if(waitpid(-1,&status,WNOHANG)!=-1||errno!=ECHILD)return 11;
  return 0;
 }
 int rc=rt_mapping_probe();return rc?rc:rt_mapping_probe();
}
