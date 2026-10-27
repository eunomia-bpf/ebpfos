// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "pidfs-control.h"
#include "runtime/link/include/object_selection.h"
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *f=fopen("/proc/kallsyms","r");unsigned long long address;char kind,text[512];require(f!=NULL,"symbols");
 while(fscanf(f,"%llx %c %511s%*[^\n]\n",&address,&kind,text)==3)if(!strcmp(text,name)){fclose(f);require(address!=0,"visible method");return address;}
 fclose(f);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static void marker(const char *prefix,const char *suffix,int wait)
{
 char path[160];require(snprintf(path,sizeof(path),"%s.%s",prefix,suffix)<(int)sizeof(path),"marker path");
 if(wait){unsigned i;for(i=0;i<300000&&access(path,F_OK);++i)usleep(1000);require(i<300000,"PID handshake");}
 else{FILE *f=fopen(path,"w");require(f!=NULL,"marker");require(fprintf(f,"%d\n",getpid())>0&&!fclose(f),"marker write");}
}
static void check(const char *stage,unsigned slot,int fd,unsigned long long expected,unsigned generation)
{
 struct stat before,after;require(!fstat(fd,&before),"pidfd stat");require(fcntl(fd,F_GETFD)&FD_CLOEXEC,"pidfd close-on-exec");
 struct rt_pidfs_observation value={.descriptor=fd,.generation=generation};
 int device=open("/dev/rt-pidfs-observe",O_RDWR|O_CLOEXEC);require(device>=0,"PID observer");
 require(!ioctl(device,RT_PIDFS_OBSERVE,&value),"PID worker");close(device);require(!fstat(fd,&after),"pidfd restat");
 require(value.method==expected&&value.calls==64&&value.idmap_calls==128&&!value.errors&&!value.has_mm,"PID method and original mapping objects");
 require(before.st_mode==after.st_mode&&value.mode==after.st_mode&&value.uid==after.st_uid&&value.gid==after.st_gid&&value.size==(unsigned long long)after.st_size&&value.blocks==(unsigned long long)after.st_blocks&&value.nlink==after.st_nlink,"PID attributes unchanged");
 printf("%s,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu\n",stage,slot,(unsigned)after.st_mode,(unsigned)after.st_uid,(unsigned)after.st_gid,(unsigned long long)after.st_size,(unsigned long long)after.st_blocks,(unsigned long long)after.st_nlink,value.calls,value.idmap_calls,value.errors,value.has_mm,value.after[0],value.after[1],(unsigned long long)value.method,(unsigned long long)value.operations,(unsigned long long)value.inode);fflush(stdout);
}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"wait")){if(argc!=4)return 2;marker(argv[2],argv[3],1);return 0;}
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int pinned=!strcmp(argv[1],"pinned");for(unsigned i=0;i<(pinned?1:10000);++i){
   errno=0;long r=syscall(SYS_delete_module,"rt_pidfs_versions",O_NONBLOCK);
   if(pinned){require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"held PID inodes retain code");return 0;}
   if(!r)return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);
  }perror("PID code retirement");return 1;
 }
 puts("stage,slot,mode,uid,gid,size,blocks,nlink,calls,idmap_calls,errors,has_mm,nop_count,invalid_count,method,operations,inode");
 if(!strcmp(argv[1],"global")){
  int fd=syscall(SYS_pidfd_open,getpid(),0);require(fd>=0,"global pidfd");check("baseline",0,fd,symbol("pidfs_getattr"),0);close(fd);return 0;
 }
 if(argc!=7||strcmp(argv[1],"hold"))return 2;
 unsigned initial_gen=atoi(argv[5]),after_gen=atoi(argv[6]);pid_t child=fork();require(child>=0,"PID child");
 if(!child){
  require(!rt_object_view_select("/manager.o",-1),"clear child selection");marker(argv[2],"child-ready",0);marker(argv[2],"stop",1);_exit(0);
 }
 marker(argv[2],"child-ready",1);int fds[3];
 fds[0]=syscall(SYS_pidfd_open,child,0);require(fds[0]>=0,"new child pidfd");
 fds[2]=fcntl(fds[0],F_DUPFD_CLOEXEC,0);require(fds[2]>=0,"duplicate pidfd");
 require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
 fds[1]=syscall(SYS_pidfd_open,child,0);require(fds[1]>=0,"reopen PID after selection cleared");
 unsigned long long initial=symbol(argv[3]),after=symbol(argv[4]);
 for(unsigned i=0;i<3;++i)check("initial",i,fds[i],initial,initial_gen);
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready){int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"PID ready");close(fd);}
 marker(argv[2],"ready",0);marker(argv[2],"release",1);
 for(unsigned i=0;i<3;++i){check("after-unlink",i,fds[i],after,after_gen);close(fds[i]);}
 marker(argv[2],"done",0);marker(argv[2],"finish",1);marker(argv[2],"stop",0);
 int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"PID child exit");return 0;
}
