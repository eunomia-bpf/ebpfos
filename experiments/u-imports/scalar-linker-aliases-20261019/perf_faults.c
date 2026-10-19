// Exercise Linux software perf sampling through ordinary user page faults.
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
extern char __executable_start[],_etext[];
int main(void) {
 struct perf_event_attr attr;memset(&attr,0,sizeof(attr));
 attr.type=PERF_TYPE_SOFTWARE;attr.size=sizeof(attr);attr.config=PERF_COUNT_SW_PAGE_FAULTS;
 attr.sample_period=32;attr.sample_type=PERF_SAMPLE_IP;attr.disabled=1;attr.exclude_kernel=1;attr.exclude_hv=1;
 int fd=syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);
 if(fd<0){perror("perf_event_open");return 1;}
 long page=sysconf(_SC_PAGESIZE);if(page<=0)return 3;
 size_t ring_bytes=(size_t)page*9;
 struct perf_event_mmap_page *metadata=mmap(0,ring_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 if(metadata==MAP_FAILED){perror("perf mmap");return 3;}
 int evidence=open("/output/perf-samples.csv",O_CREAT|O_WRONLY|O_APPEND,0600);
 if(evidence<0){perror("perf evidence");return 3;}
 if(ioctl(fd,PERF_EVENT_IOC_RESET,0)||ioctl(fd,PERF_EVENT_IOC_ENABLE,0)){perror("perf enable");return 2;}
 for(unsigned round=0;round<8;++round) {
  size_t bytes=(size_t)page*1024;unsigned char *p=mmap(0,bytes,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(p==MAP_FAILED){perror("mmap reservation");return 4;}
  // Guard pages prevent huge-page fault coalescing without madvise support.
  for(unsigned i=0;i<512;++i) {
   unsigned char *address=p+(size_t)i*2*page;
   if(mmap(address,page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)!=address){perror("mmap page");return 4;}
   *address=(unsigned char)(i+round);
  }
  for(unsigned i=0;i<512;++i)if(p[(size_t)i*2*page]!=(unsigned char)(i+round))return 5;
  if(munmap(p,bytes)){perror("munmap");return 6;}
 }
 if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0)){perror("perf disable");return 7;}
 uint64_t count=0;if(read(fd,&count,sizeof(count))!=sizeof(count)||count<4096){fprintf(stderr,"short perf count: %llu\n",(unsigned long long)count);return 8;}
 uint64_t head=__atomic_load_n(&metadata->data_head,__ATOMIC_ACQUIRE),tail=metadata->data_tail;
 uint64_t size=metadata->data_size,offset=metadata->data_offset,samples=0;
 if(!size||offset>ring_bytes||size>ring_bytes-offset||head<tail||head-tail>size)return 10;
 unsigned char *data=(unsigned char *)metadata+offset;
 while(tail<head) {
  struct perf_event_header header;
  for(size_t i=0;i<sizeof(header);++i)((unsigned char *)&header)[i]=data[(tail+i)%size];
  if(header.size<sizeof(header)||header.size>head-tail||header.size>size)return 11;
  if(header.type!=PERF_RECORD_SAMPLE||header.size!=sizeof(header)+sizeof(uint64_t)||
     (header.misc&PERF_RECORD_MISC_CPUMODE_MASK)!=PERF_RECORD_MISC_USER)return 12;
  uint64_t ip=0;
  for(size_t i=0;i<sizeof(ip);++i)((unsigned char *)&ip)[i]=data[(tail+sizeof(header)+i)%size];
  if(ip<(uintptr_t)__executable_start||ip>=(uintptr_t)_etext)return 13;
  ++samples;tail+=header.size;
 }
 if(samples!=count/attr.sample_period){fprintf(stderr,"sample mismatch: %llu/%llu\n",(unsigned long long)samples,(unsigned long long)count);return 14;}
 __atomic_store_n(&metadata->data_tail,head,__ATOMIC_RELEASE);
 if(dprintf(evidence,"%llu,%llu,4096\n",(unsigned long long)count,(unsigned long long)samples)<0||close(evidence))return 15;
 if(munmap(metadata,ring_bytes))return 16;
 if(close(fd)){perror("perf close");return 9;}
 puts("perf-faults: 4096 pages and complete sample records checked");return 0;
}
