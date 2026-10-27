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
#include <unistd.h>
#include "shared-control.h"
#include "tests/scheduler-views/trace.h"
static void require(int ok,const char *message) {if (!ok) {perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 if (!strcmp(name,"original")) return 0;
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];require(file!=NULL,"kallsyms");
 while (fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if (!strcmp(found,name)) {fclose(file);require(address!=0,"visible method");return address;}
 fclose(file);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static void snapshot(int directory,unsigned long long expected,struct rt_shared_inode *result)
{
 int control=open("/dev/rt-shared-inode",O_RDWR|O_CLOEXEC);require(control>=0,"inode observer");
 memset(result,0,sizeof(*result));result->descriptor=directory;result->expected=expected;
 require(!ioctl(control,RT_SHARED_INODE_SNAPSHOT,result)&&result->unchanged,"immutable inode table and method entry");close(control);
}
static int create(int directory,const char *name,const char *text)
{
 int fd=openat(directory,name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);require(fd>=0,"create tmpfs file");
 require(write(fd,text,strlen(text))==(ssize_t)strlen(text),"write file");return fd;
}
static unsigned long long nlink(int fd)
{struct stat stat;require(!fstat(fd,&stat),"file stat");return stat.st_nlink;}
int main(int argc,char **argv)
{
 if (argc<2) return 2;
 if (!strcmp(argv[1],"mount")) {require(!mkdir("/sharedfs",0700)||errno==EEXIST,"mount directory");require(!mount("tmpfs","/sharedfs","tmpfs",0,NULL),"mount tmpfs");return 0;}
 if (!strcmp(argv[1],"umount")) {require(!umount("/sharedfs"),"unmount tmpfs");return 0;}
 if (argc!=4) return 2;
 int direct=!strcmp(argv[1],"unlink");require(direct||!strcmp(argv[1],"rename"),"workload mode");
 int directory=open("/sharedfs",O_RDONLY|O_DIRECTORY|O_CLOEXEC);require(directory>=0,"tmpfs directory");
 unsigned long long expected=symbol(argv[2]);struct rt_shared_inode before,after;snapshot(directory,expected,&before);
 int tracer=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(tracer>=0,"entry tracer");
 require(!ioctl(tracer,RT_SCHED_TRACE_START),"start entry trace");
 unsigned old_zero=0,prefixes=0,checksums=0;
 for (unsigned i=0;i<32;++i) {
  int first=create(directory,"first","source"),old=create(directory,"old","target");
  require(nlink(first)==1&&nlink(old)==1,"initial link counts");
  if (direct) {
   require(!unlinkat(directory,"old",0)&&nlink(old)==0,"unlink held file");
   require(!renameat(directory,"first",directory,"old"),"rename into empty name");
  } else {
   require(!renameat(directory,"first",directory,"old")&&nlink(old)==0,"rename over held target");
  }
  ++old_zero;char text[7]={};require(pread(old,text,6,0)==6&&!memcmp(text,"target",6),"unlinked target data");++prefixes;
  memset(text,0,sizeof(text));require(pread(first,text,6,0)==6&&!memcmp(text,"source",6)&&nlink(first)==1,"renamed source data");
  int final=openat(directory,"old",O_RDONLY|O_CLOEXEC);require(final>=0,"reopen renamed source");memset(text,0,sizeof(text));require(read(final,text,6)==6&&!memcmp(text,"source",6),"published data");++checksums;close(final);close(first);close(old);
  // The final cleanup has the same source method in both modes.
  require(!unlinkat(directory,"old",0),"final unlink");
 }
 struct rt_sched_trace trace;require(!ioctl(tracer,RT_SCHED_TRACE_READ,&trace)&&trace.count==3,"entry trace");close(tracer);
 snapshot(directory,expected,&after);require(before.inode==after.inode&&before.operations==after.operations&&before.method==after.method,"retained inode and table identity");
 char path[160];require(snprintf(path,sizeof(path),"/output/%s-trace.csv",argv[3])<(int)sizeof(path),"trace path");FILE *output=fopen(path,"w");require(output!=NULL,"trace output");
 fputs("method,cpu,address,calls\n",output);for (unsigned i=0;i<3;++i)for (unsigned cpu=0;cpu<4;++cpu)fprintf(output,"%u,%u,%llu,%llu\n",i,cpu,(unsigned long long)trace.address[i],(unsigned long long)trace.calls[i][cpu]);require(!fclose(output),"trace output close");
 puts("mode,rounds,old_zero,held_data,published_data,table_unchanged,inode,operations,method,target");
 printf("%s,32,%u,%u,%u,%u,%llu,%llu,%llu,%llu\n",argv[1],old_zero,prefixes,checksums,after.unchanged,(unsigned long long)after.inode,(unsigned long long)after.operations,(unsigned long long)after.method,(unsigned long long)after.target);close(directory);return 0;
}
