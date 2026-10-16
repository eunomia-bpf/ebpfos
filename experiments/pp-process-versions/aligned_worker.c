// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include "abi.h"
#include "aligned.h"
static int rendezvous(int input,int output,char value)
{char actual;return write(output,&value,1)!=1||read(input,&actual,1)!=1||actual!=value;}
static unsigned char *mapping(int device,int aligned_argument)
{
 unsigned long reservation_length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(NULL,reservation_length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(reservation==MAP_FAILED)return MAP_FAILED;
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;
 if(aligned_argument)start+=61440;
 int fd=open("/file-store/aligned-policy",O_RDWR);
 unsigned char *p=fd<0?MAP_FAILED:mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,fd,0);
 if(fd>=0)close(fd);
 if(p==MAP_FAILED){munmap(reservation,reservation_length);return MAP_FAILED;}
 if(start>(unsigned long)reservation)munmap(reservation,start-(unsigned long)reservation);
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+reservation_length;
 if(end<limit)munmap((void*)end,limit-end);
 struct pp_file_bind bind={start,PP_ALIGNED_LENGTH};
 if(ioctl(device,PP_FILE_BIND,&bind)){munmap(p,PP_ALIGNED_LENGTH);return MAP_FAILED;}
 return p;
}
static int policy(unsigned char *p,unsigned version,unsigned page)
{
 unsigned long address=(unsigned long)p+page*4096;
 errno=0;int result=mprotect((void*)address,PP_ALIGNED_SPAN,PROT_READ),error=errno;
 if(pp_aligned_result(version,address))return result!=-1||error!=EINVAL;
 return result||mprotect((void*)address,PP_ALIGNED_SPAN,PROT_READ|PROT_WRITE);
}
int main(int argc,char **argv)
{
 if(argc!=8)return 2;alarm(40);setvbuf(stdout,NULL,_IOLBF,0);
 unsigned group=atoi(argv[1]);int device=atoi(argv[2]),views[3]={atoi(argv[3]),atoi(argv[4]),atoi(argv[5])},input=atoi(argv[6]),output=atoi(argv[7]);
 unsigned char *pages=mapping(device,0),*bench[2]={mapping(device,0),mapping(device,1)};
 if(pages==MAP_FAILED||bench[0]==MAP_FAILED||bench[1]==MAP_FAILED)return 3;
 unsigned previous=pp_aligned_versions[group][0],vmas=3;
 for(unsigned phase=0;phase<PP_ALIGNED_PHASES;phase++){
  unsigned version=pp_aligned_versions[group][phase];
  if(dup2(views[version],PP_PROCESS_VIEW_FD)<0||rendezvous(input,output,'r'))return 4;
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((group+phase)%4,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 5;
  int changed=ioctl(device,PP_FILE_REBIND,0);if(changed!=(int)(version==previous?0:vmas))return 6;
  for(unsigned kind=0;kind<2;kind++)for(unsigned window=0;window<128;window++){
   struct pp_file_measure sample={.address=(unsigned long)bench[kind]};
   unsigned long address=sample.address+4096;int expected=pp_aligned_result(version,address);
   if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*expected)return 7;
   printf("aligned-cost,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,phase,version,kind,window,address,(unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  /* Both split boundaries must be aligned, so requests cover 64 KiB.
   * Disjoint requests leave fresh boundaries in every update phase. */
  for(unsigned offset=0;offset<=18;offset+=18){
   unsigned page=64*(phase+1)+offset;unsigned long address=(unsigned long)pages+page*4096;
   if(policy(pages,version,page))return 8;
   int expected=pp_aligned_result(version,address);if(!expected)vmas+=2;
   printf("aligned-policy,%u,%u,%u,%lu,%d,1\n",group,phase,version,address,expected);
  }
  previous=version;pages[4096+group*8]=0xa0+phase;
  if(rendezvous(input,output,'s'))return 9;
  for(unsigned long i=0;i<PP_ALIGNED_LENGTH;i++){
   unsigned char expected=(i==4096||i==4104)?0xa0+phase:0;
   if(pages[i]!=expected)return 10;
  }
  printf("aligned-phase,%u,%u,%u,%d,%u,%lu,1\n",group,phase,version,changed,vmas,PP_ALIGNED_LENGTH);
  if(write(output,"d",1)!=1)return 11;
 }
 for(unsigned i=0;i<3;i++)close(views[i]);close(PP_PROCESS_VIEW_FD);
 if(rendezvous(input,output,'m'))return 12;
 for(unsigned offset=0;offset<=18;offset+=18)if(policy(pages,previous,384+offset))return 13;
 if(munmap(pages,PP_ALIGNED_LENGTH)||munmap(bench[0],PP_ALIGNED_LENGTH)||munmap(bench[1],PP_ALIGNED_LENGTH))return 14;
 if(rendezvous(input,output,'k'))return 15;
 printf("aligned-worker,%u,%d,%d,2,1\n",group,getpid(),getpgrp());return 0;
}
