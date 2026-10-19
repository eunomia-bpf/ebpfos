// Ordinary uprobes exercise the running kernel's instruction-decoder callers.
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
extern char __executable_start[];
__attribute__((noinline)) unsigned long observed_function(unsigned long value)
{
 asm volatile("nop":::"memory");
 return value*3+7;
}
int main(void)
{
 unsigned type=0;
 FILE *source=fopen("/sys/bus/event_source/devices/uprobe/type","r");
 if(!source||fscanf(source,"%u",&type)!=1||fclose(source)){perror("uprobe PMU");return 1;}
 int evidence=open("/output/uprobe-events.csv",O_CREAT|O_WRONLY|O_APPEND,0600);
 if(evidence<0){perror("uprobe evidence");return 2;}
 uint64_t offset=(uintptr_t)observed_function-(uintptr_t)__executable_start;
 uint64_t total=0;
 for(unsigned i=0;i<16;++i){
  struct perf_event_attr attr={0};
  attr.type=type;attr.size=sizeof(attr);attr.config1=(uintptr_t)"/proc/self/exe";
  attr.config2=offset;attr.sample_period=1;attr.disabled=1;
  int fd=syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);
  if(fd<0){perror("uprobe perf_event_open");return 3;}
  if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0)){perror("uprobe enable");return 4;}
  if(observed_function(i)!=(unsigned long)i*3+7)return 5;
  if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0)){perror("uprobe disable");return 6;}
  uint64_t count=0;
  if(read(fd,&count,sizeof(count))!=sizeof(count)||count!=1){fprintf(stderr,"uprobe count %llu\n",(unsigned long long)count);return 7;}
  total+=count;
  if(close(fd)){perror("uprobe close");return 8;}
 }
 if(total!=16||dprintf(evidence,"16,%llu\n",(unsigned long long)total)<0||close(evidence))return 9;
 puts("uprobes: 16 registrations, results and event counts checked");
 return 0;
}
