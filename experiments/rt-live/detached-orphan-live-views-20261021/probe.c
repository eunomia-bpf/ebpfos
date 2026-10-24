// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <sched.h>
#include <string.h>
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
  pid_t adopter=getppid();usleep(50000);rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(5);
  fprintf(stderr,"orphan parent=%d child=%d adopter=%d pgrp=%d sid=%d\n",parent,getpid(),adopter,getpgrp(),getsid(0));
  _exit(0);
 }
 _exit(7);
}
int main(int argc,char **argv) {
 if(argc==2&&!strcmp(argv[1],"--orphan"))return leave_child();
 if(argc==2&&!strcmp(argv[1],"--supervise")) {
  if(prctl(PR_SET_CHILD_SUBREAPER,1))return 6;
  pid_t child=fork();if(child<0)return 8;
  if(!child)_exit(leave_child());
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)!=7)return 9;
  pid_t adopted=waitpid(-1,&status,0);if(adopted<=0||!WIFEXITED(status)||WEXITSTATUS(status)!=0)return 10;
  errno=0;if(waitpid(-1,&status,WNOHANG)!=-1||errno!=ECHILD)return 11;
  return 0;
 }
 int rc=rt_mapping_probe();return rc?rc:rt_mapping_probe();
}
