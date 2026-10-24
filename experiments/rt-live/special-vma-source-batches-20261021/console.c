// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/auxv.h>
#include <sys/mman.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"special mapping case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
static int vdso(unsigned long *start,unsigned long *end) {
 FILE *stream=fopen("/proc/self/maps","r");if(!stream)return -1;char line[512];int found=0;
 while(fgets(line,sizeof(line),stream))if(strstr(line,"[vdso]")){found=sscanf(line,"%lx-%lx",start,end)==2;break;}
 return fclose(stream)||!found?-1:0;
}
int main(void) {
 puts("case,checks,errors,vdso_bytes,protect_errno,unmap_errno,shrink_errno,anonymous_bytes,retained_byte,stack_entries");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;unsigned long start,end;CHECK(vdso(&start,&end)==0);CHECK(start==getauxval(AT_SYSINFO_EHDR)&&end-start>=8192);
  unsigned char header[16];memcpy(header,(void*)start,sizeof(header));CHECK(!memcmp(header,"\177ELF",4));
  errno=0;int rc=mprotect((void*)start,4096,PROT_READ),protect_error=errno;CHECK(rc==-1&&protect_error==EINVAL);
  errno=0;rc=munmap((void*)(start+4096),4096);int unmap_error=errno;CHECK(rc==-1&&unmap_error==EINVAL);
  errno=0;void *shrunk=mremap((void*)start,end-start,end-start-4096,MREMAP_MAYMOVE);int shrink_error=errno;CHECK(shrunk==MAP_FAILED&&shrink_error==EINVAL);
  CHECK(!memcmp(header,(void*)start,sizeof(header)));unsigned long after,limit;CHECK(vdso(&after,&limit)==0&&after==start&&limit==end);
  unsigned char *memory=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(memory!=MAP_FAILED);
  memory[0]=index+1;memory[4096]=index+2;memory[8192]=index+3;CHECK(mprotect(memory+4096,4096,PROT_READ)==0);
  CHECK(memory[0]==index+1&&memory[4096]==index+2&&memory[8192]==index+3);CHECK(mprotect(memory+4096,4096,PROT_READ|PROT_WRITE)==0);
  memory[4096]++;CHECK(memory[4096]==index+3);CHECK(munmap(memory+4096,4096)==0);CHECK(memory[0]==index+1&&memory[8192]==index+3);
  CHECK(munmap(memory,4096)==0);CHECK(munmap(memory+8192,4096)==0);
  FILE *stream=fopen("/proc/self/smaps","r");CHECK(stream!=NULL);char line[512];unsigned stacks=0;
  while(fgets(line,sizeof(line),stream))if(strstr(line,"[stack]"))stacks++;
  CHECK(!ferror(stream));CHECK(fclose(stream)==0);CHECK(stacks==1);
  printf("%u,%u,0,%lu,%d,%d,%d,12288,%u,%u\n",index,checks,end-start,protect_error,unmap_error,shrink_error,index+3,stacks);
 }
 return 0;
}
