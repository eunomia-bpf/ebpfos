// SPDX-License-Identifier: GPL-2.0-only
/* Userspace integrity workload held across native entry publications. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static void require(int condition,const char *operation)
{
 if(!condition){perror(operation);exit(2);}
}
int main(void)
{
 char path[]="/tmp/rt-pressure-XXXXXX",*end;
 unsigned char input[65536],output[65536];
 const char *ready=getenv("RT_WORKLOAD_READY_FD");
 require(ready!=NULL,"ready descriptor");
 long descriptor=strtol(ready,&end,10);require(!*end&&descriptor>=0&&descriptor<=INT32_MAX,"ready descriptor");
 int file=mkstemp(path);require(file>=0,"temporary file");require(unlink(path)==0,"unlink");
 for(unsigned i=0;i<sizeof(input);++i)input[i]=(unsigned char)(i*17+3);
 unsigned long rounds=0;
 do {
  require(pwrite(file,input,sizeof(input),0)==sizeof(input),"pwrite");
  require(pread(file,output,sizeof(output),0)==sizeof(output),"pread");
  require(!memcmp(input,output,sizeof(input)),"file bytes");
  struct stat status;require(fstat(file,&status)==0&&status.st_size==sizeof(input),"file extent");
  int copy=dup(file);require(copy>=0,"dup");require(close(copy)==0,"close duplicate");
  void *mapping=mmap(NULL,sizeof(input),PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(mapping!=MAP_FAILED,"mmap");memcpy(mapping,input,sizeof(input));
  require(!memcmp(mapping,input,sizeof(input)),"mapped bytes");require(munmap(mapping,sizeof(input))==0,"munmap");
  int channel[2];require(pipe2(channel,O_CLOEXEC)==0,"pipe");
  pid_t child=fork();require(child>=0,"fork");
  if(!child){close(channel[0]);uint64_t value=0x123456789abcdef0ULL;_exit(write(channel[1],&value,sizeof(value))==sizeof(value)?37:2);}
  require(close(channel[1])==0,"close writer");
  struct pollfd poller={.fd=channel[0],.events=POLLIN};int result;
  do{result=poll(&poller,1,5000);}while(result<0&&errno==EINTR);
  require(result==1&&(poller.revents&POLLIN),"poll data");
  uint64_t value=0;require(read(channel[0],&value,sizeof(value))==sizeof(value)&&value==0x123456789abcdef0ULL,"pipe bytes");
  require(close(channel[0])==0,"close reader");
  int child_status;pid_t waited;do{waited=waitpid(child,&child_status,0);}while(waited<0&&errno==EINTR);
  require(waited==child&&WIFEXITED(child_status)&&WEXITSTATUS(child_status)==37,"child status");
  ++rounds;
  if(rounds==1){int64_t pid=getpid();require(write(descriptor,&pid,sizeof(pid))==sizeof(pid),"ready acknowledgement");require(close(descriptor)==0,"close ready");}
 }while(access("/tmp/rt-native-stop",F_OK)!=0);
 require(close(file)==0,"close file");
 printf("native-pressure,%lu,0\n",rounds);return 0;
}
