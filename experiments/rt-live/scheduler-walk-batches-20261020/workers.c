// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
static int transfer(int fd,char*byte,int writing)
{return (writing?write(fd,byte,1):read(fd,byte,1))==1?0:-1;}
int main(void)
{
 puts("case,children,pages,child_checks,parent_checks,reaped");
 for(unsigned round=0;round<64;round++){
  char*area=mmap(0,65536,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 10;
  volatile uint64_t*pages[8];
  for(unsigned i=0;i<8;i++){
   pages[i]=(void*)(area+i*8192);if(mmap((void*)pages[i],4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)!=(void*)pages[i])return 11;
   *pages[i]=10000*round+i;
  }
  int ready[2],release[2];if(pipe(ready)||pipe(release))return 12;
  unsigned children=2+round%3;pid_t pids[4];
  for(unsigned child=0;child<children;child++){
   pids[child]=fork();if(pids[child]<0)return 13;
   if(!pids[child]){
    if(close(ready[0])||close(release[1]))_exit(90);
    for(unsigned i=0;i<8;i++){if(*pages[i]!=10000*round+i)_exit(91);*pages[i]=10000*round+i+100000*(child+1);}
    char byte='x';if(transfer(ready[1],&byte,1)||transfer(release[0],&byte,0))_exit(92);
    for(unsigned i=0;i<8;i++)if(*pages[i]!=10000*round+i+100000*(child+1))_exit(93);
    _exit(0);
   }
  }
  if(close(ready[1])||close(release[0]))return 14;
  char byte=0;for(unsigned i=0;i<children;i++)if(transfer(ready[0],&byte,0))return 15;
  for(unsigned i=0;i<8;i++){if(*pages[i]!=10000*round+i)return 16;*pages[i]+=900000;}
  for(unsigned i=0;i<children;i++)if(transfer(release[1],&byte,1))return 17;
  for(unsigned i=0;i<children;i++){int status=0;if(waitpid(pids[i],&status,0)!=pids[i]||!WIFEXITED(status)||WEXITSTATUS(status))return 18;}
  if(close(ready[0])||close(release[1])||munmap(area,65536))return 19;
  printf("%u,%u,8,%u,8,%u\n",round,children,16*children,children);
 }
 return 0;
}
