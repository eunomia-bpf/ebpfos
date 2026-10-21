// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#define PIPES 64
static int transfer(int fd,void*buffer,size_t length,int output)
{unsigned char*p=buffer;while(length){ssize_t n=output?write(fd,p,length):read(fd,p,length);if(n<0&&errno==EINTR)continue;if(n<=0)return 1;p+=n;length-=n;}return 0;}
int main(void)
{
 int pipes[PIPES][2];long page=sysconf(_SC_PAGESIZE);if(page!=4096)return 1;
 for(unsigned i=0;i<PIPES;i++)if(pipe2(pipes[i],O_CLOEXEC))return 2;
 puts("case,grown,full_shrink_errno,shrunk,bytes,sum");
 for(unsigned i=0;i<PIPES;i++){
  int first=fcntl(pipes[i][0],F_GETPIPE_SZ);if(first<4096)return 3;
  int grown=fcntl(pipes[i][1],F_SETPIPE_SZ,65536);if(grown!=65536||fcntl(pipes[i][0],F_GETPIPE_SZ)!=grown)return 4;
  uint64_t sent[1024],received[1024],sum=0;for(unsigned j=0;j<1024;j++)sent[j]=i*10000ULL+j;
  if(transfer(pipes[i][1],sent,sizeof(sent),1))return 5;
  errno=0;int result=fcntl(pipes[i][0],F_SETPIPE_SZ,4096),saved=errno;if(result!=-1||saved!=EBUSY)return 6;
  if(transfer(pipes[i][0],received,sizeof(received),0))return 7;
  for(unsigned j=0;j<1024;j++){if(sent[j]!=received[j])return 8;sum+=received[j];}
  int shrunk=fcntl(pipes[i][0],F_SETPIPE_SZ,4096);if(shrunk!=4096||fcntl(pipes[i][1],F_GETPIPE_SZ)!=shrunk)return 9;
  int duplicate=dup(pipes[i][0]);if(duplicate<0||close(pipes[i][0]))return 10;
  if(transfer(pipes[i][1],sent,4096,1)||transfer(duplicate,received,4096,0))return 11;
  for(unsigned j=0;j<512;j++)if(sent[j]!=received[j])return 12;
  if(close(duplicate)||close(pipes[i][1]))return 13;
  printf("%u,%d,%d,%d,12288,%llu\n",i,grown,saved,shrunk,(unsigned long long)sum);
 }
 return 0;
}
