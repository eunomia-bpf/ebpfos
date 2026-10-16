// SPDX-License-Identifier: GPL-2.0-only
// A small protected record table, with optional fork snapshots and COW checks.
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <time.h>
#include <errno.h>

static uint64_t now_ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int mappings(unsigned char *area,size_t size) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long lo,hi;int count=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2&&lo<(uintptr_t)area+size&&hi>(uintptr_t)area)++count;
 int bad=ferror(f);if(fclose(f))bad=1;return bad?-1:count;
}
static int equal(const uint64_t *data,const uint64_t *expected,size_t count) {
 for(size_t i=0;i<count;++i)if(data[i]!=expected[i])return 0;
 return 1;
}
static uint64_t checksum(const uint64_t *data,size_t count) {
 uint64_t value=1469598103934665603ULL;
 for(size_t i=0;i<count;++i)value=(value^data[i])*1099511628211ULL;
 return value;
}
static int snapshot(uint64_t *data,const uint64_t *expected,size_t page,size_t count) {
 pid_t child=fork();if(child<0)return -1;
 if(!child){
  if(!equal(data,expected,count))_exit(1);
  if(mprotect(data,page,PROT_READ|PROT_WRITE))_exit(2);
  data[0]^=0x8000000000000000ULL;
  if(data[0]!=(expected[0]^0x8000000000000000ULL))_exit(3);
  _exit(0);
 }
 int status=0;pid_t result;do{result=waitpid(child,&status,0);}while(result<0&&errno==EINTR);
 return result==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&equal(data,expected,count)?0:-1;
}
static int measure(FILE *out,unsigned words,unsigned interval,unsigned rounds) {
 size_t page=(size_t)sysconf(_SC_PAGESIZE);if(page<256*sizeof(uint64_t))return 3;
 size_t count=page/sizeof(uint64_t);uint64_t expected[count];
 uint64_t begin=now_ns();
 unsigned char *area=mmap(NULL,5*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 4;
 uint64_t *data=(uint64_t *)(area+2*page);
 if(mprotect(area+page,3*page,PROT_READ|PROT_WRITE))return 5;
 area[page]=17;area[4*page-1]=43;
 for(size_t i=0;i<count;++i)data[i]=expected[i]=0x123456789abcdef0ULL+i;
 if(mprotect(area+page,3*page,PROT_READ))return 6;
 uint64_t setup_ns=now_ns()-begin;int before=mappings(area,5*page);if(before<1)return 7;
 unsigned snapshots=0;uint64_t snapshot_ns=0,work_begin=now_ns();
 for(unsigned op=0;op<rounds;++op){
  if(mprotect(data,page,PROT_READ|PROT_WRITE))return 8;
  for(unsigned i=0;i<words;++i){
   data[i]=data[i]*6364136223846793005ULL+(uint64_t)op+i+1;
   expected[i]=expected[i]*6364136223846793005ULL+(uint64_t)op+i+1;
  }
  if(mprotect(data,page,PROT_READ))return 9;
  if(interval&&(op+1)%interval==0){
   uint64_t start=now_ns();if(snapshot(data,expected,page,count))return 10;
   snapshot_ns+=now_ns()-start;++snapshots;
  }
 }
 uint64_t work_ns=now_ns()-work_begin;
 if(!equal(data,expected,count)||area[page]!=17||area[4*page-1]!=43)return 11;
 uint64_t hash=checksum(data,count);int after=mappings(area,5*page);if(after<1)return 12;
 uint64_t teardown_begin=now_ns();if(munmap(area,5*page))return 13;
 int remaining=mappings(area,5*page);if(remaining!=0)return 14;
 uint64_t end=now_ns(),teardown_ns=end-teardown_begin;
 fprintf(out,"%u,%u,%u,%u,%u,%zu,%llu,%llu,%llu,%llu,%llu,%.3f,%.3f,%d,%d,%d,%llu\n",
  words,interval,rounds,2*rounds,snapshots,page,(unsigned long long)setup_ns,
  (unsigned long long)work_ns,(unsigned long long)snapshot_ns,(unsigned long long)teardown_ns,
  (unsigned long long)(end-begin),(double)work_ns/rounds,(double)(end-begin)/rounds,
  before,after,remaining,(unsigned long long)hash);
 return ferror(out)?15:0;
}
int main(int argc,char **argv) {
 if(argc<2||argc>3)return 2;
 unsigned rounds=16384;
 if(argc==3){char *end=NULL;unsigned long n=strtoul(argv[2],&end,10);if(!end||*end||n<1||n>1000000)return 2;rounds=(unsigned)n;}
 char path[512];if(snprintf(path,sizeof(path),"%s-records.csv",argv[1])>=(int)sizeof(path))return 2;
 FILE *out=fopen(path,"w");if(!out)return 2;
 fputs("words_per_transaction,snapshot_interval,transactions,mprotect_calls,snapshots,page_bytes,setup_ns,work_ns,snapshot_ns,teardown_ns,total_ns,work_ns_per_transaction,total_ns_per_transaction,vmas_before,vmas_after,remaining_vmas,checksum\n",out);
 const unsigned words[]={1,32,256},intervals[]={0,1024};int rc=0;
 for(unsigned i=0;!rc&&i<3;++i)for(unsigned j=0;!rc&&j<2;++j)rc=measure(out,words[i],intervals[j],rounds);
 if(fclose(out)&&!rc)rc=16;
 if(!rc)puts("EV_RECORDS_OK cases=6 data_and_cow_checked=1");
 return rc;
}
