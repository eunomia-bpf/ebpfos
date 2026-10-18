// SPDX-License-Identifier: GPL-2.0-only
// Ordinary Linux syscall callers for the shared named runtime's differential.
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <cerrno>
#include <initializer_list>
#include <cstdio>
static int failures=0;
static void check(const char *name,long got,long expected){printf("%s,%ld,%ld,%d\n",name,got,expected,got==expected);failures+=got!=expected;}
static void caught(int){}
int main(){
 for(int policy:{0,1,2,3,5}){
  check("priority-max",syscall(SYS_sched_get_priority_max,policy),policy==1||policy==2?99:0);
  check("priority-min",syscall(SYS_sched_get_priority_min,policy),policy==1||policy==2?1:0);
 }
 errno=0;long r=syscall(SYS_sched_get_priority_max,-1);check("priority-max-invalid",r==-1&&errno==EINVAL,1);
 errno=0;r=syscall(SYS_sched_get_priority_min,-1);check("priority-min-invalid",r==-1&&errno==EINVAL,1);
 errno=0;r=syscall(SYS_restart_syscall);check("restart",r==-1&&errno==EINTR,1);
 void *page=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);check("map",page!=MAP_FAILED,1);if(page==MAP_FAILED)return 2;
 errno=0;r=syscall(SYS_munmap,(char*)page+1,4096);check("unmap-invalid",r==-1&&errno==EINVAL,1);check("unmap",syscall(SYS_munmap,page,4096),0);
 auto *done=(volatile int*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(done==MAP_FAILED)return 3;*done=0;
 struct sigaction action{};action.sa_handler=caught;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 4;
 pid_t parent=getpid(),child=fork();if(child<0)return 5;
 if(!child){for(int i=0;i<5000&&!*done;++i){kill(parent,SIGUSR1);usleep(1000);}_exit(*done?0:1);}
 errno=0;r=syscall(SYS_pause);int saved=errno;*done=1;check("pause",r==-1&&saved==EINTR,1);
 int status=0;while(waitpid(child,&status,0)<0){if(errno!=EINTR)return 6;}check("signaller",WIFEXITED(status)&&WEXITSTATUS(status)==0,1);
 check("shared-unmap",syscall(SYS_munmap,(const void*)done,4096),0);return failures?1:0;
}
