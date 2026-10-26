// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <fcntl.h>
#include <linux/sched.h>
#include <linux/sched/types.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "trace.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static void mask(cpu_set_t *set,int cpu)
{
 CPU_ZERO(set);if(cpu<0)for(unsigned i=0;i<4;++i)CPU_SET(i,set);else CPU_SET(cpu,set);
}
static void transfer(int fd,void *data,size_t bytes,int writing)
{
 ssize_t done=writing?write(fd,data,bytes):read(fd,data,bytes);
 require(done==(ssize_t)bytes,"pipe transfer");
}
static int cpu_online(int state)
{
 const char *path="/sys/devices/system/cpu/cpu3/online";
 int fd=open(path,state<0?O_RDONLY:O_WRONLY);require(fd>=0,"CPU online file");
 char value=state?'1':'0';
 ssize_t done=state<0?read(fd,&value,1):write(fd,&value,1);
 require(done==1,"CPU online transfer");require(!close(fd),"CPU online close");
 return value-'0';
}
int main(int argc,char **argv)
{
 int counted=argc==4&&(!strcmp(argv[2],"lifecycle")||!strcmp(argv[2],"group"));
 int lifecycle=counted&&!strcmp(argv[2],"lifecycle");
 if(argc!=2&&argc!=3&&!counted)return 2;
 int group=lifecycle||((argc==3||counted)&&!strcmp(argv[2],"group"));
 unsigned expected=counted?strtoul(argv[3],NULL,10):RT_SCHED_TRACE_METHODS;
 require(expected&&expected<=RT_SCHED_TRACE_METHODS,"method count");
 int complete=group||(argc==3&&!strcmp(argv[2],"all")),native=!strcmp(argv[1],"native"),fd=-1;
 unsigned selected=complete?(!strcmp(argv[1],"dl")?1:!strcmp(argv[1],"rt")?2:!strcmp(argv[1],"fair")?12:0):!strcmp(argv[1],"selected");
 if(!native){fd=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(fd>=0,"tracer");require(!ioctl(fd,RT_SCHED_TRACE_START),"start tracing");}
 if(lifecycle){
  int before=cpu_online(-1);require(before==1,"initial CPU online");cpu_online(0);
  int offline=cpu_online(-1);require(offline==0,"CPU offline readback");cpu_online(1);
  int restored=cpu_online(-1);require(restored==1,"CPU online readback");
  FILE *output=fopen("/output/hotplug.csv","w");require(output!=NULL,"hotplug output");
  fprintf(output,"cpu,before,offline,restored\n3,%d,%d,%d\n",before,offline,restored);require(!fclose(output),"hotplug close");
 }
 puts(lifecycle?"parent_cpu,policy,children,wakeups,affinity_checks,policy_checks,checksums,yields":"parent_cpu,policy,children,wakeups,affinity_checks,policy_checks,checksums");
 for(unsigned cpu=0;cpu<4;++cpu){
  cpu_set_t parent;mask(&parent,cpu);require(!sched_setaffinity(0,sizeof(parent),&parent),"parent affinity");
  for(unsigned kind=0;kind<3;++kind){
   unsigned policy=kind==0?SCHED_NORMAL:kind==1?SCHED_FIFO:SCHED_DEADLINE;
   unsigned affinity=0,policies=0,checksums=0;
   for(unsigned round=0;round<16;++round){
    int to[2],from[2];require(!pipe2(to,O_CLOEXEC)&&!pipe2(from,O_CLOEXEC),"pipes");
    pid_t child=fork();require(child>=0,"fork");
    if(!child){
     close(to[1]);close(from[0]);unsigned ready=1;transfer(from[1],&ready,sizeof(ready),1);
     for(unsigned turn=0;turn<4;++turn){
      unsigned token;transfer(to[0],&token,sizeof(token),0);
      unsigned result[3]={(unsigned)sched_getcpu(),(unsigned)sched_getscheduler(0),token*token+7};
      transfer(from[1],result,sizeof(result),1);
     }
     if(lifecycle)require(!sched_yield(),"child yield");
     _exit(0);
    }
    close(to[0]);close(from[1]);unsigned ready;transfer(from[0],&ready,sizeof(ready),0);require(ready==1,"child ready");
    cpu_set_t allowed,actual;mask(&allowed,(kind==2||(complete&&kind==1))?-1:(int)((cpu+1)%4));
    require(!sched_setaffinity(child,sizeof(allowed),&allowed),"child affinity");
    require(!sched_getaffinity(child,sizeof(actual),&actual)&&CPU_EQUAL(&allowed,&actual),"affinity readback");++affinity;
    struct sched_attr attr={.size=sizeof(attr),.sched_policy=policy,.sched_priority=kind==1?1:0};
    if(kind==2){attr.sched_runtime=1000000;attr.sched_deadline=100000000;attr.sched_period=100000000;}
    require(!syscall(SYS_sched_setattr,child,&attr,0),"child policy");
    for(unsigned turn=0;turn<4;++turn){
     unsigned token=round*4+turn+1,result[3];transfer(to[1],&token,sizeof(token),1);transfer(from[0],result,sizeof(result),0);
     require(result[0]<4&&CPU_ISSET(result[0],&allowed),"child CPU");++affinity;
     require(result[1]==policy,"child policy readback");++policies;
     require(result[2]==token*token+7,"child calculation");++checksums;
    }
    int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"child exit");close(to[1]);close(from[0]);
   }
   printf("%u,%u,16,64,%u,%u,%u",cpu,policy,affinity,policies,checksums);
   if(lifecycle)printf(",16");putchar('\n');fflush(stdout);
  }
 }
 if(!native){
  struct rt_sched_trace trace;require(!ioctl(fd,RT_SCHED_TRACE_READ,&trace),"read tracing");close(fd);
  FILE *output=fopen("/output/trace.csv","w");require(output!=NULL,"trace output");fputs("method,cpu,address,calls\n",output);
  require(trace.count==(group?expected:complete?4:1),"traced method count");
  for(unsigned i=0;i<trace.count;++i){
   unsigned long long total=0;
   for(unsigned cpu=0;cpu<4;++cpu){total+=trace.calls[i][cpu];fprintf(output,"%u,%u,%llu,%llu\n",i,cpu,(unsigned long long)trace.address[i],(unsigned long long)trace.calls[i][cpu]);}
   require(trace.address[i]&&(group||((total>0)==!!(selected&(1U<<i)))),"generation execution");
  }
  require(!fclose(output),"trace close");
 }
 return 0;
}
