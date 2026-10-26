// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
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
 if(!strcmp(argv[1],"pinned")){errno=0;long r=syscall(SYS_delete_module,"rt_sched_private",O_NONBLOCK);require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"linked code retained");return 0;}
 if(!strcmp(argv[1],"unload")){for(unsigned i=0;i<10000;++i){if(!syscall(SYS_delete_module,"rt_sched_private",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}perror("code retirement");return 1;}
 unsigned long long target=symbol(argv[1]);
 puts("policy,runtime,period,calls,errors,deadline_matches,accounting_valid,order,tables_unchanged,method,target,deadline,returned_deadline,stop,dl,rt,fair,idle");
 for(unsigned i=1;i<=3;++i){
  struct sched_attr attr={.size=sizeof(attr),.sched_policy=SCHED_DEADLINE,.sched_runtime=i*10000000ULL,.sched_deadline=100000000,.sched_period=100000000};
  require(!syscall(SYS_sched_setattr,0,&attr,0),"deadline policy");
  struct rt_sched_priority_observation value={.binding.expected_target=target};
  int fd=open("/dev/rt-sched-observe",O_RDWR|O_CLOEXEC);require(fd>=0,"observer");require(!ioctl(fd,RT_SCHED_PRIORITY,&value),"priority method");close(fd);
  require(value.binding.calls==64&&!value.binding.errors&&value.deadline_matches==64&&value.accounting_valid==64&&value.binding.order&&value.binding.tables_unchanged&&value.policy==SCHED_DEADLINE&&value.configured_runtime==attr.sched_runtime&&value.configured_period==attr.sched_period,"deadline source state");
  printf("%u,%llu,%llu,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",value.policy,(unsigned long long)value.configured_runtime,(unsigned long long)value.configured_period,value.binding.calls,value.binding.errors,value.deadline_matches,value.accounting_valid,value.binding.order,value.binding.tables_unchanged,(unsigned long long)value.binding.method,(unsigned long long)value.binding.target,(unsigned long long)value.deadline,(unsigned long long)value.returned_deadline,(unsigned long long)value.binding.classes[0],(unsigned long long)value.binding.classes[1],(unsigned long long)value.binding.classes[2],(unsigned long long)value.binding.classes[3],(unsigned long long)value.binding.classes[4]);fflush(stdout);
 }
 struct sched_attr attr={.size=sizeof(attr),.sched_policy=SCHED_NORMAL};require(!syscall(SYS_sched_setattr,0,&attr,0),"restore policy");return 0;
}
