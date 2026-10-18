// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
static long maps(uintptr_t address,size_t bytes) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char *line=0;size_t size=0;long count=0;unsigned long lo,hi;
 while(getline(&line,&size,f)>0)
  if(sscanf(line,"%lx-%lx",&lo,&hi)==2&&(!address||(lo<address+bytes&&hi>address)))++count;
 free(line);return fclose(f)?-1:count;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 FILE *f=fopen("/proc/sys/vm/max_map_count","r");unsigned limit=0;
 if(!f||fscanf(f,"%u",&limit)!=1||fclose(f)||limit<256||limit>100000)return 3;
 size_t page=(size_t)sysconf(_SC_PAGESIZE),pages=(size_t)limit+128,bytes=pages*page;
 unsigned char *area=mmap(0,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(area==MAP_FAILED)return 4;
 for(size_t i=0;i<pages;++i)area[i*page]=(unsigned char)(i*13+7);
 long before=maps(0,0);unsigned complete=0;int error=0;
 for(size_t i=0;i<pages;++i) {
  if(mprotect(area+i*page,page,PROT_READ)||mprotect(area+i*page,page,PROT_READ|PROT_WRITE)){error=errno;break;}
  if(area[i*page]!=(unsigned char)(i*13+7))return 5;
  ++complete;
 }
 long fragmented=maps(0,0);int data_ok=1;
 for(size_t i=0;i<pages;++i)if(area[i*page]!=(unsigned char)(i*13+7))data_ok=0;
 if(munmap(area,bytes))return 6;long remaining=maps((uintptr_t)area,bytes);
 f=fopen(argv[1],"w");if(!f)return 7;
 fputs("configured_map_limit,pages,completed,errno,data_ok,initial_vmas,final_vmas_before_unmap,remaining_region_vmas\n",f);
 fprintf(f,"%u,%zu,%u,%d,%d,%ld,%ld,%ld\n",limit,pages,complete,error,data_ok,before,fragmented,remaining);
 if(fclose(f)||!data_ok||remaining)return 8;
 printf("success=%d pages=%zu completed=%u errno=%d data_ok=1 unmapped=1\n",!error&&complete==pages,pages,complete,error);
 return 0;
}
