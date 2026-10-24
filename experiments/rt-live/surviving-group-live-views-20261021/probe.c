// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <sched.h>
#include <signal.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
static int groups(void) {
 pid_t parent=getpid(),first=fork();if(first<0)return 2;
 if(!first) {
  if(setsid()<0)_exit(3);while(getppid()==parent)if(sched_yield())_exit(4);
  int rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(5);
  fprintf(stderr,"early parent=%d child=%d adopter=%d pgrp=%d sid=%d\n",parent,getpid(),getppid(),getpgrp(),getsid(0));_exit(0);
 }
 pid_t second=fork();if(second<0)return 6;
 if(!second) {
  if(setsid()<0)_exit(7);while(getppid()==parent)if(sched_yield())_exit(8);
  errno=0;while(kill(first,0)==0)if(sched_yield())_exit(9);if(errno!=ESRCH)_exit(10);
  int rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(11);
  fprintf(stderr,"survivor parent=%d child=%d adopter=%d pgrp=%d sid=%d first=%d gone=1\n",parent,getpid(),getppid(),getpgrp(),getsid(0),first);_exit(0);
 }
 _exit(0);
}
int main(int argc,char **argv) {
 if(argc==2&&!strcmp(argv[1],"--orphan"))return groups();
 if(argc==2&&!strcmp(argv[1],"--supervise")) {
  if(prctl(PR_SET_CHILD_SUBREAPER,1))return 12;pid_t child=fork();if(child<0)return 13;if(!child)_exit(groups());
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 14;
  for(unsigned i=0;i<2;i++)if(waitpid(-1,&status,0)<=0||!WIFEXITED(status)||WEXITSTATUS(status))return 15;
  errno=0;if(waitpid(-1,&status,WNOHANG)!=-1||errno!=ECHILD)return 16;return 0;
 }
 int rc=rt_mapping_probe();return rc?rc:rt_mapping_probe();
}
