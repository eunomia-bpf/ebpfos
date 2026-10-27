// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "tracefs-control.h"
static void require(int ok, const char *message) {if (!ok) {perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];
 require(file!=NULL,"kallsyms");
 while (fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if (!strcmp(found,name)) {fclose(file);require(address!=0,"visible method");return address;}
 fclose(file);fprintf(stderr,"missing method %s\n",name);exit(1);
}
int main(int argc, char **argv)
{
 if (argc<2) return 2;
 if (!strcmp(argv[1],"mount")) {
  require(!mkdir("/tracefs",0700)||errno==EEXIST,"mount directory");
  require(!mount("tracefs","/tracefs","tracefs",0,NULL),"mount tracefs");return 0;
 }
 if (!strcmp(argv[1],"umount")) {require(!umount("/tracefs"),"unmount tracefs");return 0;}
 if (!strcmp(argv[1],"pinned")) {
  errno=0;long result=syscall(SYS_delete_module,"rt_tracefs_versions",O_NONBLOCK);
  require(result==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"tracefs inode retains code");return 0;
 }
 if (!strcmp(argv[1],"unload")) {
  for (unsigned i=0;i<10000;++i) {
   if (!syscall(SYS_delete_module,"rt_tracefs_versions",O_NONBLOCK)) return 0;
   if (errno!=EBUSY&&errno!=EWOULDBLOCK) break;
   usleep(1000);
  }
  perror("tracefs code retirement");return 1;
 }
 if (argc<3) return 2;
 char path[256];require(snprintf(path,sizeof(path),"/tracefs/instances/%s",argv[2])<(int)sizeof(path),"instance path");
 if (!strcmp(argv[1],"remove")) {require(!rmdir(path),"remove trace instance");return 0;}
 if (argc!=4) return 2;
 if (!strcmp(argv[1],"create")) require(!mkdir(path,0700),"create trace instance");
 else if (strcmp(argv[1],"observe")) return 2;
 int fd=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),observer=open("/dev/rt-tracefs-observe",O_RDWR|O_CLOEXEC);
 require(fd>=0&&observer>=0,"open tracefs directory");
 struct stat stat;require(!fchmod(fd,0750)&&!fstat(fd,&stat)&&(stat.st_mode&07777)==0750,"directory mode");
 struct stat missing;errno=0;require(fstatat(fd,"rt-never-created",&missing,0)==-1&&errno==ENOENT,"negative directory lookup");
 struct rt_tracefs_observation result={.descriptor=fd};require(!ioctl(observer,RT_TRACEFS_OBSERVE,&result),"tracefs worker");
 require(result.method==symbol(argv[3])&&result.calls==64&&!result.errors&&!result.has_mm&&result.mode==stat.st_mode&&result.size==(unsigned long long)stat.st_size&&result.blocks==(unsigned long long)stat.st_blocks,"tracefs methods and state");
 puts("mode,size,blocks,nlink,calls,errors,has_mm,method,operations,inode");
 printf("%u,%llu,%llu,%llu,%u,%u,%d,%llu,%llu,%llu\n",(unsigned)stat.st_mode,(unsigned long long)stat.st_size,(unsigned long long)stat.st_blocks,(unsigned long long)stat.st_nlink,result.calls,result.errors,result.has_mm,(unsigned long long)result.method,(unsigned long long)result.operations,(unsigned long long)result.inode);
 close(fd);close(observer);return 0;
}
