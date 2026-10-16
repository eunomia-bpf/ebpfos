// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sched.h>
#include "abi.h"
static unsigned char *mapping(int fd)
{
 unsigned char *p=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 if(p!=MAP_FAILED)for(unsigned i=0;i<12288;i++)p[i]=(unsigned char)(i*17+3);
 return p;
}
static int check(unsigned char *p,unsigned version)
{
 errno=0;int result=mprotect(p+4096,4096,PROT_READ);
 if(version){if(result || mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 1;}
 else if(result!=-1 || errno!=EINVAL)return 2;
 for(unsigned i=0;i<12288;i++)if(p[i]!=(unsigned char)(i*17+3))return 3;
 return 0;
}
static int worker(int fd,unsigned version,unsigned phase)
{
 int fresh=open("/dev/pp-versions",O_RDWR);if(fresh<0)return 4;
 unsigned char *p=MAP_FAILED;
 for(unsigned i=0;i<16;i++){
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((i+getpid())%4,&mask);
  if(sched_setaffinity(0,sizeof(mask),&mask))return 5;
  /* An inherited common device file and a fresh open must both use this
   * process's view. No per-file policy is installed by the workers. */
  p=mapping(i&1?fresh:fd);if(p==MAP_FAILED || check(p,version) || munmap(p,12288))return 6;
  sched_yield();
 }
 p=mapping(fd);if(p==MAP_FAILED)return 7;
 close(fd);close(fresh);
 pid_t child=fork();if(child<0)return 8;
 if(!child){int rc=check(p,version);if(munmap(p,12288))rc=1;_exit(rc);}
 int status;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))return 9;
 if(check(p,version) || munmap(p,12288))return 10;
 printf("worker,%u,%u,%d,%d,18,12288\n",phase,version,getpid(),getpgrp());return 0;
}
int main(int argc,char **argv)
{
 if(argc!=6&&argc!=7)return 2;
 if(argv[1][0]=='w')return worker(atoi(argv[2]),atoi(argv[3]),atoi(argv[4]));
 unsigned group=atoi(argv[1]);int device=atoi(argv[2]),views[2]={atoi(argv[3]),atoi(argv[4])};
 int channel=atoi(argv[5]),write_channel=argc==7?atoi(argv[6]):channel;
 const unsigned versions[2][5]={{0,1,1,0,0},{1,1,0,0,1}};
 unsigned char *held[5];
 for(unsigned i=0;i<5;i++){held[i]=mapping(device);if(held[i]==MAP_FAILED)return 11;}
 for(unsigned phase=0;phase<5;phase++){
  unsigned version=versions[group][phase];
  if(dup2(views[version],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)return 12;
  char token='r';if(write(write_channel,&token,1)!=1 || read(channel,&token,1)!=1)return 13;
  /* Each held object was created before any evolution. Use an untouched
   * mapping on every phase, so its first split really invokes the old policy. */
  if(check(held[phase],versions[group][0]) || munmap(held[phase],12288))return 14;
  pid_t children[2];
  for(unsigned i=0;i<2;i++){
   children[i]=fork();if(children[i]<0)return 15;
   if(!children[i]){
    char script[256];snprintf(script,sizeof(script),"exec /process-worker worker %d %u %u unused",device,version,phase);
    execl("/bin/busybox","busybox","sh","-c",script,(char*)NULL);_exit(127);
   }
  }
  for(unsigned i=0;i<2;i++){int status;if(waitpid(children[i],&status,0)!=children[i] || !WIFEXITED(status) || WEXITSTATUS(status))return 16;}
  printf("phase,%u,%u,%u,%u,36,1\n",group,phase,version,versions[group][0]);fflush(stdout);
  token='d';if(write(write_channel,&token,1)!=1)return 17;
 }
 close(views[0]);close(views[1]);close(PP_PROCESS_VIEW_FD);close(device);close(channel);if(write_channel!=channel)close(write_channel);return 0;
}
