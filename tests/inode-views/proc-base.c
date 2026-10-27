// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "proc-base-control.h"
#include "../scheduler-views/trace.h"
#include "runtime/link/include/object_selection.h"
static void require(int condition,const char *message){if(!condition){perror(message);exit(1);}}
static void mark(const char *prefix,const char *suffix)
{char name[512];require(snprintf(name,sizeof(name),"%s.%s",prefix,suffix)>0,"path");int fd=open(name,O_CREAT|O_WRONLY|O_CLOEXEC,0600);require(fd>=0,"mark");close(fd);}
static void wait_mark(const char *prefix,const char *suffix)
{char name[512];require(snprintf(name,sizeof(name),"%s.%s",prefix,suffix)>0,"path");for(int i=0;i<120000;++i){if(!access(name,F_OK))return;usleep(1000);}require(0,"wait marker");}
static unsigned long symbol(const char *wanted)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long address;char kind,name[512];require(file!=NULL,"kallsyms");
 while(fscanf(file,"%lx %c %511s",&address,&kind,name)==3){int c;while((c=fgetc(file))!='\n'&&c!=EOF){}if(!strcmp(name,wanted)){fclose(file);require(address!=0,"symbol address");return address;}}
 fclose(file);fprintf(stderr,"missing symbol: %s\n",wanted);exit(1);
}
static void phase(const char *stage,int *directory,int device,int trace,unsigned long *expected)
{
 struct rt_proc_base_observation rows[2][4];struct rt_sched_trace hits={};
 if(trace>=0)require(!ioctl(trace,RT_SCHED_TRACE_START),"trace start");
 for(int kind=0;kind<2;++kind)for(int cpu=0;cpu<4;++cpu){
  rows[kind][cpu]=(struct rt_proc_base_observation){.directory=directory[kind],.cpu=cpu};
  struct rt_proc_base_observation *row=&rows[kind][cpu];require(!ioctl(device,RT_PROC_BASE_OBSERVE,row),"observe proc inode");
  require(row->calls==64&&row->positive==32&&row->negative==32&&!row->errors&&!row->has_mm,"proc worker results");
  require(row->method==expected[kind],"selected proc method");
 }
 if(trace>=0){require(!ioctl(trace,RT_SCHED_TRACE_READ,&hits),"trace read");require(hits.count==4,"trace methods");}
 for(int kind=0;kind<2;++kind){
  char text[4096];int fd=openat(directory[kind],"status",O_RDONLY|O_CLOEXEC);require(fd>=0,"status open");ssize_t n=read(fd,text,sizeof(text)-1);require(n>0,"status read");text[n]=0;close(fd);require(strstr(text,"Name:")&&strstr(text,"Pid:"),"status fields");
  struct stat st;require(!fstatat(directory[kind],"comm",&st,0)&&S_ISREG(st.st_mode),"comm inode");
  require(fstatat(directory[kind],"rt-absent-proc-entry",&st,0)==-1&&errno==ENOENT,"absent proc entry");
  for(int cpu=0;cpu<4;++cpu){struct rt_proc_base_observation *row=&rows[kind][cpu];
   printf("%s,%d,%d,%u,%u,%u,%d,1,%llu,%llu,%llu",stage,kind,cpu,row->calls,row->positive,row->negative,row->has_mm,(unsigned long long)row->method,(unsigned long long)row->operations,(unsigned long long)row->inode);
   for(int i=0;i<4;++i)printf(",%llu",(unsigned long long)hits.calls[i][cpu]);puts("");
  }
 }
 fflush(stdout);
}
int main(int argc,char **argv)
{
 require(argc>=2,"arguments");
 if(!strcmp(argv[1],"wait")){require(argc==4,"wait arguments");wait_mark(argv[2],argv[3]);return 0;}
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int result=syscall(SYS_delete_module,"rt_proc_base_versions",O_NONBLOCK),error=result?errno:0;
  require(!strcmp(argv[1],"pinned")?(result==-1&&(error==EWOULDBLOCK||error==EBUSY)):!result,"version module lifetime");return 0;
 }
 int hold=!strcmp(argv[1],"hold");require((hold||!strcmp(argv[1],"once"))&&argc==7,"workload arguments");
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);require(!sched_setaffinity(0,sizeof(cpus),&cpus),"affinity");
 unsigned long before[2]={symbol(argv[3]),symbol(argv[4])},after[2]={symbol(argv[5]),symbol(argv[6])};
 int pipefd[2],child_ready[2];require(!pipe2(pipefd,O_CLOEXEC)&&!pipe2(child_ready,O_CLOEXEC),"pipe");pid_t child=fork();require(child>=0,"fork");
 if(!child){char byte;close(pipefd[1]);close(child_ready[0]);require(!rt_object_view_select("/manager.o",-1),"clear child selection");require(write(child_ready[1],"R",1)==1,"child ready");close(child_ready[1]);_exit(read(pipefd[0],&byte,1)==1?0:1);}
 close(pipefd[0]);close(child_ready[1]);char byte;require(read(child_ready[0],&byte,1)==1,"child cleared selection");close(child_ready[0]);
 char name[128];int directory[2];snprintf(name,sizeof(name),"/proc/%d",child);directory[0]=open(name,O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(directory[0]>=0,"process directory");
 snprintf(name,sizeof(name),"/proc/%d/task/%d",child,child);directory[1]=open(name,O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(directory[1]>=0,"thread directory");
 require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
 int device=open("/dev/rt-proc-base-observe",O_RDWR|O_CLOEXEC);require(device>=0,"observer");
 int trace=getenv("RT_PROC_BASE_TRACE")?open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC):-1;if(getenv("RT_PROC_BASE_TRACE"))require(trace>=0,"trace device");
 puts("stage,kind,cpu,calls,positive,negative,has_mm,vfs_checks,method,operations,inode,probe_0,probe_1,probe_2,probe_3");phase("initial",directory,device,trace,before);
 if(hold){
  mark(argv[2],"ready");const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready){int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"ready");close(fd);}
  wait_mark(argv[2],"release");phase("after-unlink",directory,device,trace,after);
  if(trace>=0){close(trace);trace=-1;}mark(argv[2],"done");wait_mark(argv[2],"finish");
 }
 for(int i=0;i<2;++i)close(directory[i]);close(device);if(trace>=0)close(trace);
 require(write(pipefd[1],"X",1)==1,"child finish");close(pipefd[1]);int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"child exit");
 if(hold){mark(argv[2],"dropped");wait_mark(argv[2],"exit");}return 0;
}
