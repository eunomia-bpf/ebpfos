// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "runtime/link/include/object_selection.h"
#include "runtime/link/include/view_channel.h"

struct request {int stop,error;char phase[32];int mixed,skip_write;unsigned calls;long seek;};
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int measure(int file,int selected,const struct request *request)
{
 unsigned errors=0,calls=request->mixed?request->calls:100000;long seek=0,written=0;int error=0;uint64_t begin=now();
 long expected_seek=request->mixed?request->seek:selected?7:0;
 for(unsigned i=0;i<calls;++i){
  errno=0;seek=lseek(file,0,SEEK_SET);errors+=seek!=expected_seek||errno;
  if(request->skip_write)continue;
  errno=0;written=write(file,"x",1);error=errno;
  errors+=written!=(request->error?-1:1)||error!=request->error;
 }
 long after=seek;if(request->mixed){errno=0;after=lseek(file,0,SEEK_SET);errors+=after!=(request->error==ELOOP?0:expected_seek)||errno;}
 printf("%s,%d,%d,%d,%u,%ld,%ld,%d,%u,%llu,%llu,%ld,%u,%u\n",request->phase,selected,getpid(),file,calls,seek,written,error,errors,(unsigned long long)begin,(unsigned long long)now(),after,calls+!!request->mixed,request->skip_write?0:calls);fflush(stdout);
 return errors?1:0;
}
static int channels(const char *tag,int create,int *input,int *output)
{
 char commands[96],replies[96];snprintf(commands,sizeof(commands),"/tmp/rt-file-%s-commands",tag);snprintf(replies,sizeof(replies),"/tmp/rt-file-%s-replies",tag);
 if(create&&(mkfifo(commands,0600)||mkfifo(replies,0600)))return 3;
 *input=open(commands,O_RDWR|O_CLOEXEC);*output=open(replies,O_RDWR|O_CLOEXEC);return *input<0||*output<0?4:0;
}
static int wait_reply(int fd)
{
 struct pollfd wait={.fd=fd,.events=POLLIN};if(poll(&wait,1,30000)!=1)return 17;
 int result;return rt_view_read(fd,&result,sizeof(result))||result?11:0;
}
static int process_worker(int input,int output)
{
 int file=open("/dev/null",O_RDWR),result=file<0?5:rt_object_view_select("/manager.o",-1);
 if(rt_view_write(output,&result,sizeof(result))||result)return 5;
 for(;;){
  struct pollfd wait={.fd=input,.events=POLLIN};struct request request;
  if(poll(&wait,1,30000)!=1||rt_view_read(input,&request,sizeof(request)))return 7;
  result=request.stop?close(file):measure(file,1,&request);
  if(rt_view_write(output,&result,sizeof(result)))return 8;
  if(request.stop||result)return result?9:0;
 }
}
static int hold_processes(unsigned count)
{
 enum {maximum=64};int commands[maximum][2],replies[maximum][2],input=-1,output=-1,result=1;
 pid_t children[maximum]={0};
 for(unsigned i=0;i<count;++i)for(unsigned j=0;j<2;++j)commands[i][j]=replies[i][j]=-1;
 if(mkfifo("/output/file-commands",0600)||mkfifo("/output/file-replies",0600))return 3;
 input=open("/output/file-commands",O_RDWR|O_CLOEXEC);output=open("/output/file-replies",O_RDWR|O_CLOEXEC);
 if(input<0||output<0)goto out;
 for(unsigned i=0;i<count;++i)if(pipe2(commands[i],O_CLOEXEC)||pipe2(replies[i],O_CLOEXEC))goto out;
 for(unsigned i=0;i<count;++i){
  children[i]=fork();if(children[i]<0)goto out;
  if(!children[i]){
   close(input);close(output);
   const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready)close(atoi(ready));
   for(unsigned j=0;j<count;++j){
    close(commands[j][1]);close(replies[j][0]);
    if(j!=i){close(commands[j][0]);close(replies[j][1]);}
   }
   int status=process_worker(commands[i][0],replies[i][1]);close(commands[i][0]);close(replies[i][1]);_exit(status);
  }
 }
 for(unsigned i=0;i<count;++i){close(commands[i][0]);commands[i][0]=-1;close(replies[i][1]);replies[i][1]=-1;}
 // Each child opens its own file while selected, then clears selection.
 // Report readiness only after every file owns its version independently.
 for(unsigned i=0;i<count;++i)if(wait_reply(replies[i][0]))goto out;
 if(rt_object_view_select("/manager.o",-1))goto out;
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)goto out;
 int fd=atoi(ready);int64_t pid=getpid();if(rt_view_write(fd,&pid,sizeof(pid)))goto out;close(fd);
 for(;;){
  struct pollfd wait={.fd=input,.events=POLLIN};struct request request;
  if(poll(&wait,1,30000)!=1||rt_view_read(input,&request,sizeof(request)))goto out;
  for(unsigned i=0;i<count;++i)if(rt_view_write(commands[i][1],&request,sizeof(request)))goto out;
  for(unsigned i=0;i<count;++i)if(wait_reply(replies[i][0]))goto out;
  result=0;
  if(request.stop){
   for(unsigned i=0;i<count;++i){
    int status;pid_t reaped;do{reaped=waitpid(children[i],&status,0);}while(reaped<0&&errno==EINTR);
    if(reaped!=children[i]||!WIFEXITED(status)||WEXITSTATUS(status))result=1;
    children[i]=0;
   }
  }
  if(rt_view_write(output,&result,sizeof(result))){result=1;goto out;}
  if(request.stop)break;
  result=1;
 }
out:
 for(unsigned i=0;i<count;++i)if(children[i]>0)kill(children[i],SIGTERM);
 for(unsigned i=0;i<count;++i){
  if(children[i]>0)while(waitpid(children[i],NULL,0)<0&&errno==EINTR){}
  for(unsigned j=0;j<2;++j){if(commands[i][j]>=0)close(commands[i][j]);if(replies[i][j]>=0)close(replies[i][j]);}
 }
 if(input>=0)close(input);if(output>=0)close(output);return result;
}
static int mixed(int argc,char **argv)
{
 int hold=!strcmp(argv[1],"hold-verified");
 if(hold){
  if(argc!=3)return 2;int input,output;if(channels(argv[2],1,&input,&output))return 4;
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(!strcmp(argv[2],"fault")?1:2,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 18;
  int file=open("/dev/null",O_RDWR);if(file<0||rt_object_view_select("/manager.o",-1))return 5;
  const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 6;int fd=atoi(ready);int64_t pid=getpid();if(write(fd,&pid,sizeof(pid))!=sizeof(pid))return 6;close(fd);
  for(;;){struct pollfd wait={.fd=input,.events=POLLIN};if(poll(&wait,1,30000)!=1)return 14;
   struct request request;if(rt_view_read(input,&request,sizeof(request)))return 7;
   int result=request.stop?0:measure(file,1,&request);if(rt_view_write(output,&result,sizeof(result)))return 8;
   if(request.stop){close(file);break;}if(result)return 9;
  }close(input);close(output);return 0;
 }
 if(!strcmp(argv[1],"stop-verified")){
  if(argc!=3)return 2;int input,output;if(channels(argv[2],0,&input,&output))return 4;
  struct request request={.stop=1};if(rt_view_write(input,&request,sizeof(request)))return 10;
  int result=wait_reply(output);close(input);close(output);return result;
 }
 if(!strcmp(argv[1],"single-phase")){
  if(argc!=7)return 2;char *end;errno=0;unsigned long calls=strtoul(argv[6],&end,10);
  if(errno||*end||!calls||calls>1000000)return 2;
  int mode=atoi(argv[5]);if(mode<0||mode>2||(mode==1&&calls!=1))return 2;
  struct request request={.mixed=1,.skip_write=mode==0,.calls=calls,.seek=strtol(argv[4],NULL,10),.error=mode==1?ELOOP:0};
  snprintf(request.phase,sizeof(request.phase),"%s",argv[3]);int input,output;
  if(channels(argv[2],0,&input,&output)||rt_view_write(input,&request,sizeof(request)))return 10;
  int result=wait_reply(output);close(input);close(output);return result;
 }
 if(argc!=5)return 2;long seek=strtol(argv[3],NULL,10);int mode=atoi(argv[4]);
 struct request requests[2]={{.mixed=1,.skip_write=mode==0,.calls=mode<2?1:100000,.seek=seek,.error=mode==1?40:0},
                            {.mixed=1,.calls=mode==1?3000000:100000,.seek=seek,.error=5}};
 int input[2],output[2];const char *tags[2]={"fault","peer"};
 for(unsigned i=0;i<2;++i){snprintf(requests[i].phase,sizeof(requests[i].phase),"%s",argv[2]);if(channels(tags[i],0,&input[i],&output[i])||rt_view_write(input[i],&requests[i],sizeof(requests[i])))return 10;}
 for(unsigned i=0;i<2;++i){int result=wait_reply(output[i]);close(input[i]);close(output[i]);if(result)return result;}
 struct request request={.mixed=1,.calls=100000,.seek=seek};snprintf(request.phase,sizeof(request.phase),"%s",argv[2]);
 int file=open("/dev/null",O_RDWR);if(file<0)return 12;int result=measure(file,0,&request);close(file);return result;
}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"unload")){
  if(argc!=3)return 2;uint64_t begin=now();
  for(unsigned attempt=0;attempt<5000;++attempt){
   errno=0;int result=syscall(SYS_delete_module,argv[2],O_NONBLOCK);int error=result?-errno:0;
   if(!error){printf("module_error,attempts,elapsed_ns\n0,%u,%llu\n",attempt+1,(unsigned long long)(now()-begin));return 0;}
   if(error!=-EWOULDBLOCK)return 15;usleep(1000);
  }return 16;
 }
 puts("phase,private_view,pid,file,calls,seek_result,write_result,write_errno,errors,begin_ns,end_ns,seek_after,seek_calls,write_calls");fflush(stdout);
 if(!strcmp(argv[1],"hold-many")){
  if(argc!=3)return 2;char *end;errno=0;unsigned long count=strtoul(argv[2],&end,10);
  if(errno||*end||!count||count>64)return 2;return hold_processes(count);
 }
 if(!strcmp(argv[1],"hold-verified")||!strcmp(argv[1],"stop-verified")||!strcmp(argv[1],"verified-phase")||!strcmp(argv[1],"single-phase"))return mixed(argc,argv);
 int hold=!strcmp(argv[1],"hold");
 if(hold && (mkfifo("/output/file-commands",0600)||mkfifo("/output/file-replies",0600)))return 3;
 int input=open("/output/file-commands",O_RDWR|O_CLOEXEC),output=open("/output/file-replies",O_RDWR|O_CLOEXEC);
 if(input<0||output<0)return 4;
 if(hold){
  int file=open("/dev/null",O_RDWR);if(file<0||rt_object_view_select("/manager.o",-1))return 5;
  const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 6;
  int fd=atoi(ready);int64_t pid=getpid();if(write(fd,&pid,sizeof(pid))!=sizeof(pid))return 6;close(fd);
  for(;;){struct pollfd wait={.fd=input,.events=POLLIN};if(poll(&wait,1,30000)!=1)return 14;
   struct request request;if(rt_view_read(input,&request,sizeof(request)))return 7;
   int result=request.stop?0:measure(file,1,&request);
   if(rt_view_write(output,&result,sizeof(result)))return 8;
   if(request.stop){close(file);break;}if(result)return 9;
  }
 }else{
  struct request request={.stop=!strcmp(argv[1],"stop")};
  if(!request.stop){if(argc!=4)return 2;snprintf(request.phase,sizeof(request.phase),"%s",argv[2]);request.error=atoi(argv[3]);}
  if(rt_view_write(input,&request,sizeof(request)))return 10;
  struct pollfd wait={.fd=output,.events=POLLIN};if(poll(&wait,1,30000)!=1)return 17;
  int result;if(rt_view_read(output,&result,sizeof(result))||result)return 11;
  if(!request.stop){int file=open("/dev/null",O_RDWR);if(file<0)return 12;result=measure(file,0,&request);close(file);if(result)return 13;}
 }
 close(input);close(output);return 0;
}
