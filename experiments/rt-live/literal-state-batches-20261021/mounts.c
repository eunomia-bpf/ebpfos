// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>
#define MOUNTS 64
int main(void)
{
 if(mkdir("/mounts",0755)&&errno!=EEXIST)return 1;
 for(unsigned i=0;i<MOUNTS;i++){
  char path[64];snprintf(path,sizeof(path),"/mounts/%u",i);if(mkdir(path,0755)&&errno!=EEXIST)return 1;
  if(mount("tmpfs",path,"tmpfs",0,"size=64k")){perror("mount");return 1;}
 }
 puts("case,bytes,first,last");
 for(unsigned i=0;i<MOUNTS;i++){
  char path[96];snprintf(path,sizeof(path),"/mounts/%u/state",i);int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);if(fd<0)return 1;
  uint64_t wanted[512],actual[512];for(unsigned j=0;j<512;j++)wanted[j]=0x1234567800000000ULL+512*i+j;
  if(write(fd,wanted,sizeof(wanted))!=sizeof(wanted)||lseek(fd,0,SEEK_SET)!=0||read(fd,actual,sizeof(actual))!=sizeof(actual))return 1;
  for(unsigned j=0;j<512;j++)if(wanted[j]!=actual[j])return 1;
  if(fsync(fd)||close(fd)||unlink(path))return 1;
  printf("%u,4096,%llu,%llu\n",i,(unsigned long long)actual[0],(unsigned long long)actual[511]);
 }
 for(unsigned i=MOUNTS;i;i--){char path[64];snprintf(path,sizeof(path),"/mounts/%u",i-1);if(umount(path)||rmdir(path))return 1;}
 return 0;
}
