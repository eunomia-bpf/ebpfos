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
#include <sys/timex.h>
#include <time.h>
#include <unistd.h>
#include "control.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file;unsigned long long address;char kind,found[512];
 if(!strcmp(name,"original"))return 0;
 file=fopen("/proc/kallsyms","r");require(file!=NULL,"symbols");
 while(fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if(!strcmp(name,found)){fclose(file);require(address!=0,"symbol address");return address;}
 fclose(file);fprintf(stderr,"missing symbol %s\n",name);exit(1);
}
int main(int argc,char **argv)
{
 if(argc==3&&(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload"))){
  if(!strcmp(argv[1],"pinned")){
   errno=0;long result=syscall(SYS_delete_module,argv[2],O_NONBLOCK);
   require(result==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"linked code retained");return 0;
  }
  for(unsigned int i=0;i<5000;++i){
   if(!syscall(SYS_delete_module,argv[2],O_NONBLOCK))return 0;
   if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;
   usleep(1000);
  }
  perror("module retirement");return 1;
 }
 if(argc==4&&!strcmp(argv[1],"set")){
  struct timespec now={.tv_sec=strtoll(argv[2],NULL,10)};
  struct timex tx={.modes=ADJ_TAI,.constant=strtol(argv[3],NULL,10)};
  require(!clock_settime(CLOCK_REALTIME,&now),"set realtime");
  require(adjtimex(&tx)>=0,"set TAI offset");return 0;
 }
 int fd=open("/dev/rt-time-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"observer");
 if(argc==2&&!strcmp(argv[1],"disarm")){require(!ioctl(fd,RT_TIME_DISARM),"disarm probes");close(fd);return 0;}
 if(argc!=6)return 2;
 unsigned long long clock=symbol(argv[2]),interval=symbol(argv[3]);
 unsigned int milliseconds=strtoul(argv[4],NULL,10),tai=strtoul(argv[5],NULL,10);
 FILE *state=fopen("/sys/module/rt_time_observe/parameters/rr_ms","w");require(state!=NULL,"RR state");
 require(fprintf(state,"%u\n",milliseconds)>0&&!fclose(state),"write original RR state");
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);require(!sched_setaffinity(0,sizeof(cpus),&cpus),"affinity");
 struct sched_param parameter={.sched_priority=1};require(!sched_setscheduler(0,SCHED_RR,&parameter),"RR policy");
 struct timespec rr;require(!sched_rr_get_interval(0,&rr),"Linux RR interval");
 unsigned long long syscall_ns=(unsigned long long)rr.tv_sec*1000000000+rr.tv_nsec;
 puts("stage,cpu,time_calls,interval_calls,errors,has_mm,policy,order,tables_unchanged,interval,tick_nsec,syscall_ns,clock_method,clock_target,interval_method,interval_target,array,real_cell,boot_cell,tai_cell,stop,deadline,rt,fair,idle,probe_time_first,probe_time_second,probe_rr_first,probe_rr_second,input,real_offset,boot_offset,tai_offset,real_return,boot_return,tai_return,tai_seconds,milliseconds");
 for(unsigned int cpu=0;cpu<4;++cpu){
  struct rt_time_observation value={.cpu=cpu};
  require(!ioctl(fd,RT_TIME_OBSERVE,&value),"worker observation");
  require(value.cpu==cpu&&value.time_calls==192&&value.interval_calls==64&&!value.errors&&!value.has_mm&&value.policy==SCHED_RR&&value.order&&value.tables_unchanged,"worker/class result");
  require(value.clock_target==clock&&value.interval_target==interval,"selected entries");
  require(value.interval*value.tick_nsec==syscall_ns&&value.interval==(milliseconds*1000000ULL+value.tick_nsec-1)/value.tick_nsec,"original RR state and syscall");
  require(value.expected[2]-value.expected[0]==(long long)tai*1000000000,"TAI relation");
  for(unsigned int j=0;j<3;++j)require(value.returned[j]==value.input+value.expected[j],"time conversion");
  printf("%s,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu",argv[1],value.cpu,value.time_calls,value.interval_calls,value.errors,value.has_mm,value.policy,value.order,value.tables_unchanged,(unsigned long long)value.interval,(unsigned long long)value.tick_nsec,syscall_ns,(unsigned long long)value.clock_method,(unsigned long long)value.clock_target,(unsigned long long)value.interval_method,(unsigned long long)value.interval_target,(unsigned long long)value.array);
  for(unsigned int j=0;j<3;++j)printf(",%llu",(unsigned long long)value.cells[j]);
  for(unsigned int j=0;j<5;++j)printf(",%llu",(unsigned long long)value.classes[j]);
  for(unsigned int j=0;j<4;++j)printf(",%llu",(unsigned long long)value.probes[j]);
  printf(",%lld",(long long)value.input);
  for(unsigned int j=0;j<3;++j)printf(",%lld",(long long)value.expected[j]);
  for(unsigned int j=0;j<3;++j)printf(",%lld",(long long)value.returned[j]);
  printf(",%u,%u\n",tai,milliseconds);fflush(stdout);
 }
 parameter.sched_priority=0;require(!sched_setscheduler(0,SCHED_OTHER,&parameter),"restore policy");close(fd);return 0;
}
