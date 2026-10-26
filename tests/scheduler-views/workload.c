// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"
static void require(int ok,const char *name) {if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];
 require(file!=NULL,"kallsyms");
 while(fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if(!strcmp(found,name)){fclose(file);require(address!=0,"visible target");return address;}
 fclose(file);fprintf(stderr,"missing target: %s\n",name);exit(1);
}
int main(int argc,char **argv)
{
 int stateful=argc==6&&!strcmp(argv[1],"stateful");
 if(argc!=2 && argc!=4 && !stateful)return 2;
 if(!strcmp(argv[1],"pinned")) {
  errno=0;long rc=syscall(SYS_delete_module,"rt_sched_versions",O_NONBLOCK);
  require(rc==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"shared object code retained");return 0;
 }
 if(!strcmp(argv[1],"unload")) {
  for(unsigned i=0;i<5000;++i){if(!syscall(SYS_delete_module,"rt_sched_versions",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}
  perror("class code retirement");return 1;
 }
 const unsigned commands[]={RT_SCHED_OBSERVE,RT_SCHED_OBSERVE_UPDATE,RT_SCHED_OBSERVE_WAKEUP};
 const char *names[]={"task_tick","update_curr","wakeup_preempt"};
 const unsigned state_commands[]={RT_SCHED_OBSERVE_SELECT,RT_SCHED_OBSERVE_BALANCE,RT_SCHED_OBSERVE_PICK,RT_SCHED_OBSERVE_NEXT};
 const char *state_names[]={"select_task_rq","balance","pick_task","set_next_task"};
 puts("operation,calls,errors,order,tables_unchanged,task_is_stop,method,target,stop,deadline,rt,fair,idle,policy_transitions");
 for(unsigned operation=0;operation<(stateful?4:(unsigned)argc-1);++operation){
 struct rt_sched_observation result={};
 if(strcmp(argv[operation+1+stateful],"original"))result.expected_target=symbol(argv[operation+1+stateful]);
 int fd=open("/dev/rt-sched-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"scheduler observer");
 require(ioctl(fd,stateful?state_commands[operation]:commands[operation],&result)==0,"stopper observation");close(fd);
 require(result.calls==64&&!result.errors&&result.order&&result.tables_unchanged&&result.task_is_stop,"class identity and dispatch");
 // Exercise shared runqueues under both ordinary and real-time policies.
 for(unsigned i=0;i<8;++i){
  pid_t child=fork();require(child>=0,"scheduler fork");
  if(!child){struct sched_param parameter={.sched_priority=1};
   require(sched_setscheduler(0,SCHED_FIFO,&parameter)==0&&sched_getscheduler(0)==SCHED_FIFO,"real-time policy");
   parameter.sched_priority=0;require(sched_setscheduler(0,SCHED_OTHER,&parameter)==0&&sched_getscheduler(0)==SCHED_OTHER,"ordinary policy");
   require(sched_yield()==0,"yield");_exit(0);
  }
  int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"scheduler child");
 }
 printf("%s,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,16\n",stateful?state_names[operation]:names[operation],result.calls,result.errors,result.order,result.tables_unchanged,result.task_is_stop,
 (unsigned long long)result.method,(unsigned long long)result.target,(unsigned long long)result.classes[0],(unsigned long long)result.classes[1],
 (unsigned long long)result.classes[2],(unsigned long long)result.classes[3],(unsigned long long)result.classes[4]);
 }return 0;
}
