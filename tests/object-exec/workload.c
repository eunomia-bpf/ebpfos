// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "../inode-views/control.h"
#include "../socket-views/control.h"
#include "runtime/link/include/object_selection.h"

static void require(int ok,const char *name){if(!ok){perror(name);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *f=fopen("/proc/kallsyms","r");unsigned long long value;char kind,found[512];require(f!=NULL,"kallsyms");
 while(fscanf(f,"%llx %c %511s%*[^\n]\n",&value,&kind,found)==3)
  if(!strcmp(found,name)){fclose(f);require(value!=0,"method address");return value;}
 fclose(f);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static void marker(const char *prefix,const char *suffix)
{
 char path[512];require(snprintf(path,sizeof(path),"%s.%s",prefix,suffix)<(int)sizeof(path),"marker path");
 FILE *f=fopen(path,"w");require(f!=NULL,"marker");require(fprintf(f,"%d\n",getpid())>0&&!fclose(f),"marker write");
}
static void wait_path(const char *path)
{
 unsigned i;for(i=0;i<120000&&access(path,F_OK);++i)usleep(1000);require(i<120000,"release handshake");
}
static void wait_marker(const char *prefix,const char *suffix)
{
 char path[512];require(snprintf(path,sizeof(path),"%s.%s",prefix,suffix)<(int)sizeof(path),"release path");wait_path(path);
}
static int create_inode(void)
{
 int control=open("/dev/rt-inode-observe",O_RDWR|O_CLOEXEC);struct rt_inode_observation r={};
 require(control>=0&&!ioctl(control,RT_INODE_CREATE,&r),"create inode");close(control);return r.descriptor;
}
static void check_inode(const char *stage,unsigned index,int fd,unsigned long long expected)
{
 struct stat st;require(!fstat(fd,&st)&&!(st.st_mode&S_IFMT),"inode stat");errno=0;
 require(fchmod(fd,0600)==-1&&errno==EOPNOTSUPP,"inode setattr");
 int control=open("/dev/rt-inode-observe",O_RDWR|O_CLOEXEC);struct rt_inode_observation r={.descriptor=fd};
 require(control>=0&&!ioctl(control,RT_INODE_OBSERVE,&r),"inode worker");close(control);
 require(r.calls==64&&!r.errors&&!r.has_mm&&r.method==expected&&r.inode,"inode binding");
 printf("%s,inode,%u,95,%u,%u,%d,%llu,%llu\n",stage,index,r.calls,r.errors,r.has_mm,(unsigned long long)r.method,(unsigned long long)r.inode);fflush(stdout);
}
static void check_socket(const char *stage,unsigned index,int fd,unsigned long long expected)
{
 errno=0;void *p=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 require(p==MAP_FAILED&&errno==ENODEV,"socket mmap");
 int control=open("/dev/rt-socket-observe",O_RDWR|O_CLOEXEC);struct rt_socket_observation r={.descriptor=fd,.expected=ENODEV};
 require(control>=0&&!ioctl(control,RT_SOCKET_OBSERVE,&r),"socket worker");close(control);
 require(r.calls==64&&!r.errors&&!r.has_mm&&r.method==expected&&r.object,"socket binding");
 printf("%s,socket,%u,19,%u,%u,%d,%llu,%llu\n",stage,index,r.calls,r.errors,r.has_mm,(unsigned long long)r.method,(unsigned long long)r.object);fflush(stdout);
}
static void check(const char *stage,int *fds,unsigned long long inode,unsigned long long socket)
{
 if(fds[0]>=0)check_inode(stage,0,fds[0],inode);
 for(unsigned i=1;i<7;++i)if(fds[i]>=0)check_socket(stage,i-1,fds[i],socket);
}
static void payload(int *fds)
{
 for(unsigned i=1;i<7;i+=2){char data[8]={};require(send(fds[i],"payload",7,0)==7&&recv(fds[i+1],data,sizeof(data),0)==7&&!memcmp(data,"payload",7),"inherited socket payload");}
}
static int move(int fd,int cloexec)
{
 int copy=fcntl(fd,cloexec?F_DUPFD_CLOEXEC:F_DUPFD,cloexec?200:100);require(copy>=0,"descriptor duplication");close(fd);
 require(!!(fcntl(copy,F_GETFD)&FD_CLOEXEC)==cloexec,"descriptor flags");return copy;
}
static void numbers(const char *name,int *fds,unsigned n)
{
 char value[256];unsigned offset=0;
 for(unsigned i=0;i<n;++i){int size=snprintf(value+offset,sizeof(value)-offset,"%s%d",i?",":"",fds[i]);require(size>0&&(unsigned)size<sizeof(value)-offset,"descriptor list");offset+=size;}
 require(!setenv(name,value,1),"descriptor environment");
}
static void parse(const char *name,int *fds,unsigned n)
{
 const char *value=getenv(name);require(value!=NULL,"inherited environment");char *text=strdup(value),*next=text;require(text!=NULL,"descriptor parse");
 for(unsigned i=0;i<n;++i){char *token=strsep(&next,",");require(token!=NULL,"descriptor count");fds[i]=atoi(token);}
 require(!next,"descriptor list end");free(text);
}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"wait")||!strcmp(argv[1],"alive")){
  for(int i=2;i<argc;++i){wait_path(argv[i]);if(!strcmp(argv[1],"alive")){FILE *f=fopen(argv[i],"r");int pid=0;require(f&&fscanf(f,"%d",&pid)==1,"live owner marker");fclose(f);require(!kill(pid,0),"owner remains alive");}}
  return 0;
 }
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  unsigned limit=!strcmp(argv[1],"pinned")?1:10000;
  for(unsigned i=0;i<limit;++i){errno=0;long r=syscall(SYS_delete_module,"rt_object_versions",O_NONBLOCK);
   if(limit==1){require(r==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"mixed objects retain code");return 0;}
   if(!r)return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);
  }
  perror("mixed code retirement");return 1;
 }
 if(argc!=9)return 2;
 int native=!strcmp(argv[8],"native"),fds[7],sentinels[3];
 unsigned long long inode=symbol(argv[2]),socket=symbol(argv[3]);
 if(!strcmp(argv[1],"create")){
  puts("stage,kind,index,errno,worker_calls,worker_errors,worker_has_mm,method,object");
  fds[0]=move(create_inode(),0);
  int types[]={SOCK_STREAM,SOCK_DGRAM,SOCK_SEQPACKET};
  for(unsigned i=0;i<3;++i){int pair[2];require(!socketpair(AF_UNIX,types[i]|SOCK_CLOEXEC,0,pair),"socket pair");for(unsigned j=0;j<2;++j)fds[1+2*i+j]=move(pair[j],0);}
  sentinels[0]=move(create_inode(),1);int pair[2];require(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair),"close-on-exec pair");sentinels[1]=move(pair[0],1);sentinels[2]=move(pair[1],1);
  check("before-exec",fds,inode,socket);check_inode("before-exec",1,sentinels[0],inode);check_socket("before-exec",6,sentinels[1],socket);check_socket("before-exec",7,sentinels[2],socket);
  numbers("RT_EXEC_OBJECTS",fds,7);numbers("RT_EXEC_CLOSED",sentinels,3);char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());require(!setenv("RT_EXEC_PID",pid,1),"exec PID");
  if(!native)require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
  const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready)require(!fcntl(atoi(ready),F_SETFD,0),"ready across exec");
  argv[1]="resume";execv(argv[0],argv);perror("exec workload");return 1;
 }
 require(!strcmp(argv[1],"resume"),"exec entry");require(getenv("RT_EXEC_PID")&&atoi(getenv("RT_EXEC_PID"))==getpid(),"same task after exec");
 parse("RT_EXEC_OBJECTS",fds,7);parse("RT_EXEC_CLOSED",sentinels,3);
 for(unsigned i=0;i<3;++i){errno=0;require(fcntl(sentinels[i],F_GETFD)==-1&&errno==EBADF,"close-on-exec descriptor");printf("closed-on-exec,descriptor,%u,9,0,0,0,0,0\n",i);}
 for(unsigned i=0;i<7;++i)require(!(fcntl(fds[i],F_GETFD)&FD_CLOEXEC),"inherited descriptor flags");
 char summary[512];require(snprintf(summary,sizeof(summary),"%s.exec.csv",argv[6])<(int)sizeof(summary),"exec summary path");
 FILE *result=fopen(summary,"w");require(result!=NULL,"exec summary");
 require(fprintf(result,"pid_before,pid_after,closed_descriptors,inherited_descriptors\n%d,%d,3,7\n",atoi(getenv("RT_EXEC_PID")),getpid())>0&&!fclose(result),"exec summary write");
 check("after-exec",fds,inode,socket);payload(fds);
 int fresh=create_inode();check_inode("new-after-exec",0,fresh,symbol("anon_inode_setattr"));close(fresh);
 int pair[2];require(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair),"fresh global pair");for(unsigned i=0;i<2;++i){check_socket("new-after-exec",i,pair[i],symbol("sock_no_mmap"));close(pair[i]);}
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready){int fd=atoi(ready);int64_t pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"exec ready");close(fd);}
 marker(argv[6],"ready");wait_marker(argv[6],"release");inode=symbol(argv[4]);socket=symbol(argv[5]);check("after-unlink",fds,inode,socket);payload(fds);
 if(!strcmp(argv[7],"inode")){close(fds[0]);fds[0]=-1;}else{for(unsigned i=1;i<7;++i){close(fds[i]);fds[i]=-1;}}
 check("after-first-close",fds,inode,socket);marker(argv[6],"first");wait_marker(argv[6],"last");
 for(unsigned i=0;i<7;++i)if(fds[i]>=0)close(fds[i]);marker(argv[6],"closed");wait_marker(argv[6],"finish");return 0;
}
