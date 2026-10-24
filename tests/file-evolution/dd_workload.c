// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t clock_ns(void)
{
 struct timespec t;
 if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(10);
 return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

int main(int argc,char **argv)
{
 if(argc<3)return 2;
 int fd=open("/dev/null",O_WRONLY);
 if(fd<0)return 3;
 if(!strcmp(argv[1],"trace")){
  int dense=argc>3&&!strcmp(argv[3],"write");
  char path[160];snprintf(path,sizeof(path),"/output/trace-%s.txt",argv[2]);
  if(dup2(fd,STDOUT_FILENO)<0)return 12;
  close(fd);
  char *command[]={"/ld-linux-x86-64.so.2","--library-path","/","/strace",
                   "-e",dense?"trace=write,writev":"trace=lseek","-o",path,"/ld-linux-x86-64.so.2","--library-path","/",
                   "/gnu-dd","if=/dev/zero","bs=64","count=16",dense?"conv=notrunc":"conv=sparse","status=none",NULL};
  execv(command[0],command);return 13;
 }
 if(!strcmp(argv[1],"write-witness")){
  int expected=atoi(argv[2]);unsigned errors=0,calls=128;char buffer[64]={0};
  for(unsigned n=0;n<calls;++n){
   errno=0;ssize_t result=write(fd,buffer,sizeof(buffer));
   errors+=expected?(result!=-1||errno!=expected):(result!=sizeof(buffer));
  }
  printf("phase,expected,calls,errors\nwitness,%d,%u,%u\n",expected,calls,errors);
  close(fd);return errors?4:0;
 }
 if(!strcmp(argv[1],"witness")){
  long expected=strtol(argv[2],NULL,10);unsigned errors=0,calls=0;
  long offsets[]={-1024,0,1,4096};
  for(unsigned repeat=0;repeat<32;++repeat)
   for(unsigned origin=0;origin<3;++origin)
    for(unsigned n=0;n<4;++n){++calls;errors+=lseek(fd,offsets[n],origin)!=expected;}
  printf("phase,expected,calls,errors\nwitness,%ld,%u,%u\n",expected,calls,errors);
  close(fd);return errors?4:0;
 }
 if(strcmp(argv[1],"bench")||(argc!=8&&argc!=9))return 2;
 const char *mode=argc==9?argv[8]:"sparse";
 int loop=!strcmp(mode,"loop"),dense=!strcmp(mode,"write");
 if(!loop&&!dense&&strcmp(mode,"sparse"))return 2;
 const char *tag=argv[2],*round=argv[3];
 unsigned jobs=strtoul(argv[4],NULL,10),first=strtoul(argv[5],NULL,10);
 if(!jobs||jobs>4)return 5;
 char block[80],count[80],gate[160];
 snprintf(block,sizeof(block),"bs=%s",argv[6]);snprintf(count,sizeof(count),"count=%s",argv[7]);
 snprintf(gate,sizeof(gate),"/output/go-%s",round);
 const char *ready=getenv("RT_WORKLOAD_READY_FD");
 if(!ready)return 6;
 int channel=atoi(ready);int64_t pid=getpid();
 if(write(channel,&pid,sizeof(pid))!=sizeof(pid))return 7;
 close(channel);
 unsigned attempt;
 for(attempt=0;attempt<30000&&access(gate,F_OK);++attempt)usleep(1000);
 if(attempt==30000)return 8;
 uint64_t begin=clock_ns(),user_us=0,system_us=0;pid_t children[4];
 for(unsigned n=0;n<jobs;++n){
  children[n]=fork();if(children[n]<0)return 9;
  if(!children[n]){
   cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(first+n,&cpus);
   if(sched_setaffinity(0,sizeof(cpus),&cpus))_exit(11);
   if(loop){
    char buffer[4096]={0};size_t bytes=strtoul(argv[6],NULL,10);
    unsigned long iterations=strtoul(argv[7],NULL,10);
    if(!bytes||bytes>sizeof(buffer))_exit(16);
    for(unsigned long i=0;i<iterations;++i)
     if(write(fd,buffer,bytes)!=(ssize_t)bytes)_exit(17);
    _exit(0);
   }
   if(dup2(fd,STDOUT_FILENO)<0)_exit(12);
   close(fd);
   char *command[]={"/ld-linux-x86-64.so.2","--library-path","/","/gnu-dd",
                    "if=/dev/zero",block,count,dense?"conv=notrunc":"conv=sparse","status=none",NULL};
   execv(command[0],command);_exit(13);
  }
 }
 unsigned errors=0;
 for(unsigned n=0;n<jobs;++n){
  int status=0;struct rusage usage;
  if(wait4(children[n],&status,0,&usage)!=children[n])return 14;
  errors+=!WIFEXITED(status)||WEXITSTATUS(status)!=0;
  user_us+=(uint64_t)usage.ru_utime.tv_sec*1000000+usage.ru_utime.tv_usec;
  system_us+=(uint64_t)usage.ru_stime.tv_sec*1000000+usage.ru_stime.tv_usec;
 }
 uint64_t end=clock_ns();close(fd);
 printf("phase,tag,round,jobs,block_bytes,blocks_per_job,begin_ns,end_ns,user_us,system_us,errors\n"
        "%s,%s,%s,%u,%s,%s,%llu,%llu,%llu,%llu,%u\n",loop?"syscall":"application",tag,round,jobs,argv[6],argv[7],
        (unsigned long long)begin,(unsigned long long)end,(unsigned long long)user_us,
        (unsigned long long)system_us,errors);
 return errors?15:0;
}
