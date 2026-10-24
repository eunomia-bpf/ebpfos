// SPDX-License-Identifier: GPL-2.0-only
#include <signal.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
static int terminate_after_mapping(void) {
 struct sigaction action={.sa_handler=SIG_DFL};sigset_t mask;
 sigemptyset(&action.sa_mask);sigemptyset(&mask);sigaddset(&mask,SIGTERM);
 if(sigaction(SIGTERM,&action,NULL)||sigprocmask(SIG_UNBLOCK,&mask,NULL))return 2;
 int rc=rt_mapping_probe();if(rc)return rc;
 if(fflush(stdout))return 3;
 if(kill(getpid(),SIGTERM))return 4;
 return 5;
}
int main(int argc,char **argv) {
 if(argc==2&&!strcmp(argv[1],"--terminate"))return terminate_after_mapping();
 if(argc==2&&!strcmp(argv[1],"--supervise")) {
  pid_t child=fork();if(child<0)return 6;
  if(!child)_exit(terminate_after_mapping());
  int status;if(waitpid(child,&status,0)!=child)return 7;
  return WIFSIGNALED(status)&&WTERMSIG(status)==SIGTERM?0:8;
 }
 return rt_mapping_probe();
}
