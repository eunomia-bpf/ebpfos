// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <time.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <sched.h>
#include "abi.h"
#include "shared_transport.h"
static uint64_t now(void)
{struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int create(int device)
{struct pp_object_create response={.descriptor=-1};if(ioctl(device,PP_OBJECT_CREATE,&response))return -1;return response.descriptor;}
static unsigned char initial(unsigned owner,unsigned i)
{return (unsigned char)(i*17+owner*29+3);}
static unsigned char changed(unsigned owner,unsigned i)
{return (unsigned char)(i*7+owner+0x91);}
static int bytes(const unsigned char *p,unsigned owner,int mutated)
{
 for(unsigned i=0;i<12288;i++)if(p[i]!=(mutated&&i>=8192?changed(owner,i):initial(owner,i)))return 1;
 return 0;
}
static unsigned char *mapping(int fd)
{return mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);}
static int split(unsigned char *p,unsigned version,unsigned group,unsigned iteration,int timed)
{
 errno=0;uint64_t start=now();int result=mprotect(p+4096,4096,PROT_READ);int error=errno;uint64_t elapsed=now()-start;
 if(version){if(result || mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 1;}
 else if(result!=-1 || error!=EINVAL)return 2;
 if(timed)printf("operation,%u,%u,split,%u,%llu\n",group,version,iteration,(unsigned long long)elapsed);
 return 0;
}
int main(int argc,char **argv)
{
#ifdef PP_INHERITED_OBJECTS
 if(argc!=7)return 2;
#else
 if(argc!=4)return 2;
#endif
 setvbuf(stdout,NULL,_IOLBF,0);
 unsigned group=atoi(argv[1]);int device=atoi(argv[2]),channel=atoi(argv[3]);
#ifdef PP_INHERITED_OBJECTS
 int write_channel=atoi(argv[4]);
#else
 int write_channel=channel;
#endif
 for(unsigned i=0;i<64;i++){
  uint64_t start=now();int object=create(device);uint64_t elapsed=now()-start;
  if(object<0 || close(object))return 3;
  printf("operation,%u,%u,create,%u,%llu\n",group,group,i,(unsigned long long)elapsed);
 }
#ifdef PP_INHERITED_OBJECTS
 int own=atoi(argv[5]),peer=atoi(argv[6]);
#else
 int own=create(device),peer=-1;
#endif
 if(own<0)return 4;
 unsigned char *held[2]={mapping(own),MAP_FAILED};if(held[0]==MAP_FAILED)return 5;
 for(unsigned i=0;i<12288;i++)held[0][i]=initial(group,i);
#ifdef PP_INHERITED_OBJECTS
 if(shared_send(write_channel,'c',-1)||shared_receive(channel,'o',NULL))return 7;
#else
 if(shared_send(write_channel,'c',own))return 6;
 if(shared_receive(channel,'o',&peer))return 7;
#endif
 held[1]=mapping(peer);if(held[1]==MAP_FAILED || bytes(held[1],1-group,0))return 8;
 /* Both objects are exercised while this task still selects its own view.
  * A received object's policy differs from that selected process view. */
 for(unsigned i=0;i<64;i++)for(unsigned role=0;role<2;role++){
  unsigned version=role?1-group:group;
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((i+group)%4,&mask);
  if(sched_setaffinity(0,sizeof(mask),&mask))return 9;
  uint64_t start=now();unsigned char *p=mapping(role?peer:own);uint64_t elapsed=now()-start;
  if(p==MAP_FAILED)return 10;
  printf("operation,%u,%u,map,%u,%llu\n",group,version,i,(unsigned long long)elapsed);
  if(split(p,version,group,i,1) || bytes(p,version,0))return 11;
  start=now();int result=munmap(p,12288);elapsed=now()-start;if(result)return 12;
  printf("operation,%u,%u,unmap,%u,%llu\n",group,version,i,(unsigned long long)elapsed);
 }
 /* One writer per object's last page. The socket barriers order these writes
  * before either creator checks the received modification. */
 if(shared_send(write_channel,'b',-1) || shared_receive(channel,'g',NULL))return 22;
 for(unsigned i=8192;i<12288;i++)held[1][i]=changed(1-group,i);
 if(shared_send(write_channel,'r',-1) || shared_receive(channel,'g',NULL))return 13;
 if(bytes(held[0],group,1) || bytes(held[1],1-group,1))return 14;
 close(own);close(peer);close(PP_PROCESS_VIEW_FD);
 errno=0;if(create(device)!=-1 || errno!=EBADF)return 15;
 if(shared_send(write_channel,'m',-1) || shared_receive(channel,'f',NULL))return 16;
 pid_t child=fork();if(child<0)return 17;
 if(!child){
  if(shared_receive(channel,'g',NULL))_exit(18);
  int error=0;
  for(unsigned role=0;role<2;role++){
   unsigned version=role?1-group:group;
   if(split(held[role],version,group,0,0) || bytes(held[role],version,1) || munmap(held[role],12288))error=1;
  }
  close(device);close(channel);if(write_channel!=channel)close(write_channel);_exit(error);
 }
 /* The child is now the last mapping owner in this process group. */
 if(munmap(held[0],12288) || munmap(held[1],12288))return 19;
 close(device);if(shared_send(write_channel,'k',-1))return 20;close(channel);if(write_channel!=channel)close(write_channel);
 int status;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))return 21;
 printf("shared-worker,%u,%d,%d,128,2,24576,1,0\n",group,getpid(),getpgrp());return 0;
}
