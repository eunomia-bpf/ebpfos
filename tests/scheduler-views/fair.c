// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <linux/sched.h>
#include <linux/sched/types.h>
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
 if(argc!=2)return 2;
 unsigned long long target=symbol(argv[1]);
 puts("nice,policy,cpu,calls,errors,accounting_valid,original_rq,order,tables_unchanged,method,target,rq,entity,exec_start,sum_exec_runtime");
 int priorities[]={-5,0,5};
 for(unsigned cpu=0;cpu<4;++cpu) {
  cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);
  require(!sched_setaffinity(0,sizeof(affinity),&affinity),"select CPU");
 for(unsigned i=0;i<3;++i) {
  struct sched_attr attr={.size=sizeof(attr),.sched_policy=SCHED_NORMAL,.sched_nice=priorities[i]};
  require(!syscall(SYS_sched_setattr,0,&attr,0),"fair policy");
  struct rt_sched_fair_observation value={.binding.expected_target=target};
  int fd=open("/dev/rt-sched-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"observer");
  require(!ioctl(fd,RT_SCHED_FAIR_UPDATE,&value),"fair update method");close(fd);
  require(value.binding.calls==64&&!value.binding.errors&&value.accounting_valid==64&&value.original_rq&&value.binding.order&&value.binding.tables_unchanged&&value.policy==SCHED_NORMAL&&value.cpu==cpu,"fair accounting and original runqueue");
  printf("%d,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",priorities[i],value.policy,value.cpu,value.binding.calls,value.binding.errors,value.accounting_valid,value.original_rq,value.binding.order,value.binding.tables_unchanged,(unsigned long long)value.binding.method,(unsigned long long)value.binding.target,(unsigned long long)value.rq,(unsigned long long)value.entity,(unsigned long long)value.exec_start,(unsigned long long)value.sum_exec_runtime);fflush(stdout);
 }
 }
 return 0;
}
