// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <poll.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "runtime/include/object_selection.h"
#include "runtime/include/view_channel.h"

struct request { int operation,error,producer;char tag[80]; };
struct reply { long result;int error; };
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void pin(unsigned cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);if(sched_setaffinity(0,sizeof(set),&set))exit(20);}

static int exchange(int operation,int file,int error,const char *tag)
{
 int requests=open("/output/file-requests",O_WRONLY|O_CLOEXEC),replies=open("/output/file-replies",O_RDONLY|O_CLOEXEC);
 if(requests<0||replies<0)return -1;
 struct request request={.operation=operation,.error=error,.producer=getpid()};snprintf(request.tag,sizeof(request.tag),"%s",tag);
 if(rt_view_write(requests,&request,sizeof(request))||(file>=0&&rt_view_send(requests,file)))return -3;
 struct reply reply;ssize_t got;do{got=read(replies,&reply,sizeof(reply));}while(got<0&&errno==EINTR);
 close(requests);close(replies);if(got!=sizeof(reply))return -4;
 return reply.error!=error||reply.result!=(error?-1:1)?-5:0;
}

static int application(const char *app,const char *tag,int expected,int held)
{
 int file=open("/dev/null",O_WRONLY);if(file<0)return 21;
 if(held==1&&exchange(1,file,expected,tag))return 22;
 if(held==2&&exchange(2,-1,0,tag))return 23;
 if(rt_object_view_select("/manager.o",-1))return 24;
 errno=0;long probe=write(file,"x",1);int probe_error=errno;
 if(probe!=(expected?-1:1)||probe_error!=expected)return 25;
 char path[160];snprintf(path,sizeof(path),"/output/%s.stderr",tag);
 int errors=open(path,O_CREAT|O_TRUNC|O_WRONLY,0600);if(errors<0)return 26;
 uint64_t begin=now();pid_t child=fork();
 if(!child){
  if(dup2(file,STDOUT_FILENO)<0||dup2(errors,STDERR_FILENO)<0)_exit(126);
  close(file);close(errors);
  if(!strcmp(app,"dd"))execl("/bin/busybox","busybox","dd","if=/dev/zero","bs=4096","count=8192",NULL);
  else execl("/bin/busybox","busybox","gzip","-c","/input",NULL);
  _exit(127);
 }
 if(child<0)return 27;
 int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
 uint64_t end=now();close(file);close(errors);
 int code=waited==child&&WIFEXITED(status)?WEXITSTATUS(status):128;
 printf("%s,%s,%d,%ld,%d,%d,%llu,%llu,33554432,1\n",app,tag,expected,probe,probe_error,code,(unsigned long long)begin,(unsigned long long)end);fflush(stdout);
 return code;
}

static int peer(void)
{
 if(mkfifo("/output/file-requests",0600)||mkfifo("/output/file-replies",0600))return 30;
 int requests=open("/output/file-requests",O_RDWR|O_NONBLOCK|O_CLOEXEC),replies=open("/output/file-replies",O_RDWR|O_CLOEXEC);
 if(requests<0||replies<0)return 30;
 int held=-1,stop=0;FILE *probes=fopen("/output/held-probes.csv","w");if(!probes)return 31;
 fputs("tag,phase,result,errno,begin_ns,end_ns\n",probes);fflush(probes);
 if(application("dd","peer",0,0))return 32;
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 33;int channel=atoi(ready);int64_t pid=getpid();if(write(channel,&pid,sizeof(pid))!=sizeof(pid))return 34;close(channel);
 uint64_t deadline=now()+60000000000ULL;
 while(!stop&&now()<deadline){
  struct request request={0};ssize_t got=read(requests,&request,sizeof(request));
  if(got>0){
   if(got!=sizeof(request))return 35;
   struct reply reply={.result=1,.error=0};
   if(request.operation==1){
    int producer=syscall(SYS_pidfd_open,request.producer,0),incoming=-1;if(producer<0)return 36;
    struct pollfd wait={.fd=requests,.events=POLLIN};if(poll(&wait,1,5000)<=0)return 36;
    int error=rt_view_receive(requests,producer,&incoming);close(producer);if(error)return 36;
    if(held>=0)close(held);held=incoming;
   }
   if(request.operation==1||request.operation==2){
    if(held<0)return 37;uint64_t begin=now();errno=0;reply.result=write(held,"x",1);reply.error=errno;
    fprintf(probes,"%s,%s,%ld,%d,%llu,%llu\n",request.tag,request.operation==1?"before":"after",reply.result,reply.error,(unsigned long long)begin,(unsigned long long)now());fflush(probes);
   }else if(request.operation==3)stop=1;else return 38;
   if(rt_view_write(replies,&reply,sizeof(reply)))return 39;
  }else if(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR)return 40;
  if(!stop&&application("dd","peer",0,0))return 41;
 }
 if(held>=0)close(held);close(requests);close(replies);fclose(probes);return stop?0:42;
}

int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"stop"))return exchange(3,-1,0,"stop")?3:0;
 if(!strcmp(argv[1],"unload")||!strcmp(argv[1],"pinned")){
  errno=0;int rc=syscall(SYS_delete_module,"rt_file_errors",O_NONBLOCK);int error=rc?-errno:0;
  printf("module_errno\n%d\n",error);return !strcmp(argv[1],"pinned")?error!=-EWOULDBLOCK:error!=0;
 }
 puts("app,tag,expected_errno,probe_result,probe_errno,exit_status,begin_ns,end_ns,requested_bytes,task_global");
 if(!strcmp(argv[1],"peer")){pin(1);return peer();}
 if(argc!=5)return 4;pin(2);return application(argv[1],argv[2],atoi(argv[3]),atoi(argv[4]));
}
