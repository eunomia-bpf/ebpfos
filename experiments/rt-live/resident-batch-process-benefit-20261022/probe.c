// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
static _Atomic long quiet_tid;
static int task_count(void) {
 DIR *directory=opendir("/proc/self/task");if(!directory)return -1;
 unsigned count=0;struct dirent *entry;
 while((entry=readdir(directory)))if(entry->d_name[0]!='.')count++;
 return closedir(directory)?-1:(int)count;
}
static void *quiet(void *argument) {
 (void)argument;atomic_store(&quiet_tid,syscall(SYS_gettid));for(;;)pause();return NULL;
}
static void *replace(void *argument) {
 (void)argument;long quiet_id;while(!(quiet_id=atomic_load(&quiet_tid)))if(sched_yield())_exit(2);
 pid_t root=getpid();long tid=syscall(SYS_gettid);if(tid==root||task_count()!=3)_exit(3);
 int rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(4);
 fprintf(stderr,"thread-exec root=%d worker=%ld quiet=%ld tasks=3\n",root,tid,quiet_id);
 char first[32],second[32],third[32];snprintf(first,sizeof(first),"%d",root);snprintf(second,sizeof(second),"%ld",tid);snprintf(third,sizeof(third),"%ld",quiet_id);
 execl("/failure-probe","failure-probe","--after",first,second,third,(char*)NULL);_exit(5);
}
int main(int argc,char **argv) {
 if(argc==2&&!strcmp(argv[1],"--thread-exec")) {
  pthread_t first,second;if(pthread_create(&first,NULL,quiet,NULL)||pthread_create(&second,NULL,replace,NULL))return 6;
  for(;;)pause();
 }
 if(argc==5&&!strcmp(argv[1],"--after")) {
  pid_t root=atoi(argv[2]);long worker=atol(argv[3]),quiet_id=atol(argv[4]);
  if(root<=0||worker<=0||quiet_id<=0||worker==root||quiet_id==root||worker==quiet_id||getpid()!=root||syscall(SYS_gettid)!=root||task_count()!=1)return 7;
  errno=0;if(syscall(SYS_tgkill,root,worker,0)!=-1||errno!=ESRCH)return 8;
  errno=0;if(syscall(SYS_tgkill,root,quiet_id,0)!=-1||errno!=ESRCH)return 9;
  int rc=rt_mapping_probe();if(rc||fflush(stdout))return 10;
  const char *bad="/tmp/rt-invalid-executable";int fd=open(bad,O_CREAT|O_EXCL|O_WRONLY,0700);
  if(fd<0||write(fd,"invalid executable\n",19)!=19||fchmod(fd,0700)||close(fd))return 16;
  pid_t child=fork();if(child<0)return 11;
  if(!child) {
   if(setsid()<0||getppid()!=root||task_count()!=1)_exit(12);
   rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(13);
   fprintf(stderr,"thread-exec-fork root=%d child=%d pgrp=%d sid=%d inherited=1\n",root,getpid(),getpgrp(),getsid(0));
   const char *paths[]={"/rt-program-does-not-exist","/",bad};int expected[]={ENOENT,EACCES,ENOEXEC};pid_t self=getpid();
   for(unsigned attempt=0;attempt<3;attempt++) {
    errno=0;if(execl(paths[attempt],"failed-exec",(char*)NULL)!=-1||errno!=expected[attempt]||getpid()!=self||getppid()!=root||task_count()!=1)_exit(17);
    rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(18);
    fprintf(stderr,"post-exec-failure root=%d child=%d attempt=%u errno=%d retained=1\n",root,self,attempt,expected[attempt]);
   }
   char owner[32];snprintf(owner,sizeof(owner),"%d",root);
   execl("/failure-probe","failure-probe","--child-after",owner,(char*)NULL);_exit(19);
  }
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||task_count()!=1)return 14;
  errno=0;if(kill(child,0)!=-1||errno!=ESRCH||unlink(bad))return 15;
  fprintf(stderr,"thread-exec-fork-reaped root=%d child=%d status=0\n",root,child);
  fprintf(stderr,"thread-exec-after root=%d worker=%ld quiet=%ld tasks=1 identity_preserved=1\n",root,worker,quiet_id);return 0;
 }
 if(argc==3&&!strcmp(argv[1],"--child-after")) {
  pid_t root=atoi(argv[2]),self=getpid();if(root<=0||getppid()!=root||task_count()!=1||getpgrp()!=self||getsid(0)!=self)return 20;
  int rc=rt_mapping_probe();if(rc||fflush(stdout))return 21;
  fprintf(stderr,"post-failure-exec-success root=%d child=%d pgrp=%d sid=%d retained=1\n",root,self,getpgrp(),getsid(0));
  pid_t child=fork();if(child<0)return 22;
  if(!child) {
   if(getppid()!=self||task_count()!=1||getpgrp()!=self||getsid(0)!=self)_exit(23);
   rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(24);
   fprintf(stderr,"recovered-exec-fork root=%d parent=%d child=%d pgrp=%d sid=%d inherited=1\n",root,self,getpid(),getpgrp(),getsid(0));
   pid_t own=getpid();if(setpgid(0,0)||getpgrp()!=own||getsid(0)!=self)_exit(27);
   rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(28);
   fprintf(stderr,"regrouped-exec-child root=%d parent=%d child=%d stage=own pgrp=%d sid=%d retained=1\n",root,self,own,getpgrp(),getsid(0));
   if(setpgid(0,self)||getpgrp()!=self||getsid(0)!=self)_exit(29);
   rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(30);
   fprintf(stderr,"regrouped-exec-child root=%d parent=%d child=%d stage=parent pgrp=%d sid=%d retained=1\n",root,self,own,getpgrp(),getsid(0));
   if(setsid()!=own||getpgrp()!=own||getsid(0)!=own)_exit(31);
   rc=rt_mapping_probe();if(rc||fflush(stdout))_exit(32);
   fprintf(stderr,"regrouped-exec-child root=%d parent=%d child=%d stage=session pgrp=%d sid=%d retained=1\n",root,self,own,getpgrp(),getsid(0));_exit(0);
  }
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||task_count()!=1)return 25;
  errno=0;if(kill(child,0)!=-1||errno!=ESRCH)return 26;
  fprintf(stderr,"recovered-exec-fork-reaped root=%d parent=%d child=%d status=0\n",root,self,child);return 0;
 }
 for(unsigned i=0;i<11;i++){int rc=rt_mapping_probe();if(rc)return rc;}return 0;
}
