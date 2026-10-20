// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sched.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
static int online(int value)
{
 const char*path="/sys/devices/system/cpu/cpu3/online";
 int fd=open(path,O_WRONLY|O_CLOEXEC);char c='0'+value;
 if(fd<0||write(fd,&c,1)!=1||close(fd))return -1;
 fd=open(path,O_RDONLY|O_CLOEXEC);c=0;if(fd<0||read(fd,&c,1)!=1||close(fd))return -1;
 return c=='0'+value?0:-1;
}
int main(void)
{
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(0,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 10;
 puts("case,worker_cpu,unlinked_files,offline,online,child_status");
 for(unsigned round=0;round<16;round++){
  int descriptors[2];if(pipe(descriptors))return 11;pid_t child=fork();if(child<0)return 12;
  if(!child){
   close(descriptors[0]);CPU_ZERO(&mask);CPU_SET(3,&mask);if(sched_setaffinity(0,sizeof(mask),&mask)||sched_getcpu()!=3)_exit(13);
   for(unsigned i=0;i<128;i++){
    char name[96];snprintf(name,sizeof(name),"/rt-hotplug-%u-%u",round,i);
    int fd=open(name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);uint64_t data=1000*round+i,actual=0;
    if(fd<0||write(fd,&data,8)!=8||unlink(name)||pread(fd,&actual,8,0)!=8||actual!=data||close(fd))_exit(14);
   }
   char ready='r';if(write(descriptors[1],&ready,1)!=1||close(descriptors[1]))_exit(15);_exit(0);
  }
  close(descriptors[1]);char ready=0;if(read(descriptors[0],&ready,1)!=1||ready!='r'||close(descriptors[0]))return 16;
  int status=-1;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 17;
  if(online(0)){perror("offline cpu3");return 18;}if(online(1)){perror("online cpu3");return 19;}
  printf("%u,3,128,1,1,0\n",round);
 }
 return 0;
}
