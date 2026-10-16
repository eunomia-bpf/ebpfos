// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>
static int check(unsigned char *p,unsigned version)
{
 errno=0;int result=mprotect(p+4096,4096,PROT_READ);
 if(version){if(result)return 1;if(mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 2;}
 else if(result!=-1 || errno!=EINVAL)return 3;
 for(unsigned i=0;i<12288;i++)if(p[i]!=(unsigned char)(i*17+3))return 4;
 return 0;
}
int main(int argc,char **argv)
{
 if(argc!=5)return 2;
 int fd=atoi(argv[1]),ready=atoi(argv[3]),release=atoi(argv[4]);unsigned version=atoi(argv[2]);
 unsigned char *p=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(p==MAP_FAILED)return 3;
 for(unsigned i=0;i<12288;i++)p[i]=(unsigned char)(i*17+3);
 if(write(ready,"r",1)!=1)return 4;char token;if(read(release,&token,1)!=1)return 5;
 unsigned tests=0;for(unsigned i=0;i<32;i++){
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((i+getpid())%4,&mask);
  if(sched_setaffinity(0,sizeof(mask),&mask) || check(p,version)||munmap(p,12288))return 6;tests++;sched_yield();
  p=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(p==MAP_FAILED)return 10;
  for(unsigned j=0;j<12288;j++)p[j]=(unsigned char)(j*17+3);
 }
 close(fd);
 pid_t child=fork();if(child<0)return 7;
 if(!child){int result=check(p,version);if(munmap(p,12288))result=1;_exit(result);}
 int status;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))return 8;
 if(check(p,version)||munmap(p,12288))return 9;
 printf("worker,%u,%d,%d,%u,34,12288\n",version,getpid(),getpgrp(),tests);return 0;
}
