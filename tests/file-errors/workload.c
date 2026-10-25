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
#ifndef __user
#define __user
#endif
#include <linux/capability.h>
#include "runtime/link/include/object_selection.h"
#include "runtime/link/include/view_channel.h"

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
   if(request.operation==1||request.operation==4){
    int producer=syscall(SYS_pidfd_open,request.producer,0),incoming=-1;if(producer<0)return 36;
    struct pollfd wait={.fd=requests,.events=POLLIN};if(poll(&wait,1,5000)<=0)return 36;
    int error=rt_view_receive(requests,producer,&incoming);close(producer);if(error)return 36;
    if(held>=0)close(held);held=incoming;
   }
   if(request.operation==1||request.operation==2){
    if(held<0)return 37;uint64_t begin=now();errno=0;reply.result=write(held,"x",1);reply.error=errno;
    fprintf(probes,"%s,%s,%ld,%d,%llu,%llu\n",request.tag,request.operation==1?"before":"after",reply.result,reply.error,(unsigned long long)begin,(unsigned long long)now());fflush(probes);
   }else if(request.operation==3)stop=1;else if(request.operation!=4)return 38;
   if(rt_view_write(replies,&reply,sizeof(reply)))return 39;
  }else if(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR)return 40;
  if(!stop&&application("dd","peer",0,0))return 41;
 }
 if(held>=0)close(held);close(requests);close(replies);fclose(probes);return stop?0:42;
}

static int handled_application(const char *app,const char *tag)
{
 int file=open("/dev/null",O_WRONLY),other=open("/dev/zero",O_WRONLY);
 if(file<0||other<0)return 50;
 int stop[2];if(pipe2(stop,O_CLOEXEC|O_NONBLOCK))return 56;
 pid_t opener=fork();if(opener<0)return 56;
 if(!opener){
  close(stop[1]);close(file);close(other);pin(0);unsigned long opens=0;char signal;
  while(read(stop[0],&signal,1)<0 && errno==EAGAIN){
   int a=open("/dev/null",O_WRONLY),b=open("/dev/zero",O_WRONLY);
   if(a<0||b<0)_exit(57);close(a);close(b);opens+=2;
  }
  int a=open("/dev/null",O_WRONLY),b=open("/dev/zero",O_WRONLY);
  errno=0;long x=write(a,"x",1);int xe=errno;errno=0;long y=write(b,"x",1);int ye=errno;
  char path[160];snprintf(path,sizeof(path),"/output/%s.opens.csv",tag);FILE *out=fopen(path,"w");if(!out)_exit(58);
  fprintf(out,"opens,null_result,null_errno,zero_result,zero_errno\n%lu,%ld,%d,%ld,%d\n",opens,x,xe,y,ye);fclose(out);
  close(a);close(b);_exit(!opens||x!=1||xe||y!=1||ye?59:0);
 }
 close(stop[0]);
 /* Keep both pre-existing tables for dd; gzip also races creation/removal
  * of the zero table against revocation. Neither opener writes before stop. */
 if(!strcmp(app,"gzip")){close(other);other=-1;}
 if(exchange(4,file,0,tag)||rt_object_view_select("/manager.o",-1))return 51;
 for(int attempt=0;attempt<2;++attempt){
  char path[160];snprintf(path,sizeof(path),"/output/%s.%s.stderr",tag,attempt?"retry":"fault");
  int errors=open(path,O_CREAT|O_TRUNC|O_WRONLY,0600);if(errors<0)return 52;
  uint64_t begin=now();pid_t child=fork();
  if(!child){
   if(dup2(file,STDOUT_FILENO)<0||dup2(errors,STDERR_FILENO)<0)_exit(126);
   close(file);close(other);close(errors);
   if(!strcmp(app,"dd"))execl("/bin/busybox","busybox","dd","if=/dev/zero","bs=4096","count=8192",NULL);
   else execl("/bin/busybox","busybox","gzip","-c","/input",NULL);
   _exit(127);
  }
  if(child<0)return 53;
  int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
  int code=waited==child&&WIFEXITED(status)?WEXITSTATUS(status):128;uint64_t end=now();close(errors);
  if(other<0){other=open("/dev/zero",O_WRONLY);if(other<0)return 50;}
  errno=0;long probe=write(file,"x",1);int error=errno;
  errno=0;long second=write(other,"x",1);int second_error=errno;
  printf("%s,%s,%d,%d,%llu,%llu,%ld,%d,%ld,%d\n",app,tag,attempt,code,(unsigned long long)begin,(unsigned long long)end,probe,error,second,second_error);fflush(stdout);
  if(code!=(attempt?0:1)||probe!=1||error||second!=1||second_error)return 54;
  if(!attempt){
   close(other);other=-1;
   if(write(stop[1],"x",1)!=1)return 56;close(stop[1]);
   int status;if(waitpid(opener,&status,0)!=opener||!WIFEXITED(status)||WEXITSTATUS(status))return 57;
   if(exchange(2,-1,0,tag))return 55;
  }
 }
 close(other);close(file);return 0;
}

int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"denied-load")){
  if(argc!=3)return 2;
  struct __user_cap_header_struct header={.version=_LINUX_CAPABILITY_VERSION_3};
  struct __user_cap_data_struct saved[2],limited[2];
  if(syscall(SYS_capget,&header,saved))return 60;memcpy(limited,saved,sizeof(saved));
  limited[CAP_SYS_BOOT/32].effective&=~(1U<<(CAP_SYS_BOOT%32));
  if(syscall(SYS_capset,&header,limited))return 61;
  char *log=calloc(1,1<<20);if(!log)return 62;
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=1<<20,.kernel_log_level=1);
  struct bpf_object *object=bpf_object__open_file(argv[2],&options);if(libbpf_get_error(object))return 63;
  int result=bpf_object__load(object);
  if(syscall(SYS_capset,&header,saved))return 64;
  FILE *out=fopen("/output/denied-verifier.log","w");if(!out)return 65;fputs(log,out);fclose(out);
  printf("load_errno,sys_boot_removed\n%d,1\n",result);fflush(stdout);
  int valid=result<0&&strstr(log,"CAP_SYS_BOOT");bpf_object__close(object);free(log);return valid?0:66;
 }
 if(!strcmp(argv[1],"handled")){
  if(argc!=4)return 2;pin(2);puts("app,tag,attempt,exit_status,begin_ns,end_ns,same_file_result,same_file_errno,other_file_result,other_file_errno");return handled_application(argv[2],argv[3]);
 }
 if(!strcmp(argv[1],"stop"))return exchange(3,-1,0,"stop")?3:0;
 if(!strcmp(argv[1],"unload")||!strcmp(argv[1],"pinned")){
  errno=0;int rc=syscall(SYS_delete_module,"rt_file_errors",O_NONBLOCK);int error=rc?-errno:0;
  printf("module_errno\n%d\n",error);return !strcmp(argv[1],"pinned")?error!=-EWOULDBLOCK:error!=0;
 }
 puts("app,tag,expected_errno,probe_result,probe_errno,exit_status,begin_ns,end_ns,requested_bytes,task_global");
 if(!strcmp(argv[1],"peer")){pin(1);return peer();}
 if(argc!=5)return 4;pin(2);return application(argv[1],argv[2],atoi(argv[3]),atoi(argv[4]));
}
