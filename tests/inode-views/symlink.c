// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "../scheduler-views/trace.h"

static void require(int ok,const char *what)
{
 if(!ok){fprintf(stderr,"%s: errno=%d\n",what,errno);exit(1);}
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"pinned") || !strcmp(argv[1],"unload")){
  int result=syscall(SYS_delete_module,"rt_symlink_versions",O_NONBLOCK),error=result?errno:0;
  if(!strcmp(argv[1],"pinned"))require(result<0&&(error==EWOULDBLOCK||error==EBUSY),"module still pinned");
  else require(!result,"module unload");
  printf("error\n%d\n",error);return 0;
 }
 int tracing=!strcmp(argv[1],"trace"),trace=-1;
 if(!tracing&&strcmp(argv[1],"native"))return 2;
 if(tracing){
  trace=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(trace>=0,"trace device");
  require(!ioctl(trace,RT_SCHED_TRACE_START),"start trace");
 }
 const char *directory="/tmp/rt-symlink";
 require(!mkdir(directory,0700),"mount directory");
 require(!mount("bpf",directory,"bpf",0,NULL),"mount bpffs");
 int fd=open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(fd>=0,"open bpffs");
 puts("cpu,created,read,removed,target_bytes,mode_0777,nlink_one");
 for(unsigned cpu=0;cpu<4;++cpu){
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
  require(!sched_setaffinity(0,sizeof(mask),&mask),"CPU affinity");
  unsigned bytes=0;
  for(unsigned i=0;i<64;++i){
   char name[32],target[64],actual[64];
   require(snprintf(name,sizeof(name),"link-%u-%u",cpu,i)>0,"link name");
   require(snprintf(target,sizeof(target),"target-%u-%u",cpu,i)>0,"link target");
   require(!symlinkat(target,fd,name),"create symlink");
   ssize_t n=readlinkat(fd,name,actual,sizeof(actual));
   require(n==(ssize_t)strlen(target)&&!memcmp(actual,target,n),"read symlink target");
   struct stat st;require(!fstatat(fd,name,&st,AT_SYMLINK_NOFOLLOW),"stat symlink");
   require(S_ISLNK(st.st_mode)&&(st.st_mode&0777)==0777&&st.st_nlink==1,"symlink attributes");
   require(!unlinkat(fd,name,0),"remove symlink");bytes+=n;
  }
  printf("%u,64,64,64,%u,64,64\n",cpu,bytes);fflush(stdout);
 }
 require(!close(fd),"close bpffs");require(!umount(directory),"unmount bpffs");
 require(!rmdir(directory),"remove mount directory");
 if(tracing){
  struct rt_sched_trace observations;require(!ioctl(trace,RT_SCHED_TRACE_READ,&observations),"read trace");
  require(!close(trace)&&observations.count==2,"two generation probes");
  FILE *f=fopen("/output/trace.csv","w");require(f!=NULL,"trace output");
  fputs("method,cpu,address,calls\n",f);
  for(unsigned m=0;m<2;++m)for(unsigned cpu=0;cpu<4;++cpu)
   fprintf(f,"%u,%u,%llu,%llu\n",m,cpu,(unsigned long long)observations.address[m],(unsigned long long)observations.calls[m][cpu]);
  require(!fclose(f),"trace close");
 }
 return 0;
}
