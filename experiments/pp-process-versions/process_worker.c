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
#ifdef PP_FILE_MAPPINGS
#include "file_mapping.h"
#endif
static unsigned char *mapping(int fd)
{
#ifdef PP_FILE_MAPPINGS
 unsigned char *p=pp_file_mapping(fd,0);
#else
 unsigned char *p=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
#endif
 if(p!=MAP_FAILED)for(unsigned i=0;i<12288;i++)p[i]=(unsigned char)(i*17+3);
 return p;
}
static int policy(unsigned char *p,unsigned version)
{
 errno=0;int result=mprotect(p+4096,4096,PROT_READ);
 if(version){if(result || mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 1;}
 else if(result!=-1 || errno!=EINVAL)return 2;
 return 0;
}
static int check(unsigned char *p,unsigned version)
{
 if(policy(p,version))return 2;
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
 if(!child){int rc=check(p,version);
#ifdef PP_FILE_MAPPINGS
  for(unsigned i=8192;i<12288;i++)p[i]^=0x5a;
  for(unsigned i=8192;i<12288;i++)if(p[i]!=(unsigned char)(((i*17+3)&255)^0x5a))rc=1;
  printf("file-cow,%u,%u,%d,4096,%d\n",phase,version,getpgrp(),!rc);fflush(stdout);
#endif
  if(munmap(p,12288))rc=1;_exit(rc);}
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
#ifdef PP_FILE_MAPPINGS
 unsigned char *shared=pp_file_mapping(device,1);if(shared==MAP_FAILED)return 18;
#endif
 for(unsigned phase=0;phase<5;phase++){
  unsigned version=versions[group][phase];
  if(dup2(views[version],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)return 12;
  char token='r';if(write(write_channel,&token,1)!=1 || read(channel,&token,1)!=1)return 13;
#ifdef PP_FILE_MAPPINGS
  shared[group*8]=(unsigned char)(0x40+phase);
  token='b';if(write(write_channel,&token,1)!=1 || read(channel,&token,1)!=1)return 19;
  for(unsigned i=0;i<12288;i++){
   unsigned char expected=(i==0||i==8)?(unsigned char)(0x40+phase):(unsigned char)(i*17+3);
   if(shared[i]!=expected)return 20;
  }
#endif
  /* Each held object was created before any evolution. Use an untouched
   * mapping on every phase, so its first split really invokes the old policy. */
  if(check(held[phase],versions[group][0]) || munmap(held[phase],12288))return 14;
  pid_t children[2];
  for(unsigned i=0;i<2;i++){
   children[i]=fork();if(children[i]<0)return 15;
   if(!children[i]){
    char script[256];snprintf(script,sizeof(script),
#ifdef PP_FILE_MAPPINGS
     "exec /file-worker worker %d %u %u unused",
#else
     "exec /process-worker worker %d %u %u unused",
#endif
     device,version,phase);
    execl("/bin/busybox","busybox","sh","-c",script,(char*)NULL);_exit(127);
   }
  }
  for(unsigned i=0;i<2;i++){int status;if(waitpid(children[i],&status,0)!=children[i] || !WIFEXITED(status) || WEXITSTATUS(status))return 16;}
  printf("phase,%u,%u,%u,%u,36,1\n",group,phase,version,versions[group][0]);fflush(stdout);
  token='d';if(write(write_channel,&token,1)!=1)return 17;
 }
#ifdef PP_FILE_MAPPINGS
 close(views[0]);close(views[1]);close(PP_PROCESS_VIEW_FD);
 char token='m';if(write(write_channel,&token,1)!=1 || read(channel,&token,1)!=1)return 21;
 pid_t last=fork();if(last<0)return 22;
 if(!last){
  if(read(channel,&token,1)!=1 || token!='g')_exit(23);
  int result=policy(shared,versions[group][0]);
  for(unsigned i=0;i<12288;i++)if(shared[i]!=((i==0||i==8)?0x44:(unsigned char)(i*17+3)))result=1;
  if(munmap(shared,12288))result=1;
  close(device);close(channel);if(write_channel!=channel)close(write_channel);_exit(result);
 }
 if(munmap(shared,12288))return 24;
 token='k';if(write(write_channel,&token,1)!=1)return 25;
 close(channel);if(write_channel!=channel)close(write_channel);
 int status;if(waitpid(last,&status,0)!=last||!WIFEXITED(status)||WEXITSTATUS(status))return 26;
 printf("file-shared,%u,%d,%u,5,61440,1\n",group,getpgrp(),versions[group][0]);fflush(stdout);
#else
 close(views[0]);close(views[1]);close(PP_PROCESS_VIEW_FD);close(channel);if(write_channel!=channel)close(write_channel);
#endif
 close(device);return 0;
}
