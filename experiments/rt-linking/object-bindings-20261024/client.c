/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "control.h"

static int control;
static unsigned long errors;
static uint64_t stamp(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void byte(int fd,char value){if(write(fd,&value,1)!=1)exit(91);}
static void expect(int fd,char value){char got;if(read(fd,&got,1)!=1||got!=value)exit(92);}
static struct object_request call(unsigned cmd,struct object_request r)
{
 if(ioctl(control,cmd,&r)){perror("object control");exit(93);}
 return r;
}
static void select_view(int fd){call(OV_SELECT,(struct object_request){.descriptor=(uint64_t)(int64_t)fd});}
static int create_view(unsigned version)
{
 struct object_request r=call(OV_CREATE,(struct object_request){.version=version,.generation=version+1});
 printf("allocation,0,%u,%d,%d,0,0,0,0,%llu,%llu,%llu,%llu,0\n",version,getpid(),getpgrp(),(unsigned long long)r.view_bytes,(unsigned long long)r.operations_bytes,(unsigned long long)r.native_id,(unsigned long long)r.target_id);
 return r.descriptor;
}
static int open_zero(void){int fd=open("/dev/zero",O_RDONLY);if(fd<0){perror("open zero");exit(94);}return fd;}
static void read_vector(const char *phase,unsigned block,unsigned version,int fd,unsigned expected,unsigned iterations)
{
 char buffer[4096];struct iovec vector={buffer,sizeof(buffer)};
 unsigned long sum=0,bad=0;uint64_t begin=stamp();
 for(unsigned i=0;i<iterations;++i){
  memset(buffer,0xa5,sizeof(buffer));ssize_t n=readv(fd,&vector,1);
  if(n!=(ssize_t)expected)bad++;
  else {for(unsigned j=0;j<expected;++j)if(buffer[j]){bad++;break;}sum+=n;}
 }
 uint64_t end=stamp();errors+=bad;
 printf("%s,%u,%u,%d,%d,%llu,%llu,%u,%lu,0,0,0,0,%lu\n",phase,block,version,getpid(),getpgrp(),(unsigned long long)begin,(unsigned long long)end,iterations,sum,bad);
}
static void read_plain(const char *phase,unsigned version,int fd,unsigned char expected)
{
 unsigned char buffer[32];memset(buffer,0xa5,sizeof(buffer));
 ssize_t n=read(fd,buffer,sizeof(buffer));unsigned long bad=n!=sizeof(buffer);
 for(unsigned i=0;i<sizeof(buffer);++i)bad+=buffer[i]!=expected;
 errors+=bad;printf("%s,0,%u,%d,%d,0,0,1,%zd,0,0,%u,0,%lu\n",phase,version,getpid(),getpgrp(),n,buffer[0],bad);
}
static void worker(unsigned version,int fd,unsigned expected)
{
 struct object_request r=call(OV_ASYNC,(struct object_request){.descriptor=fd});
 unsigned bad=r.bytes!=expected||r.has_mm||r.result;errors+=bad;
 printf("worker,0,%u,%d,%d,0,0,1,%llu,0,0,%llu,0,%u\n",version,getpid(),getpgrp(),(unsigned long long)r.bytes,(unsigned long long)r.has_mm,bad);
}
static void group(unsigned version,int ready,int go)
{
 errors=0;if(setpgid(0,0))exit(95);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(version+1,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))exit(96);
 int view=create_view(version);select_view(view);int file=open_zero();
 close(view); // Selection and the opened object each hold their own reference.
 read_plain("before-fix",version,file,0);
 byte(ready,'R');expect(go,'G');
 for(unsigned block=0;block<16;++block)read_vector("co-running",block,version,file,version?1024:512,1000);
 byte(ready,'D');expect(go,'F');
 read_plain("after-fix",version,file,0x5a);
 read_vector("own-version-after-global-fix",0,version,file,version?1024:512,16);
 select_view(-1);worker(version,file,version?1024:512);
 int other=create_view(1-version);select_view(other);close(other);
 int fresh=open_zero();
 read_vector("old-object-after-select",0,version,file,version?1024:512,16);
 read_vector("new-object-after-select",0,1-version,fresh,version?512:1024,16);
 select_view(-1);close(fresh);
 pid_t child=fork();if(child<0)exit(97);
 if(!child){read_vector("inherited-object-global-task",0,version,file,version?1024:512,16);close(file);_exit(errors?1:0);}
 int status;if(waitpid(child,&status,0)!=child||status)errors++;
 close(file);_exit(errors?1:0);
}
int main(void)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 control=open("/dev/object-view-test",O_RDWR|O_CLOEXEC);if(control<0)return 2;
 puts("phase,block,version,pid,pgrp,begin_ns,end_ns,iterations,bytes,view_bytes,operations_bytes,native_id,target_id,errors");
 int ready[2],go[2][2],status;if(pipe(ready)||pipe(go[0])||pipe(go[1]))return 3;
 alarm(120);
 struct object_request global=call(OV_GLOBAL_OPEN,(struct object_request){});
 pid_t children[2];
 for(unsigned v=0;v<2;++v){children[v]=fork();if(children[v]<0)return 4;if(!children[v]){close(ready[0]);close(go[v][1]);group(v,ready[1],go[v][0]);}}
 close(ready[1]);close(go[0][0]);close(go[1][0]);expect(ready[0],'R');expect(ready[0],'R');byte(go[0][1],'G');byte(go[1][1],'G');
 expect(ready[0],'D');expect(ready[0],'D');
 uint64_t begin=stamp();call(OV_GLOBAL_SWITCH,(struct object_request){.descriptor=global.descriptor,.version=0,.generation=2});uint64_t end=stamp();
 printf("global-switch,0,2,%d,%d,%llu,%llu,0,0,0,0,0,0,0\n",getpid(),getpgrp(),(unsigned long long)begin,(unsigned long long)end);
 int unbound=open_zero();read_plain("unbound-after-fix",0,unbound,0x5a);close(unbound);
 byte(go[0][1],'F');byte(go[1][1],'F');
 for(unsigned v=0;v<2;++v)if(waitpid(children[v],&status,0)!=children[v]||status)errors++;
 call(OV_GLOBAL_SWITCH,(struct object_request){.descriptor=global.descriptor,.version=2,.generation=0});close(global.descriptor);
 unbound=open_zero();read_plain("restored-global",0,unbound,0);close(unbound);
 struct object_request stats=call(OV_STATS,(struct object_request){});
 printf("final-counts,0,0,%d,%d,0,0,%llu,%llu,0,0,0,0,%lu\n",getpid(),getpgrp(),(unsigned long long)stats.calls[0],(unsigned long long)stats.calls[1],errors);
 return errors?5:0;
}
