// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <linux/capability.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include "abi.h"
#include "aligned.h"
#ifndef PP_LAUNCH_TAG
#define PP_LAUNCH_TAG "launch"
#endif
static int token(int fd,char value,int send)
{char actual=value;return (send?write(fd,&actual,1):read(fd,&actual,1))!=1||actual!=value;}
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-22:0;}
static unsigned char *mapping(unsigned shared,unsigned kind)
{
 unsigned long length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(reservation==MAP_FAILED)return MAP_FAILED;
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;
 if(kind)start+=61440;
 int file=open("/file-store/launch-policy",O_RDWR);
 unsigned char *p=file<0?MAP_FAILED:mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,
  (shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);
 if(file>=0)close(file);
 if(p==MAP_FAILED){munmap(reservation,length);return MAP_FAILED;}
 if(start>(unsigned long)reservation)munmap(reservation,start-(unsigned long)reservation);
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
 if(end<limit)munmap((void*)end,limit-end);
 return p;
}
int main(int argc,char **argv)
{
 if(argc!=10)return 2;alarm(40);setvbuf(stdout,NULL,_IOLBF,0);
 unsigned mode=atoi(argv[1]),test=atoi(argv[2]),group=atoi(argv[3]),desired=atoi(argv[4]),effective=atoi(argv[5]),missing=atoi(argv[6]);
 int device=atoi(argv[7]),input=atoi(argv[8]),output=atoi(argv[9]);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 3;
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 uid_t uid,euid,suid;gid_t gid,egid,sgid;
 if(syscall(SYS_capget,&header,caps)||getresuid(&uid,&euid,&suid)||getresgid(&gid,&egid,&sgid))return 4;
 if(uid!=1000||euid!=1000||suid!=1000||gid!=1000||egid!=1000||sgid!=1000||getgroups(0,NULL)||
    caps[0].effective||caps[1].effective||caps[0].permitted||caps[1].permitted||caps[0].inheritable||caps[1].inheritable)return 5;
 printf(PP_LAUNCH_TAG "-identity,%u,%u,%u,%u,%u,%u,%d,%d,%d,1000,1000,0\n",mode,test,group,desired,effective,missing,getpid(),getppid(),getpgrp());
 errno=0;int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD),error=errno;
 if(missing?(flags!=-1||error!=EBADF):flags!=0)return 6;
 printf(PP_LAUNCH_TAG "-fd,%u,%u,%u,%u,%d\n",mode,test,group,!missing,flags);
 if(token(output,'t',1)||token(input,'g',0))return 7;
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned char *p=mapping(shared,kind);if(p==MAP_FAILED)return 8;
  struct pp_file_bind request={(unsigned long)p,PP_ALIGNED_LENGTH};errno=0;
  int bound=ioctl(device,PP_FILE_BIND,&request),bind_error=errno;
  if(missing?(bound!=-1||bind_error!=EBADF):bound!=0)return 9;
  if(token(output,'a',1)||token(input,'b',0))return 10;
  unsigned long address=(unsigned long)p+4096;int result=0,data=0;
  if(!missing){
   int want=expected(effective,shared,address);
   for(unsigned window=0;window<32;window++){
    struct pp_file_measure sample={.address=(unsigned long)p};
    if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*want)return 11;
    printf(PP_LAUNCH_TAG "-cost,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",mode,test,group,desired,effective,shared,kind,window,address,
     (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
   }
   errno=0;int rc=mprotect((void*)address,65536,PROT_READ),saved=errno;
   result=rc==-1&&saved==EINVAL?-22:rc==0?0:1;
   if(result!=want||(!result&&mprotect((void*)address,65536,PROT_READ|PROT_WRITE)))return 12;
   int file=open("/file-store/launch-policy",O_RDWR);if(file<0)return 13;
   unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);
   if(alias==MAP_FAILED)return 14;
   unsigned long byte=1048576+8*group;
   if(p[byte]||alias[byte])return 15;
   p[byte]=0xb0+group;
   if(p[byte]!=0xb0+group||alias[byte]!=(shared?0xb0+group:0))return 16;
   p[byte]=0;
   if(p[byte]||alias[byte]||munmap(alias,PP_ALIGNED_LENGTH))return 17;
   data=1;
  }
  printf(PP_LAUNCH_TAG "-policy,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%d,%u,%d,%u,1\n",mode,test,group,desired,effective,missing,shared,kind,address,
   missing?bind_error:0,!missing,result,data);
  if(token(output,'c',1)||token(input,'d',0)||munmap(p,PP_ALIGNED_LENGTH))return 18;
 }
 printf(PP_LAUNCH_TAG "-worker,%u,%u,%u,%d,0\n",mode,test,group,getpid());return 0;
}
