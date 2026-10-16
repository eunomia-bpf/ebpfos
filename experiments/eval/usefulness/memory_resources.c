// SPDX-License-Identifier: GPL-2.0-only
// Userspace VMA pressure/churn measurement. All calls go through Linux syscalls.
#define _GNU_SOURCE
#include <sys/mman.h>
#include <time.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>

static const char *limit_path="/proc/sys/vm/max_map_count";
static unsigned long original_limit;
static int limit_changed;
static uint64_t now(void) {
 struct timespec t;
 if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static unsigned long read_number(const char *path) {
 unsigned long n=0;FILE *f=fopen(path,"r");
 if(!f)return 0;
 if(fscanf(f,"%lu",&n)!=1)n=0;
 fclose(f);return n;
}
static unsigned long vma_type_size(void) {
 FILE *f=fopen("/output/type-sizes.csv","r");
 if(!f)return 0;
 char line[128],name[96];unsigned long size=0,value=0;
 while(fgets(line,sizeof(line),f))
  if(sscanf(line,"%95[^,],%lu",name,&value)==2&&!strcmp(name,"vm_area_struct"))size=value;
 fclose(f);return size;
}
static int write_limit(unsigned long value) {
 FILE *f=fopen(limit_path,"w");
 if(!f)return -1;
 int bad=fprintf(f,"%lu\n",value)<0;
 if(fclose(f))bad=1;
 return bad?-1:0;
}
static void restore_limit(void) {
 if(limit_changed&&write_limit(original_limit)==0)limit_changed=0;
}
static int maps(const void *area,size_t size,int *total) {
 FILE *f=fopen("/proc/self/maps","r");
 if(!f)return -1;
 unsigned long low,high;char line[1024];int count=0;*total=0;
 while(fgets(line,sizeof(line),f)) {
  if(sscanf(line,"%lx-%lx",&low,&high)!=2)continue;
  ++*total;
  if(low<(uintptr_t)area+size&&high>(uintptr_t)area)++count;
 }
 int bad=ferror(f);if(fclose(f))bad=1;
 return bad?-1:count;
}
static unsigned char *page_at(unsigned char *area,size_t page,unsigned i) {
 return area+(5*(size_t)i+1)*page;
}
static int verify(unsigned char *area,size_t page,unsigned regions) {
 for(unsigned i=0;i<regions;++i) {
  unsigned char *p=page_at(area,page,i);
  if(p[0]!=(unsigned char)(17+(i&15))||p[page]!=29||p[2*page]!=43)return -1;
 }
 return 0;
}
static int measure(FILE *out,const char *name,unsigned regions,unsigned rounds,int budget) {
 size_t page=(size_t)sysconf(_SC_PAGESIZE),size=5*(size_t)regions*page;
 uint64_t start=now();
 unsigned char *area=mmap(NULL,size,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(area==MAP_FAILED)return 3;
 int rc=0,total_before=0,total_after=0,remaining=0,total_end=0;
 unsigned long cap=original_limit,object_size=vma_type_size();
 for(unsigned i=0;i<regions;++i) {
  unsigned char *p=page_at(area,page,i);
  if(mprotect(p,3*page,PROT_READ|PROT_WRITE)){rc=4;goto cleanup;}
  p[0]=(unsigned char)(17+(i&15));p[page]=29;p[2*page]=43;
 }
 uint64_t setup_ns=now()-start;
 int before=maps(area,size,&total_before);
 if(before<1){rc=5;goto cleanup;}
 if(budget) {
  // A separate guest-only Linux resource policy, not a verifier limit.
  // Leave the requested VMA headroom after setup in every version.
  cap=(unsigned long)total_before+(unsigned)budget;
  limit_changed=1;
  if(write_limit(cap)){rc=6;goto cleanup;}
 }
 unsigned complete=0,failed=0,first_failed=0;int first_errno=0;
 start=now();
 for(unsigned i=0;i<regions;++i) {
  unsigned char *p=page_at(area,page,i);
  if(mprotect(p+page,page,PROT_READ)||mprotect(p+page,page,PROT_READ|PROT_WRITE)) {
   first_errno=errno;first_failed=i;failed=1;break;
  }
  ++complete;
 }
 uint64_t first_ns=now()-start;
 if(budget) {
  restore_limit();
  if(limit_changed||read_number(limit_path)!=original_limit){rc=7;goto cleanup;}
 }
 if(!budget&&failed){rc=8;goto cleanup;}
 start=now();
 for(unsigned cycle=0;cycle<rounds;++cycle)for(unsigned i=0;i<regions;++i) {
  unsigned char *p=page_at(area,page,i);
  if(mprotect(p+page,page,PROT_READ)||mprotect(p+page,page,PROT_READ|PROT_WRITE)){rc=9;goto cleanup;}
 }
 uint64_t repeat_ns=now()-start;
 int after=maps(area,size,&total_after);
 if(after<1||verify(area,page,regions)){rc=10;goto cleanup;}
 start=now();
 if(munmap(area,size))return 11;
 uint64_t unmap_ns=now()-start;
 remaining=maps(area,size,&total_end);
 if(remaining!=0)return 12;
 fprintf(out,"%s,%u,%u,%u,%u,%d,%u,%d,%d,%d,%d,%lu,%lu,%llu,%llu,%llu,%llu,%llu,%d,%lu\n",
  name,regions,rounds,complete,failed,first_errno,first_failed,before,after,total_before,total_after,cap,object_size,
  (unsigned long long)((after>before&&object_size)?(unsigned long)(after-before)*object_size:0),
  (unsigned long long)setup_ns,(unsigned long long)first_ns,(unsigned long long)repeat_ns,(unsigned long long)unmap_ns,
  remaining,read_number(limit_path));
 return ferror(out)?13:0;
cleanup:
 restore_limit();munmap(area,size);return rc;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 original_limit=read_number(limit_path);
 if(!original_limit||atexit(restore_limit))return 2;
 char path[512];
 if(snprintf(path,sizeof(path),"%s-resources.csv",argv[1])>=(int)sizeof(path))return 2;
 FILE *out=fopen(path,"w");if(!out)return 2;
 fputs("case,regions,repeat_rounds,completed_pairs,failed_pairs,first_errno,first_failed_region,vmas_before,vmas_after,total_before,total_after,map_limit,vm_area_type_bytes,estimated_extra_vma_body_bytes,setup_ns,first_ns,repeat_ns,unmap_ns,remaining_vmas,restored_map_limit\n",out);
 int rc=measure(out,"scale-64",64,8,0);
 if(!rc)rc=measure(out,"scale-512",512,8,0);
 if(!rc)rc=measure(out,"scale-4096",4096,8,0);
 for(unsigned i=0;!rc&&i<16;++i) {
  char name[32];snprintf(name,sizeof(name),"churn-%02u",i);
  rc=measure(out,name,128,0,0);
 }
 if(!rc)rc=measure(out,"mapping-budget",512,0,512);
 for(unsigned headroom=2;!rc&&headroom<=32;headroom*=2) {
  char name[48];snprintf(name,sizeof(name),"small-headroom-%u",headroom);
  rc=measure(out,name,8,0,(int)headroom);
 }
 if(fclose(out)&&!rc)rc=14;
 restore_limit();if(limit_changed&&!rc)rc=15;
 if(!rc)puts("EV_MEMORY_RESOURCES_OK");
 return rc;
}
