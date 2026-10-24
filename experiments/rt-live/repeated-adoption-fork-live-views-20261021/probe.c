// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <sched.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
static int mappings(void) { int rc=rt_mapping_probe();return rc?rc:rt_mapping_probe(); }
static int groups(void) {
 pid_t root=getpid(),middle=fork();if(middle<0)return 2;
 if(!middle) {
  pid_t parent=getpid(),leaf=fork();if(leaf<0)_exit(3);
  if(!leaf) {
   if(setsid()<0)_exit(4);
   char first[32],second[32];snprintf(first,sizeof(first),"%d",root);snprintf(second,sizeof(second),"%d",parent);
   execl("/failure-probe","failure-probe","--leaf",first,second,(char*)NULL);_exit(5);
  }
  fprintf(stderr,"middle root=%d middle=%d leaf=%d\n",root,parent,leaf);_exit(0);
 }
 _exit(0);
}
int main(int argc,char **argv) {
 if(argc==4&&!strcmp(argv[1],"--leaf")) {
  pid_t root=atoi(argv[2]),middle=atoi(argv[3]);if(root<=0||middle<=0)return 6;
  for(unsigned i=0;i<2;i++) {
   pid_t ancestor=i?middle:root;errno=0;
   while(kill(ancestor,0)==0)if(sched_yield())return 7;
   if(errno!=ESRCH)return 8;
  }
  if(getppid()==middle)return 9;int rc=rt_mapping_probe();if(rc||fflush(stdout))return 10;
  pid_t owner=getpid(),child=fork();if(child<0)return 16;
  if(!child) {
   if(setsid()<0)_exit(17);errno=0;while(kill(owner,0)==0)if(sched_yield())_exit(20);if(errno!=ESRCH)_exit(21);pid_t adopted=getpid(),next=fork();if(next<0)_exit(22);
   if(!next) {
    if(setsid()<0)_exit(23);rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(24);
    fprintf(stderr,"later parent=%d child=%d adopter=%d pgrp=%d sid=%d repeated_adoption=1\n",adopted,getpid(),getppid(),getpgrp(),getsid(0));_exit(0);
   }
   int status;if(waitpid(next,&status,0)!=next||!WIFEXITED(status)||WEXITSTATUS(status))_exit(25);
   fprintf(stderr,"later-reaped parent=%d child=%d status=0\n",adopted,next);
   fprintf(stderr,"forked parent=%d child=%d adopter=%d pgrp=%d sid=%d ancestors_gone=1 parent_gone=1\n",owner,getpid(),getppid(),getpgrp(),getsid(0));_exit(0);
  }
  fprintf(stderr,"nested root=%d middle=%d leaf=%d adopter=%d pgrp=%d sid=%d roots_gone=1 exec=1\n",root,middle,getpid(),getppid(),getpgrp(),getsid(0));return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--orphan"))return groups();
 if(argc==2&&!strcmp(argv[1],"--supervise")) {
  if(prctl(PR_SET_CHILD_SUBREAPER,1))return 11;pid_t root=fork();if(root<0)return 12;if(!root)_exit(groups());
  int status;if(waitpid(root,&status,0)!=root||!WIFEXITED(status)||WEXITSTATUS(status))return 13;
  for(unsigned i=0;i<3;i++)if(waitpid(-1,&status,0)<=0||!WIFEXITED(status)||WEXITSTATUS(status))return 14;
  errno=0;if(waitpid(-1,&status,WNOHANG)!=-1||errno!=ECHILD)return 15;return 0;
 }
 return mappings();
}
