// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "proc-root-control.h"
#include "tests/scheduler-views/trace.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *f=fopen("/proc/kallsyms","r");unsigned long long address;char kind,text[512];require(f!=NULL,"symbols");
 while(fscanf(f,"%llx %c %511s%*[^\n]\n",&address,&kind,text)==3)if(!strcmp(text,name)){fclose(f);require(address!=0,"visible method");return address;}
 fclose(f);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static void check(int control,int directory,const char *stage,unsigned phase,struct rt_proc_root_observation *value)
{
 struct stat stat={};for(unsigned i=0;i<64;++i)require(!fstat(directory,&stat),"ordinary proc root stat");
 memset(value,0,sizeof(*value));value->descriptor=directory;
 require(!ioctl(control,RT_PROC_ROOT_OBSERVE,value),"proc root worker");
 require(value->calls==64&&!value->errors&&!value->has_mm&&value->unchanged,"worker state and table");
 require(value->method==symbol("proc_root_getattr"),"original table field");
 require(value->mode==stat.st_mode&&value->uid==stat.st_uid&&value->gid==stat.st_gid&&value->size==(unsigned long long)stat.st_size&&value->blocks==(unsigned long long)stat.st_blocks,"ordinary and worker attributes");
 printf("%s,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,64,%u,%u,%u,%llu,%llu,%llu,%llu\n",stage,phase,(unsigned long long)value->mode,(unsigned long long)value->uid,(unsigned long long)value->gid,(unsigned long long)value->size,(unsigned long long)value->blocks,(unsigned long long)value->base_nlink,(unsigned long long)value->nlink,(unsigned long long)value->processes,value->calls,value->errors,value->has_mm,value->unchanged,(unsigned long long)value->inode,(unsigned long long)value->operations,(unsigned long long)value->method,(unsigned long long)value->root);fflush(stdout);
}
int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"pinned")){
  errno=0;long r=syscall(SYS_delete_module,"rt_procroot_versions",O_NONBLOCK);
  require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"prepared journal retains module");return 0;
 }
 if(argc!=2)return 2;
 int directory=open("/proc",O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(directory>=0,"proc root");
 int control=open("/dev/rt-proc-root",O_RDWR|O_CLOEXEC);require(control>=0,"proc root observer");
 int tracer=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(tracer>=0,"entry tracer");
 struct rt_proc_root_observation values[3];require(!ioctl(tracer,RT_SCHED_TRACE_START),"trace start");
 puts("stage,phase,mode,uid,gid,size,blocks,base_nlink,nlink,processes,worker_calls,normal_calls,errors,has_mm,table_unchanged,inode,operations,method,root");
 check(control,directory,argv[1],0,&values[0]);require(!ioctl(control,RT_PROC_ROOT_ADD),"add original proc directories");
 check(control,directory,argv[1],1,&values[1]);require(!ioctl(control,RT_PROC_ROOT_DROP),"remove original proc directories");
 check(control,directory,argv[1],2,&values[2]);
 require(values[1].base_nlink==values[0].base_nlink+3&&values[2].base_nlink==values[0].base_nlink,"original proc root state changes");
 struct rt_sched_trace trace;require(!ioctl(tracer,RT_SCHED_TRACE_READ,&trace)&&trace.count==2,"trace results");
 char path[180];require(snprintf(path,sizeof(path),"/output/%s-trace.csv",argv[1])<(int)sizeof(path),"trace path");FILE *f=fopen(path,"w");require(f!=NULL,"trace output");
 fputs("method,cpu,address,calls\n",f);for(unsigned i=0;i<2;++i)for(unsigned cpu=0;cpu<4;++cpu)fprintf(f,"%u,%u,%llu,%llu\n",i,cpu,(unsigned long long)trace.address[i],(unsigned long long)trace.calls[i][cpu]);require(!fclose(f),"trace close");
 close(tracer);close(control);close(directory);return 0;
}
