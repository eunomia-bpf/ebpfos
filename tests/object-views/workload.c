// SPDX-License-Identifier: GPL-2.0-only
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "commands.h"
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 long expected=strtol(argv[1],0,10);int fd=open("/dev/rt_object",O_RDONLY),errors=fd<0;
 if(fd<0)return 3;
 char ready[80],peer[80];snprintf(ready,sizeof(ready),"/output/%s.ready",argv[2]);
 int signal=open(ready,O_CREAT|O_WRONLY,0600);if(signal<0)return 4;close(signal);
 if(expected){snprintf(peer,sizeof(peer),"/output/%s.ready",expected==7?"nine":"seven");
  unsigned int n=0;while(access(peer,F_OK)&&n++<10000)usleep(1000);if(access(peer,F_OK))return 5;}
 unsigned long calls=0;for(;calls<65536;calls++){
  if(lseek(fd,0,SEEK_SET)!=expected)++errors;
  if(fsync(fd)!=expected)++errors;
 }
 long worker=ioctl(fd,RT_OBJECT_WORK,0),fresh=ioctl(fd,RT_OBJECT_FRESH,0);
 errors+=worker!=expected;errors+=fresh!=0;close(fd);
 printf("version,calls,worker_existing,worker_new_global,errors\n%ld,%lu,%ld,%ld,%d\n",expected,calls*2,worker,fresh,errors);
 return !!errors;
}
