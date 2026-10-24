// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "runtime/include/object_selection.h"
#include "runtime/include/view_channel.h"

struct request {int stop,error;char phase[32];};
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int measure(int file,int selected,const struct request *request)
{
 unsigned errors=0,calls=100000;long seek=0,written=0;int error=0;uint64_t begin=now();
 for(unsigned i=0;i<calls;++i){
  errno=0;seek=lseek(file,0,SEEK_SET);errors+=seek!=(selected?7:0)||errno;
  errno=0;written=write(file,"x",1);error=errno;
  errors+=written!=(request->error?-1:1)||error!=request->error;
 }
 printf("%s,%d,%d,%d,%u,%ld,%ld,%d,%u,%llu,%llu\n",request->phase,selected,getpid(),file,calls,seek,written,error,errors,(unsigned long long)begin,(unsigned long long)now());fflush(stdout);
 return errors?1:0;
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
 puts("phase,private_view,pid,file,calls,seek_result,write_result,write_errno,errors,begin_ns,end_ns");fflush(stdout);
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
