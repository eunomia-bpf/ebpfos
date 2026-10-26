// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <unistd.h>
#include "control.h"
#include "runtime/link/include/object_selection.h"
static const int types[]={SOCK_STREAM,SOCK_DGRAM,SOCK_SEQPACKET};
static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *f=fopen("/proc/kallsyms","r");unsigned long long value;char kind,found[512];require(f!=NULL,"symbols");
 while(fscanf(f,"%llx %c %511s%*[^\n]\n",&value,&kind,found)==3)
  if(!strcmp(found,name)){fclose(f);require(value!=0,"method address");return value;}
 fclose(f);fprintf(stderr,"missing %s\n",name);exit(1);
}
static void marker(const char *prefix,const char *suffix,int wait)
{
 char path[160];require(snprintf(path,sizeof(path),"%s.%s",prefix,suffix)<(int)sizeof(path),"marker path");
 if(wait){unsigned i;for(i=0;i<300000&&access(path,F_OK);++i)usleep(1000);require(i<300000,"queue handshake");}
 else{FILE *f=fopen(path,"w");require(f!=NULL,"marker file");require(fprintf(f,"%d\n",getpid())>0&&!fclose(f),"marker write");}
}
static void check(const char *stage,unsigned index,int fd,int type,unsigned long long expected)
{
 errno=0;void *memory=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);int error=errno;
 if(memory!=MAP_FAILED)munmap(memory,4096);require(memory==MAP_FAILED&&error==ENODEV,"socket mmap");
 struct rt_socket_observation result={.descriptor=fd,.expected=ENODEV};int control=open("/dev/rt-socket-observe",O_RDWR|O_CLOEXEC);require(control>=0,"observer");
 require(!ioctl(control,RT_SOCKET_OBSERVE,&result),"worker observation");close(control);
 require(result.calls==64&&!result.errors&&!result.has_mm&&result.method==expected,"worker binding");require(fcntl(fd,F_GETFD)&FD_CLOEXEC,"descriptor close-on-exec");
 printf("%s,%u,%d,%d,%u,%u,%d,%llu,%llu,1\n",stage,index,type,error,result.calls,result.errors,result.has_mm,(unsigned long long)result.method,(unsigned long long)result.object);fflush(stdout);
}
static void transfer(int first,int second)
{
 char data[8]={};require(send(first,"payload",7,0)==7&&recv(second,data,sizeof(data),0)==7&&!memcmp(data,"payload",7),"socket data");
}
static int channel(const char *prefix,int receiver)
{
 int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0);require(fd>=0,"queue channel");struct sockaddr_un address={.sun_family=AF_UNIX};
 require(snprintf(address.sun_path,sizeof(address.sun_path),"%s.sock",prefix)<(int)sizeof(address.sun_path),"channel path");
 if(receiver)require(!bind(fd,(struct sockaddr *)&address,sizeof(address))&&!listen(fd,1),"queue listen");
 else require(!connect(fd,(struct sockaddr *)&address,sizeof(address)),"queue connect");return fd;
}
static void receive(int socket,int *fds,unsigned count,int peek,int truncated)
{
 char byte=0;struct iovec vector={.iov_base=&byte,.iov_len=1};union {struct cmsghdr align;char data[CMSG_SPACE(6*sizeof(int))];} control={};
 struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control.data,.msg_controllen=CMSG_SPACE(count*sizeof(int))};
 require(recvmsg(socket,&message,MSG_CMSG_CLOEXEC|(peek?MSG_PEEK:0))==1&&byte=='F'&&!(message.msg_flags&MSG_TRUNC)&&!!(message.msg_flags&MSG_CTRUNC)==truncated,"queued rights receive");
 struct cmsghdr *rights=CMSG_FIRSTHDR(&message);require(rights&&rights->cmsg_level==SOL_SOCKET&&rights->cmsg_type==SCM_RIGHTS&&rights->cmsg_len==CMSG_LEN(count*sizeof(int))&&!CMSG_NXTHDR(&message,rights),"queued descriptor count");memcpy(fds,CMSG_DATA(rights),count*sizeof(int));
}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"wait")){if(argc!=4)return 2;marker(argv[2],argv[3],1);return 0;}
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int pinned=!strcmp(argv[1],"pinned");for(unsigned i=0;i<(pinned?1:10000);++i){errno=0;long result=syscall(SYS_delete_module,"rt_socket_versions",O_NONBLOCK);
   if(pinned){require(result==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"queued sockets retain code");return 0;}
   if(!result)return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);
  }perror("socket code retirement");return 1;
 }
 puts("stage,index,type,mmap_errno,worker_calls,worker_errors,worker_has_mm,method,object,cloexec");
 if(!strcmp(argv[1],"send")){
  if(argc!=4)return 2;int fds[6];unsigned long long expected=symbol(argv[3]);
  for(unsigned i=0;i<3;++i){require(!socketpair(AF_UNIX,types[i]|SOCK_CLOEXEC,0,fds+2*i),"queued socketpair");
   check("created",2*i,fds[2*i],types[i],expected);check("created",2*i+1,fds[2*i+1],types[i],expected);transfer(fds[2*i],fds[2*i+1]);transfer(fds[2*i+1],fds[2*i]);}
  require(!rt_object_view_select("/manager.o",-1),"clear transport selection");
  int socket=channel(argv[2],0);char byte='F';struct iovec vector={.iov_base=&byte,.iov_len=1};union {struct cmsghdr align;char data[CMSG_SPACE(sizeof(fds))];} control={};
  struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control.data,.msg_controllen=sizeof(control.data)};
  struct cmsghdr *rights=CMSG_FIRSTHDR(&message);rights->cmsg_level=SOL_SOCKET;rights->cmsg_type=SCM_RIGHTS;rights->cmsg_len=CMSG_LEN(sizeof(fds));memcpy(CMSG_DATA(rights),fds,sizeof(fds));
  require(sendmsg(socket,&message,0)==1,"queue socket rights");for(unsigned i=0;i<6;++i)close(fds[i]);close(socket);return 0;
 }
 if(strcmp(argv[1],"receive")||argc!=5)return 2;
 int full=!strcmp(argv[3],"receive"),truncated=!strcmp(argv[3],"truncate");require(full||truncated||!strcmp(argv[3],"discard"),"queue case");
 unsigned long long expected=symbol(argv[4]),original=symbol("sock_no_mmap");int listener=channel(argv[2],1);
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready){int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"receiver ready");close(fd);}
 marker(argv[2],"listening",0);int own[2];require(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,own),"global pair");for(unsigned i=0;i<2;++i)check("global",i,own[i],SOCK_STREAM,original);
 int socket=accept4(listener,NULL,NULL,SOCK_CLOEXEC);require(socket>=0,"queue accept");close(listener);char path[160];require(snprintf(path,sizeof(path),"%s.sock",argv[2])<(int)sizeof(path)&&!unlink(path),"remove listener name");
 marker(argv[2],"release",1);unsigned peeked=0,count=full?6:truncated?2:0;int fds[6];
 if(full){receive(socket,fds,6,1,0);peeked=6;for(unsigned i=0;i<6;++i){check("peeked",i,fds[i],types[i/2],expected);close(fds[i]);}marker(argv[2],"peeked",0);marker(argv[2],"consume",1);}
 if(count){receive(socket,fds,count,0,truncated);for(unsigned i=0;i<count;++i)check("received",i,fds[i],types[i/2],expected);
  for(unsigned i=0;i<count;i+=2){transfer(fds[i],fds[i+1]);transfer(fds[i+1],fds[i]);}for(unsigned i=0;i<count;++i)close(fds[i]);}
 close(socket);close(own[0]);close(own[1]);require(snprintf(path,sizeof(path),"%s.queue.csv",argv[2])<(int)sizeof(path),"queue summary path");FILE *f=fopen(path,"w");require(f!=NULL,"queue summary");
 fprintf(f,"case,sent,peeked,received,undelivered,control_truncated\n%s,6,%u,%u,%u,%u\n",argv[3],peeked,count,6-count,truncated);require(!fclose(f),"queue summary close");marker(argv[2],"done",0);marker(argv[2],"finish",1);return 0;
}
