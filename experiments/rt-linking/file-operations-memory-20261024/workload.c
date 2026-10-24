/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include "control.h"
#define FILES 256
static int control;
static unsigned errors;
static void wait_for(const char *phase)
{
 char path[128];snprintf(path,sizeof(path),"/tmp/memory-%s-go",phase);
 while(access(path,F_OK)){struct timespec pause={0,1000000};nanosleep(&pause,NULL);}
}
static void ready(const char *phase,long version)
{
 char path[128];snprintf(path,sizeof(path),"/tmp/memory-%s-%ld",phase,version);
 int fd=open(path,O_CREAT|O_WRONLY,0600);if(fd<0)exit(90);close(fd);
}
static void probe(const char *phase,unsigned index,int descriptor,long version)
{
 struct memory_probe r={.descriptor=descriptor};
 if(ioctl(control,MEMORY_PROBE,&r)){perror("memory probe");exit(91);}
 if(descriptor>=0)errors+=!r.table||!r.view||!r.table_bytes||!r.view_bytes||r.members!=2;
 printf("%s,%u,%ld,%d,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",phase,index,version,getpid(),getpgrp(),(unsigned long long)r.table,(unsigned long long)r.view,(unsigned long long)r.table_bytes,(unsigned long long)r.view_bytes,(unsigned long long)r.generation,(unsigned long long)r.members,(unsigned long long)r.live_tables,(unsigned long long)r.live_bytes,(unsigned long long)r.allocations,(unsigned long long)r.frees,errors);
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 long version=strtol(argv[1],NULL,0);int files[FILES];
 setvbuf(stdout,NULL,_IOLBF,0);alarm(90);
 control=open("/dev/file-view-memory",O_RDWR);if(control<0)return 3;
 for(unsigned i=0;i<FILES;++i){files[i]=open("/dev/zero",O_RDONLY);if(files[i]<0)return 4;errors+=lseek(files[i],i,SEEK_SET)!=version;}
 const char *ack=getenv("RT_WORKLOAD_READY_FD");if(!ack)return 5;
 int64_t pid=getpid();if(write(atoi(ack),&pid,sizeof(pid))!=sizeof(pid))return 6;
 puts("phase,index,version,pid,pgrp,table,view,table_bytes,view_bytes,generation,members,live_tables,live_bytes,allocations,frees,errors");
 wait_for("full");for(unsigned i=0;i<FILES;++i)probe("full",i,files[i],version);ready("full-done",version);
 wait_for("half-close");for(unsigned i=FILES/2;i<FILES;++i)close(files[i]);ready("half-ready",version);
 wait_for("half");for(unsigned i=0;i<FILES/2;++i)probe("half",i,files[i],version);ready("half-done",version);
 wait_for("one-close");for(unsigned i=1;i<FILES/2;++i)close(files[i]);ready("one-ready",version);
 wait_for("one");errors+=lseek(files[0],123,SEEK_SET)!=version;probe("one",0,files[0],version);ready("one-done",version);
 wait_for("none-close");close(files[0]);if(ioctl(control,MEMORY_CLEAR,0))return 7;ready("none-ready",version);
 wait_for("none");probe("none",0,-1,version);ready("none-done",version);
 close(control);return errors?8:0;
}
