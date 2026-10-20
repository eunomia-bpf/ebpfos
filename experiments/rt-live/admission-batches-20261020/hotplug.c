// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static int online(int value)
{
 const char *path="/sys/devices/system/cpu/cpu1/online";
 int fd=open(path,O_WRONLY|O_CLOEXEC);if(fd<0)return 1;
 char text[2]={(char)('0'+value),'\n'};int bad=write(fd,text,2)!=2;bad|=close(fd)!=0;
 fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 1;
 char observed=0;bad|=read(fd,&observed,1)!=1||observed!=text[0];bad|=close(fd)!=0;return bad;
}
static int timer(void)
{
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1,&cpus);
 if(sched_setaffinity(0,sizeof(cpus),&cpus)||sched_getcpu()!=1)return 1;
 struct timespec request={.tv_nsec=1000000},before,after;
 if(clock_gettime(CLOCK_MONOTONIC,&before))return 2;
 while(nanosleep(&request,&request)){if(errno!=EINTR)return 3;}
 if(clock_gettime(CLOCK_MONOTONIC,&after))return 4;
 int64_t elapsed=(int64_t)(after.tv_sec-before.tv_sec)*1000000000+after.tv_nsec-before.tv_nsec;
 return elapsed<1000000;

}
int main(void)
{
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);
 if(sched_setaffinity(0,sizeof(cpus),&cpus))return 10;
 puts("cycle,cpu_online,sleeps,errors");
 for(unsigned cycle=0;cycle<8;cycle++){
  if(online(0)||online(1)){perror("cpu online");return 11;}
  pid_t child=fork();if(child<0)return 12;if(!child)_exit(timer());
  int status=0;if(waitpid(child,&status,0)!=child||status)return 13;
  printf("%u,1,1,0\n",cycle);
 }
 return 0;
}
