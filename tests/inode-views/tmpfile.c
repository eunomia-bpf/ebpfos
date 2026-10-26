// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"

static void require(int ok,const char *message){if(!ok){perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long value;char kind,found[512];require(file!=NULL,"symbols");
 while(fscanf(file,"%llx %c %511s%*[^\n]\n",&value,&kind,found)==3)
  if(!strcmp(found,name)){fclose(file);require(value!=0,"method address");return value;}
 fclose(file);fprintf(stderr,"missing %s\n",name);exit(1);
}
static void header(void){puts("stage,label,index,nlink,mode,size,blocks,setattr_calls,getattr_calls,errors,has_mm,setattr_method,getattr_method,inode,ino,link_errno");}
static unsigned long long check(const char *stage,const char *label,unsigned index,int fd,
 unsigned long long setter,unsigned long long getter,unsigned links,int link_error)
{
 unsigned char data[31],out[31];for(unsigned i=0;i<sizeof(data);++i)data[i]=i+1;
 require(!fchmod(fd,0640)&&!ftruncate(fd,0),"file attributes");
 require(pwrite(fd,data,sizeof(data),0)==sizeof(data)&&!ftruncate(fd,17)&&!ftruncate(fd,31),"file contents");
 require(pread(fd,out,sizeof(out),0)==sizeof(out),"read contents");
 for(unsigned i=0;i<sizeof(out);++i)require(out[i]==(i<17?data[i]:0),"preserved data and zero tail");
 struct stat stat;require(!fstat(fd,&stat)&&S_ISREG(stat.st_mode)&&(stat.st_mode&07777)==0640&&stat.st_nlink==links&&stat.st_size==31,"inode state");
 struct rt_regular_inode_observation result={.descriptor=fd};
 int control=open("/dev/rt-inode-observe",O_RDWR|O_CLOEXEC);require(control>=0,"observer");
 require(!ioctl(control,RT_INODE_REGULAR,&result),"worker methods");close(control);
 require(result.setattr_calls==64&&result.getattr_calls==64&&!result.errors&&!result.has_mm&&result.setattr_method==setter&&result.getattr_method==getter&&result.mode==stat.st_mode&&result.size==31&&result.blocks==(unsigned long long)stat.st_blocks,"worker binding and state");
 printf("%s,%s,%u,%u,%u,31,%llu,64,64,0,0,%llu,%llu,%llu,%llu,%d\n",stage,label,index,links,(unsigned)stat.st_mode,(unsigned long long)stat.st_blocks,
  setter,getter,(unsigned long long)result.inode,(unsigned long long)stat.st_ino,link_error);fflush(stdout);return result.inode;
}
static void marker(const char *suffix,int wait)
{
 char path[128];require(snprintf(path,sizeof(path),"/output/tmpfile.%s",suffix)<(int)sizeof(path),"marker name");
 if(wait){unsigned i;for(i=0;i<300000&&access(path,F_OK);++i)usleep(1000);require(i<300000,"release handshake");}
 else{FILE *f=fopen(path,"w");require(f!=NULL,"marker file");require(fprintf(f,"%d\n",getpid())>0&&!fclose(f),"marker write");}
}
static int channel(int receiver)
{
 int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0);require(fd>=0,"channel socket");
 struct sockaddr_un address={.sun_family=AF_UNIX};strcpy(address.sun_path,"/tmp/rt-tmpfile.sock");
 if(receiver)require(!bind(fd,(struct sockaddr *)&address,sizeof(address))&&!listen(fd,3),"channel listen");
 else require(!connect(fd,(struct sockaddr *)&address,sizeof(address)),"channel connect");return fd;
}
static void path(char *buffer,size_t bytes,const char *label){require(snprintf(buffer,bytes,"/rtfs/%s",label)<(int)bytes,"inode path");}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"wait")){if(argc!=3)return 2;marker(argv[2],1);return 0;}
 if(!strcmp(argv[1],"mount")){require(!mkdir("/rtfs",0700)||errno==EEXIST,"mount directory");require(!mount("ramfs","/rtfs","ramfs",0,NULL),"mount");return 0;}
 if(!strcmp(argv[1],"umount")){require(!umount("/rtfs"),"unmount");return 0;}
 if(!strcmp(argv[1],"remove")){for(int i=2;i<argc;++i){char name[128];path(name,sizeof(name),argv[i]);require(!unlink(name),"remove name");}return 0;}
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  int pinned=!strcmp(argv[1],"pinned");for(unsigned i=0;i<(pinned?1:10000);++i){errno=0;long result=syscall(SYS_delete_module,"rt_ramfs_versions",O_NONBLOCK);
   if(pinned){require(result==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"inode code retained");return 0;}
   if(!result)return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);
  }perror("code retirement");return 1;
 }
 if(!strcmp(argv[1],"reopen")){
  if(argc!=5)return 2;char name[128];path(name,sizeof(name),argv[2]);int fd=open(name,O_RDWR|O_CLOEXEC);require(fd>=0,"cached inode reopen");header();check("cached-reopen",argv[2],0,fd,symbol(argv[3]),symbol(argv[4]),1,0);close(fd);return 0;
 }
 if(!strcmp(argv[1],"send")){
  if(argc!=5)return 2;int fds[3];header();unsigned long long setter=symbol(argv[3]),getter=symbol(argv[4]);
  for(unsigned i=0;i<3;++i){fds[i]=open("/rtfs",O_TMPFILE|O_RDWR|O_CLOEXEC|(i==1?O_EXCL:0),0600);require(fds[i]>=0,"unnamed inode create");check("created",argv[2],i,fds[i],setter,getter,0,0);}
  int socket=channel(0);char byte='F';struct iovec vector={.iov_base=&byte,.iov_len=1};
  union {struct cmsghdr align;char data[CMSG_SPACE(sizeof(fds))];} control={};
  struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control.data,.msg_controllen=sizeof(control.data)};
  struct cmsghdr *rights=CMSG_FIRSTHDR(&message);rights->cmsg_level=SOL_SOCKET;rights->cmsg_type=SCM_RIGHTS;rights->cmsg_len=CMSG_LEN(sizeof(fds));memcpy(CMSG_DATA(rights),fds,sizeof(fds));
  require(sendmsg(socket,&message,0)==1,"send inode rights");for(unsigned i=0;i<3;++i)close(fds[i]);
  require(recv(socket,&byte,1,0)==1&&byte=='A',"rights acknowledgement");close(socket);return 0;
 }
 if(strcmp(argv[1],"receive")||argc!=10)return 2;
 int listener=channel(1);const char *ready=getenv("RT_WORKLOAD_READY_FD");
 if(ready){int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"ready acknowledgement");close(fd);}
 marker("listening",0);header();const char *labels[]={"global","keep","revoke"};int fds[3][3];unsigned long long identity[3][3],setter[3],getter[3];
 for(unsigned n=0;n<3;++n){setter[n]=symbol(argv[2+n*2]);getter[n]=symbol(argv[3+n*2]);int socket=accept4(listener,NULL,NULL,SOCK_CLOEXEC);require(socket>=0,"rights accept");
  char byte=0;struct iovec vector={.iov_base=&byte,.iov_len=1};union {struct cmsghdr align;char data[CMSG_SPACE(sizeof(fds[n]))];} control={};
  struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control.data,.msg_controllen=sizeof(control.data)};
  require(recvmsg(socket,&message,MSG_CMSG_CLOEXEC)==1&&byte=='F'&&!(message.msg_flags&(MSG_CTRUNC|MSG_TRUNC)),"receive inode rights");struct cmsghdr *rights=CMSG_FIRSTHDR(&message);
  require(rights&&rights->cmsg_level==SOL_SOCKET&&rights->cmsg_type==SCM_RIGHTS&&rights->cmsg_len==CMSG_LEN(sizeof(fds[n]))&&!CMSG_NXTHDR(&message,rights),"three inode descriptors");memcpy(fds[n],CMSG_DATA(rights),sizeof(fds[n]));
  for(unsigned i=0;i<3;++i){require(fcntl(fds[n][i],F_GETFD)&FD_CLOEXEC,"received close-on-exec flag");identity[n][i]=check("received",labels[n],i,fds[n][i],setter[n],getter[n],0,0);}
  require(send(socket,"A",1,0)==1,"acknowledge rights");close(socket);
 }
 close(listener);require(!unlink("/tmp/rt-tmpfile.sock"),"remove channel");marker("received",0);marker("release",1);
 setter[2]=symbol(argv[8]);getter[2]=symbol(argv[9]);
 for(unsigned n=0;n<3;++n){
  for(unsigned i=0;i<3;++i)require(check("after-unlink",labels[n],i,fds[n][i],setter[n],getter[n],0,0)==identity[n][i],"received inode retained");
  char name[128];path(name,sizeof(name),labels[n]);require(!linkat(fds[n][0],"",AT_FDCWD,name,AT_EMPTY_PATH),"publish unnamed inode");
  require(check("published",labels[n],0,fds[n][0],setter[n],getter[n],1,0)==identity[n][0],"published inode identity");
  int fd=open(name,O_RDWR|O_CLOEXEC);require(fd>=0,"reopen published inode");require(check("reopened",labels[n],0,fd,setter[n],getter[n],1,0)==identity[n][0],"reopened inode identity");close(fd);
  fd=dup(fds[n][0]);require(fd>=0,"duplicate inode");require(check("duplicate",labels[n],0,fd,setter[n],getter[n],1,0)==identity[n][0],"duplicate inode identity");close(fd);
  pid_t child=fork();require(child>=0,"fork inode receiver");if(!child){check("inherited",labels[n],0,fds[n][0],setter[n],getter[n],1,0);_exit(0);}int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"child inode operations");
  char exclusive[128];require(snprintf(exclusive,sizeof(exclusive),"/rtfs/%s-exclusive",labels[n])<(int)sizeof(exclusive),"exclusive path");errno=0;int result=linkat(fds[n][1],"",AT_FDCWD,exclusive,AT_EMPTY_PATH),error=errno;require(result==-1&&error==ENOENT&&access(exclusive,F_OK)==-1,"exclusive inode stays unnamed");
  require(check("exclusive-refused",labels[n],1,fds[n][1],setter[n],getter[n],0,error)==identity[n][1],"exclusive inode identity");
  for(unsigned i=0;i<3;++i)close(fds[n][i]);
 }
 marker("cached",0);marker("finish",1);return 0;
}
