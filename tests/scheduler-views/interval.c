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
#include <unistd.h>
#include "control.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 if(!strcmp(name,"original"))return 0;
 FILE *f=fopen("/proc/kallsyms","r");unsigned long long value;char kind,found[512];require(f!=NULL,"symbols");
 while(fscanf(f,"%llx %c %511s%*[^\n]\n",&value,&kind,found)==3)
  if(!strcmp(found,name)){fclose(f);require(value!=0,"target address");return value;}
 fclose(f);fprintf(stderr,"missing target %s\n",name);exit(1);
}
int main(int argc,char **argv)
{
 if(argc==2){
  if(!strcmp(argv[1],"pinned")){errno=0;long r=syscall(SYS_delete_module,"rt_sched_imports",O_NONBLOCK);require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"linked code retained");return 0;}
  if(!strcmp(argv[1],"unload")){for(unsigned i=0;i<10000;++i){if(!syscall(SYS_delete_module,"rt_sched_imports",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}perror("code retirement");return 1;}
 }
 if(argc!=3)return 2;
 unsigned long long rt=symbol(argv[1]),fair=symbol(argv[2]);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);require(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU affinity");
 puts("policy,milliseconds,interval,tick_nsec,syscall_nsec,calls,errors,order,tables_unchanged,method,target,stop,deadline,rt,fair,idle");
 const unsigned milliseconds[]={5,13,27};const int policies[]={SCHED_OTHER,SCHED_FIFO,SCHED_RR};
 for(unsigned m=0;m<3;++m){
  FILE *f=fopen("/sys/module/rt_sched_state/parameters/milliseconds","w");require(f!=NULL,"RR state writer");require(fprintf(f,"%u\n",milliseconds[m])>0&&!fclose(f),"update original RR state");
  for(unsigned p=0;p<3;++p){
   struct sched_param parameter={.sched_priority=policies[p]==SCHED_OTHER?0:1};require(!sched_setscheduler(0,policies[p],&parameter),"scheduler policy");
   struct timespec time;require(!sched_rr_get_interval(0,&time),"Linux interval");
   struct rt_sched_interval_observation value={.binding.expected_target=policies[p]==SCHED_OTHER?fair:rt};
   int fd=open("/dev/rt-sched-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"observer");require(!ioctl(fd,RT_SCHED_INTERVAL,&value),"interval method");close(fd);
   unsigned long long ns=(unsigned long long)time.tv_sec*1000000000+time.tv_nsec;
   require(value.binding.calls==64&&!value.binding.errors&&value.binding.order&&value.binding.tables_unchanged&&!value.binding.task_is_stop&&value.policy==(unsigned)policies[p]&&ns==value.interval*value.tick_nsec,"actual class method and syscall interval");
   if(policies[p]==SCHED_RR)require(value.interval==(milliseconds[m]*1000000ULL+value.tick_nsec-1)/value.tick_nsec,"replacement reads updated original RR storage");
   if(policies[p]==SCHED_FIFO)require(value.interval==0,"FIFO interval");
   if(policies[p]==SCHED_OTHER)require(value.interval>0,"fair interval");
   printf("%d,%u,%llu,%llu,%llu,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",policies[p],milliseconds[m],(unsigned long long)value.interval,(unsigned long long)value.tick_nsec,ns,value.binding.calls,value.binding.errors,value.binding.order,value.binding.tables_unchanged,(unsigned long long)value.binding.method,(unsigned long long)value.binding.target,(unsigned long long)value.binding.classes[0],(unsigned long long)value.binding.classes[1],(unsigned long long)value.binding.classes[2],(unsigned long long)value.binding.classes[3],(unsigned long long)value.binding.classes[4]);
   fflush(stdout);
  }
 }
 struct sched_param parameter={};require(!sched_setscheduler(0,SCHED_OTHER,&parameter),"restore policy");return 0;
}
