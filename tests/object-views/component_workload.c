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
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "runtime/link/include/object_selection.h"
#include "runtime/link/include/view_channel.h"
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int channel(const char *tag,const char *direction,int create){char path[128];snprintf(path,sizeof(path),"/tmp/component-%s-%s",tag,direction);if(create&&mkfifo(path,0600))return -1;return open(path,O_RDWR|O_CLOEXEC);}
static const char *active="/tmp/component-fault-active",*peer_ready="/tmp/component-peer-ready";
static int mark(const char *path){int fd=open(path,O_CREAT|O_WRONLY|O_TRUNC|O_CLOEXEC,0600);if(fd<0)return 1;return close(fd)!=0;}
static int wait_mark(const char *path){uint64_t deadline=now()+30000000000ULL;while(access(path,F_OK)){if(now()>=deadline)return 1;usleep(100);}return 0;}
static int reply(int fd){struct pollfd p={.fd=fd,.events=POLLIN};int value;if(poll(&p,1,30000)!=1||rt_view_read(fd,&value,sizeof(value)))return 1;return value;}
int main(int argc,char **argv){
 if(argc<2)return 2;
 if(!strcmp(argv[1],"unload")){
  if(argc!=3)return 2;int expected=atoi(argv[2]);
  for(unsigned i=0;i<5000;++i){errno=0;int rc=syscall(SYS_delete_module,"rt_file_component",O_NONBLOCK),error=rc?-errno:0;
   if(error==expected){printf("module_error,attempts\n%d,%u\n",error,i+1);return 0;}if(expected||error!=-EWOULDBLOCK)return 3;usleep(1000);
  }return 4;
 }
 if(!strcmp(argv[1],"hold")){
  if(argc!=3)return 2;int fault=!strcmp(argv[2],"fault");int input=channel(argv[2],"in",1),output=channel(argv[2],"out",1),file=open("/dev/null",O_RDWR);
  if(input<0||output<0||file<0||rt_object_view_select("/manager.o",-1))return 5;
  const char *ready=getenv("RT_WORKLOAD_READY_FD");if(!ready)return 6;int fd=atoi(ready);int64_t pid=getpid();if(write(fd,&pid,sizeof(pid))!=sizeof(pid))return 7;close(fd);
  puts("phase,group,pid,file,seek_before,write_result,write_errno,seek_after,recovered_write,errors,begin_ns,end_ns,calls");fflush(stdout);
  for(;;){struct pollfd wait={.fd=input,.events=POLLIN};int phase;if(poll(&wait,1,30000)!=1||rt_view_read(input,&phase,sizeof(phase)))return 8;
   if(phase==3){close(file);int status=0;if(rt_view_write(output,&status,sizeof(status)))return 9;break;}
   if(phase==1){
    if(fault){if(wait_mark(peer_ready)||mark(active))return 13;}
    else if(mark(peer_ready)||wait_mark(active))return 14;
   }
   unsigned errors=0,calls=0;uint64_t begin=now();long seek=0,written=0,after=0,recovered=0;int error=0;
   do {seek=lseek(file,777,SEEK_SET);written=0;after=seek;recovered=0;error=0;++calls;
   errors+=seek!=(fault&&phase==2?0:7);
   if(phase){errno=0;written=write(file,"x",1);error=errno;++calls;if(fault&&phase==1&&unlink(active))return 15;errors+=written!=(fault&&phase==2?1:-1)||error!=(fault?(phase==1?ELOOP:0):EIO);
    after=lseek(file,777,SEEK_SET);++calls;errors+=after!=(fault?0:7);errno=0;recovered=write(file,"x",1);++calls;errors+=recovered!=(fault?1:-1)||errno!=(fault?0:EIO);
   }
   } while(!fault&&phase==1&&!errors&&!access(active,F_OK));
   printf("%d,%s,%d,%d,%ld,%ld,%d,%ld,%ld,%u,%llu,%llu,%u\n",phase,argv[2],getpid(),file,seek,written,error,after,recovered,errors,(unsigned long long)begin,(unsigned long long)now(),calls);fflush(stdout);
   int status=errors?1:0;if(rt_view_write(output,&status,sizeof(status)))return 9;if(errors)return 10;
  }close(input);close(output);return 0;
 }
 if(strcmp(argv[1],"drive")&&strcmp(argv[1],"stop"))return 2;
 int phase=!strcmp(argv[1],"stop")?3:argc==3&&!strcmp(argv[2],"before")?0:argc==3&&!strcmp(argv[2],"fault")?1:2;
 if(phase==1){unlink(active);unlink(peer_ready);}
 int inputs[2],outputs[2];const char *tags[]={"fault","candidate"};
 for(unsigned i=0;i<2;++i){inputs[i]=channel(tags[i],"in",0);outputs[i]=channel(tags[i],"out",0);if(inputs[i]<0||outputs[i]<0||rt_view_write(inputs[i],&phase,sizeof(phase)))return 11;}
 for(unsigned i=0;i<2;++i){if(reply(outputs[i]))return 12;close(inputs[i]);close(outputs[i]);}
 printf("phase,errors\n%d,0\n",phase);return 0;
}
