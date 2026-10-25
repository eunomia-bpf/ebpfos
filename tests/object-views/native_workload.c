// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "runtime/link/include/object_selection.h"
#ifndef RT_OBJECT_MANAGER_PATH
#define RT_OBJECT_MANAGER_PATH "/manager.o"
#endif
#ifndef RT_OBJECT_PATH
#define RT_OBJECT_PATH "/dev/zero"
#endif
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"unrelated")){
  char buffer[64];int fd=open("/proc/version",O_RDONLY);if(fd<0)return 16;
  long seek=lseek(fd,0,SEEK_SET),bytes=read(fd,buffer,sizeof(buffer));close(fd);
  fd=open(RT_OBJECT_PATH,O_PATH);if(fd<0)return 17;
  errno=0;long result=lseek(fd,0,SEEK_SET);int error=errno;close(fd);
  printf("regular_seek,regular_read,path_seek,path_errno\n%ld,%ld,%ld,%d\n",seek,bytes,result,error);
  return seek!=0||bytes<=0||result!=-1||error!=EBADF;
 }
 if(!strcmp(argv[1],"release")){
  int fd=open("/output/release-native",O_CREAT|O_WRONLY,0600);if(fd<0)return 3;close(fd);return 0;
 }
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int pinned=!strcmp(argv[1],"pinned");
  for(unsigned attempt=0;attempt<5000;++attempt){
   errno=0;int rc=syscall(SYS_delete_module,"rt_file_versions",O_NONBLOCK);int error=rc?-errno:0;
   if(pinned||!error){printf("module_error,attempts\n%d,%u\n",error,attempt+1);return pinned?error!=-EWOULDBLOCK:0;}
   if(error!=-EWOULDBLOCK)return 4;usleep(1000);
  }return 5;
 }
 if(!strcmp(argv[1],"open-cost")){
  if(argc!=4)return 13;
  unsigned calls=strtoul(argv[2],NULL,10),opens=strtoul(argv[3],NULL,10);
  if(!calls||calls>4096||!opens||opens>4096)return 14;
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 8;
  puts("sample,opens,calls_per_open,begin_ns,end_ns,errors");
  // Keep the process selection through all opens. Each resulting file
  // resolves operations once; lseek performs ordinary object dispatch.
  for(unsigned sample=0;sample<11;++sample){
   unsigned errors=0;uint64_t begin=now();
   for(unsigned object=0;object<opens;++object){
    int fd=open(RT_OBJECT_PATH,O_RDONLY);if(fd<0)return 15;
    for(unsigned i=0;i<calls;++i)errors+=lseek(fd,0,SEEK_SET)!=0;
    errors+=close(fd)!=0;
   }
   uint64_t end=now();printf("%u,%u,%u,%llu,%llu,%u\n",sample,opens,calls,(unsigned long long)begin,(unsigned long long)end,errors);
   if(errors)return 11;
  }
  return rt_object_view_select(RT_OBJECT_MANAGER_PATH,-1)?7:0;
 }
 int hold=!strcmp(argv[1],"hold")||!strcmp(argv[1],"hold-nine");
 int offsets=argc>2&&!strcmp(argv[2],"offsets");long expected=hold?(!strcmp(argv[1],"hold-nine")?9:7):strtol(argv[1],NULL,10);
 int fd=open(RT_OBJECT_PATH,O_RDONLY);if(fd<0)return 6;
 if(rt_object_view_select(RT_OBJECT_MANAGER_PATH,-1))return 7;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(hold?(expected==7?2:1):offsets?3:1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 8;
 if(hold){const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 9;int channel=atoi(ready);int64_t pid=getpid();if(write(channel,&pid,sizeof(pid))!=sizeof(pid))return 10;close(channel);}
 if(offsets&&hold){unsigned attempt;for(attempt=0;attempt<30000&&access("/output/run-native",F_OK);++attempt)usleep(1000);if(attempt==30000)return 18;}
 puts(offsets?"version,sample,calls,begin_ns,end_ns,errors,zero_offsets,777_offsets,888_offsets":"version,sample,calls,begin_ns,end_ns,errors");
 unsigned samples=hold?80:21,calls=100000;
 for(unsigned sample=0;sample<samples;++sample){
  unsigned errors=0,used[3]={0};const long positions[3]={0,777,888};uint64_t begin=now();
  if(offsets){for(unsigned i=0;i<calls;++i){unsigned index=i%3;++used[index];errors+=lseek(fd,positions[index],SEEK_SET)!=expected;}}
  else for(unsigned i=0;i<calls;++i)errors+=lseek(fd,0,SEEK_SET)!=expected;
  uint64_t end=now();printf("%ld,%u,%u,%llu,%llu,%u",expected,sample,calls,(unsigned long long)begin,(unsigned long long)end,errors);
  if(offsets)printf(",%u,%u,%u",used[0],used[1],used[2]);putchar('\n');
  if(errors)return 11;
 }
 fflush(stdout);
 if(hold){unsigned attempt;for(attempt=0;attempt<30000&&access("/output/release-native",F_OK);++attempt)usleep(1000);if(attempt==30000)return 12;}
 uint64_t begin=now();long final=lseek(fd,0,SEEK_SET);uint64_t end=now();close(fd);
 if(offsets)printf("%ld,%u,1,%llu,%llu,%u,1,0,0\n",expected,samples,(unsigned long long)begin,(unsigned long long)end,(unsigned)(final!=expected));
 return final!=expected;
}
