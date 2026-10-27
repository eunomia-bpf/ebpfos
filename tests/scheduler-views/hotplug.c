// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"
#include "trace.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static void identity(struct rt_sched_observation *result)
{
 int fd=open("/dev/rt-sched-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"class observer");
 memset(result,0,sizeof(*result));require(!ioctl(fd,RT_SCHED_OBSERVE,result),"class snapshot");close(fd);
 require(result->calls==64&&!result->errors&&result->order&&result->tables_unchanged&&result->task_is_stop,"original class identity and order");
}
static void online(unsigned cpu,int value)
{
 char path[100],text[8];require(snprintf(path,sizeof(path),"/sys/devices/system/cpu/cpu%u/online",cpu)<(int)sizeof(path),"online path");
 int fd=open(path,O_WRONLY|O_CLOEXEC);require(fd>=0,"online control");char byte=value?'1':'0';require(write(fd,&byte,1)==1,"CPU transition");require(!close(fd),"online close");
 fd=open(path,O_RDONLY|O_CLOEXEC);require(fd>=0,"online state");ssize_t count=read(fd,text,sizeof(text));require(count>0&&text[0]==byte,"CPU state observed");close(fd);
}
static void task(unsigned cpu,int policy)
{
 int pipefd[2];require(!pipe2(pipefd,O_CLOEXEC),"child channel");pid_t child=fork();require(child>=0,"child fork");
 if(!child){
  close(pipefd[0]);cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);require(!sched_setaffinity(0,sizeof(mask),&mask),"child affinity");
  struct sched_param parameter={.sched_priority=policy==SCHED_FIFO?1:0};require(!sched_setscheduler(0,policy,&parameter),"child policy");
  require(sched_getcpu()==(int)cpu&&sched_getscheduler(0)==policy,"child CPU and policy");require(!sched_yield(),"child yield");
  uint64_t sum=0;for(unsigned i=0;i<1000;++i)sum+=i+cpu+(unsigned)policy;
  require(write(pipefd[1],&sum,sizeof(sum))==sizeof(sum),"child result");close(pipefd[1]);_exit(0);
 }
 close(pipefd[1]);uint64_t sum=0;require(read(pipefd[0],&sum,sizeof(sum))==sizeof(sum),"parent result");close(pipefd[0]);
 uint64_t expected=499500+1000*(cpu+(unsigned)policy);int status;require(sum==expected,"child checksum");
 require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"child exit");
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"pinned")){errno=0;long r=syscall(SYS_delete_module,"rt_sched_hotplug",O_NONBLOCK);require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"linked module retained");return 0;}
 if(!strcmp(argv[1],"unload")){
  for(unsigned i=0;i<10000;++i){if(!syscall(SYS_delete_module,"rt_sched_hotplug",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}
  perror("module retirement");return 1;
 }
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(0,&mask);require(!sched_setaffinity(0,sizeof(mask),&mask),"controller CPU");
 struct rt_sched_observation before,after;identity(&before);
 int fd=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(fd>=0,"trace device");require(!ioctl(fd,RT_SCHED_TRACE_START),"trace start");
 unsigned offline=0,restored=0,children=0;
 for(unsigned round=0;round<8;++round)for(unsigned cpu=1;cpu<4;++cpu){
  online(cpu,0);++offline;online(cpu,1);++restored;
  task(cpu,SCHED_OTHER);task(cpu,SCHED_FIFO);children+=2;
 }
 struct rt_sched_trace trace;require(!ioctl(fd,RT_SCHED_TRACE_READ,&trace),"trace read");close(fd);identity(&after);
 require(!memcmp(before.classes,after.classes,sizeof(before.classes))&&before.method==after.method,"class pointers retained");
 char path[160];require(snprintf(path,sizeof(path),"/output/%s-trace.csv",argv[1])<(int)sizeof(path),"trace path");FILE *output=fopen(path,"w");require(output!=NULL,"trace output");
 fputs("method,cpu,address,calls\n",output);for(unsigned i=0;i<trace.count;++i)for(unsigned cpu=0;cpu<4;++cpu)fprintf(output,"%u,%u,%llu,%llu\n",i,cpu,(unsigned long long)trace.address[i],(unsigned long long)trace.calls[i][cpu]);require(!fclose(output),"trace output close");
 puts("rounds,offline,online,children,order,tables_unchanged,stop,deadline,rt,fair,idle");
 printf("8,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu\n",offline,restored,children,after.order,after.tables_unchanged,(unsigned long long)after.classes[0],(unsigned long long)after.classes[1],(unsigned long long)after.classes[2],(unsigned long long)after.classes[3],(unsigned long long)after.classes[4]);return 0;
}
