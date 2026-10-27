// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "namespace-control.h"
#include "../scheduler-views/trace.h"
#include "runtime/link/include/object_selection.h"
static void require(int condition,const char *message){if(!condition){perror(message);exit(1);}}
static void path(char *out,size_t size,const char *prefix,const char *suffix)
{require(snprintf(out,size,"%s.%s",prefix,suffix)>0,"path");}
static void mark(const char *prefix,const char *suffix)
{char name[512];path(name,sizeof(name),prefix,suffix);int fd=open(name,O_CREAT|O_WRONLY|O_CLOEXEC,0600);require(fd>=0,"mark");close(fd);}
static void wait_mark(const char *prefix,const char *suffix)
{char name[512];path(name,sizeof(name),prefix,suffix);for(int i=0;i<120000;++i){if(!access(name,F_OK))return;usleep(1000);}require(0,"wait marker");}
static unsigned long symbol(const char *wanted)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long address;char kind,name[512];require(file!=NULL,"kallsyms");
 while(fscanf(file,"%lx %c %511s",&address,&kind,name)==3){int c;while((c=fgetc(file))!='\n'&&c!=EOF){}if(!strcmp(name,wanted)){fclose(file);require(address!=0,"symbol address");return address;}}
 fclose(file);fprintf(stderr,"missing symbol: %s\n",wanted);exit(1);
}
static void link_text(int descriptor,const char *name,char *out,size_t size)
{ssize_t n=readlinkat(descriptor,name,out,size-1);require(n>0&&(size_t)n<size-1,"namespace readlink");out[n]=0;}
static void phase(const char *stage,int directory,int link,int device,int trace,
 unsigned long expected,unsigned long link_ops,unsigned long ns_ops,const char *reference)
{
 struct rt_namespace_observation rows[4];struct rt_sched_trace hits={};char target[128];
 if(trace>=0)require(!ioctl(trace,RT_SCHED_TRACE_START),"trace start");
 link_text(link,"",target,sizeof(target));require(!strcmp(target,reference),"namespace target unchanged");
 for(int cpu=0;cpu<4;++cpu){
  rows[cpu]=(struct rt_namespace_observation){.directory=directory,.link=link,.cpu=cpu};
  require(!ioctl(device,RT_NAMESPACE_OBSERVE,&rows[cpu]),"observe namespace inode");
  require(rows[cpu].calls==64&&rows[cpu].negative==64&&!rows[cpu].errors&&!rows[cpu].has_mm,"namespace worker results");
  require(rows[cpu].method==expected&&rows[cpu].link_operations==link_ops&&rows[cpu].namespace_operations==ns_ops,"original namespace allocations and selected method");
 }
 if(trace>=0){require(!ioctl(trace,RT_SCHED_TRACE_READ,&hits),"trace read");require(hits.count==2,"trace methods");}
 for(int cpu=0;cpu<4;++cpu)printf("%s,%d,%u,%u,%d,1,1,1,%llu,%llu,%llu,%llu,%llu\n",stage,cpu,rows[cpu].calls,rows[cpu].negative,rows[cpu].has_mm,(unsigned long long)rows[cpu].method,(unsigned long long)rows[cpu].operations,(unsigned long long)rows[cpu].inode,(unsigned long long)hits.calls[0][cpu],(unsigned long long)hits.calls[1][cpu]);
 fflush(stdout);
}
int main(int argc,char **argv)
{
 require(argc>=2,"arguments");
 if(!strcmp(argv[1],"wait")){require(argc==4,"wait arguments");wait_mark(argv[2],argv[3]);return 0;}
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int result=syscall(SYS_delete_module,"rt_namespace_versions",O_NONBLOCK),error=result?errno:0;
  require(!strcmp(argv[1],"pinned")?(result==-1&&(error==EWOULDBLOCK||error==EBUSY)):!result,"version module lifetime");return 0;
 }
 int hold=!strcmp(argv[1],"hold");require((hold||!strcmp(argv[1],"once"))&&argc==5,"workload arguments");
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);require(!sched_setaffinity(0,sizeof(cpus),&cpus),"affinity");
 unsigned long before=symbol(argv[3]),after=symbol(argv[4]);
 unsigned long link_ops=symbol("__ebpfos_native_import_proc_ns_link_inode_operations"),ns_ops=symbol("mntns_operations");
 char reference[128],name[128];
 int pipefd[2],child_ready[2];require(!pipe2(pipefd,O_CLOEXEC)&&!pipe2(child_ready,O_CLOEXEC),"pipe");pid_t child=fork();require(child>=0,"fork");
 if(!child){char byte;close(pipefd[1]);close(child_ready[0]);require(!rt_object_view_select("/manager.o",-1),"clear child selection");require(write(child_ready[1],"R",1)==1,"child ready");close(child_ready[1]);_exit(read(pipefd[0],&byte,1)==1?0:1);}
 close(pipefd[0]);close(child_ready[1]);char ready_byte;require(read(child_ready[0],&ready_byte,1)==1,"child selection cleared");close(child_ready[0]);
 snprintf(name,sizeof(name),"/proc/%d/ns",child);int directory=open(name,O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(directory>=0,"namespace directory");
 int link=openat(directory,"mnt",O_PATH|O_NOFOLLOW|O_CLOEXEC);require(link>=0,"held namespace symlink");
 require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
 link_text(AT_FDCWD,"/proc/self/ns/mnt",reference,sizeof(reference));require(!strncmp(reference,"mnt:[",5),"mount namespace name");
 struct stat st;require(!fstat(link,&st)&&S_ISLNK(st.st_mode),"namespace inode");
 int device=open("/dev/rt-namespace-observe",O_RDWR|O_CLOEXEC);require(device>=0,"observer");
 int trace=getenv("RT_NAMESPACE_TRACE")?open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC):-1;
 if(getenv("RT_NAMESPACE_TRACE"))require(trace>=0,"trace device");
 puts("stage,cpu,calls,negative,has_mm,readlink_match,original_link_operations,original_namespace_operations,method,operations,inode,probe_first,probe_second");
 phase("initial",directory,link,device,trace,before,link_ops,ns_ops,reference);
 if(hold){
  mark(argv[2],"ready");const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready){int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"ready");close(fd);}
  wait_mark(argv[2],"release");phase("after-unlink",directory,link,device,trace,after,link_ops,ns_ops,reference);
  if(trace>=0){close(trace);trace=-1;}mark(argv[2],"done");wait_mark(argv[2],"finish");
 }
 close(link);close(directory);close(device);if(trace>=0)close(trace);
 require(write(pipefd[1],"X",1)==1,"child finish");close(pipefd[1]);int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"child exit");
 if(hold){mark(argv[2],"dropped");wait_mark(argv[2],"exit");}return 0;
}
