// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <termios.h>
#include <unistd.h>
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"tty ioctl case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 if((mkdir("/dev/pts",0755)&&errno!=EEXIST)||(mount("devpts","/dev/pts","devpts",0,NULL)&&errno!=EBUSY)||(symlink("/dev/pts/ptmx","/dev/ptmx")&&errno!=EEXIST))return 1;
 puts("case,checks,errors,live_bytes,read_errno,write_errno,poll_mask,ioctl_errno,pgrp_errno,async_errno,missing_errno,ioctl_calls");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0,number=0;int unlock=0;
  int master=open("/dev/ptmx",O_RDWR|O_NOCTTY|O_CLOEXEC);
  CHECK("create and unlock PTY",master>=0&&ioctl(master,TIOCGPTN,&number)==0&&ioctl(master,TIOCSPTLCK,&unlock)==0);if(errors)return 2;
  char path[96];snprintf(path,sizeof(path),"/dev/pts/%u",number);int slave=open(path,O_RDWR|O_NOCTTY|O_CLOEXEC);
  CHECK("open slave and alias",slave>=0);if(errors)return 3;int alias=fcntl(slave,F_DUPFD_CLOEXEC,3);CHECK("duplicate slave description",alias>=0);if(errors)return 4;
  struct termios settings;CHECK("query live terminal settings",tcgetattr(slave,&settings)==0);cfmakeraw(&settings);CHECK("select raw terminal data",tcsetattr(slave,TCSANOW,&settings)==0);
  uint64_t payload[2]={UINT64_C(0x1234567800000000)+2*test,UINT64_C(0xabcdef0000000000)+test},target[6],canary[6];memset(target,0xa5,sizeof(target));memset(canary,0xa5,sizeof(canary));
  CHECK("live terminal transfers guarded data",write(master,payload,sizeof(payload))==sizeof(payload)&&read(slave,target+1,sizeof(payload))==sizeof(payload)&&!memcmp(target+1,payload,sizeof(payload))&&target[0]==canary[0]&&target[3]==canary[3]);
  int flags=fcntl(slave,F_GETFL);CHECK("select shared nonblocking mode",flags>=0&&fcntl(alias,F_SETFL,flags|O_NONBLOCK)==0);flags=fcntl(slave,F_GETFL);
  CHECK("queue unread data before hangup",write(master,payload,8)==8);CHECK("close final master and hang up slave",close(master)==0);
  memset(target,0xa5,sizeof(target));errno=0;ssize_t count=read(slave,target,sizeof(target));int read_error=errno;
  CHECK("hung-up read returns EOF without output",count==0&&read_error==0&&!memcmp(target,canary,sizeof(target)));
  struct iovec vectors[2]={{target+1,16},{target+3,16}};
  CHECK("hung-up vectored read leaves all guards",readv(alias,vectors,2)==0&&!memcmp(target,canary,sizeof(target)));
  errno=0;count=syscall(SYS_read,alias,NULL,16);CHECK("null output is unobserved after hangup",count==0&&errno==0);
  void *protected=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK("map inaccessible data page",protected!=MAP_FAILED);if(errors)return 5;
  CHECK("protected output is unobserved after hangup",read(slave,protected,32)==0);CHECK("zero read returns EOF",read(alias,target,0)==0);
  errno=0;count=write(alias,payload,sizeof(payload));int write_error=errno;CHECK("hung-up write returns EIO",count==-1&&write_error==EIO);
  vectors[0].iov_base=payload;vectors[0].iov_len=8;vectors[1].iov_base=payload+1;vectors[1].iov_len=8;
  errno=0;count=writev(slave,vectors,2);CHECK("hung-up vectored write returns EIO",count==-1&&errno==EIO);
  errno=0;count=syscall(SYS_write,alias,NULL,16);CHECK("null input still returns hangup error",count==-1&&errno==EIO);
  errno=0;count=write(slave,protected,32);CHECK("protected input still returns hangup error",count==-1&&errno==EIO);
  errno=0;count=write(alias,payload,0);CHECK("zero write still returns hangup error",count==-1&&errno==EIO);
  struct pollfd polled[2]={{slave,POLLIN|POLLOUT|POLLRDNORM|POLLWRNORM,0},{alias,0,0}};
  CHECK("hangup readiness retains requested events and errors",poll(polled,2,0)==2&&polled[0].revents==(POLLIN|POLLOUT|POLLERR|POLLHUP|POLLRDNORM|POLLWRNORM)&&polled[1].revents==(POLLERR|POLLHUP));
  struct winsize size,expected;memset(&size,0xa5,sizeof(size));expected=size;errno=0;int rc=ioctl(slave,TIOCGWINSZ,&size),ioctl_error=errno;
  CHECK("terminal query refuses without output",rc==-1&&ioctl_error==EIO&&!memcmp(&size,&expected,sizeof(size)));
  int group=getpgrp();errno=0;rc=ioctl(alias,TIOCSPGRP,&group);int group_error=errno;CHECK("process group ioctl retains ENOTTY",rc==-1&&group_error==ENOTTY);
  errno=0;rc=ioctl(slave,TIOCGWINSZ,NULL);CHECK("null query output still returns EIO",rc==-1&&errno==EIO);
  errno=0;rc=ioctl(alias,TIOCSPGRP,NULL);CHECK("null group input still returns ENOTTY",rc==-1&&errno==ENOTTY);
  errno=0;rc=ioctl(slave,TIOCGWINSZ,protected);CHECK("protected query output still returns EIO",rc==-1&&errno==EIO);
  errno=0;rc=ioctl(alias,TIOCSPGRP,protected);CHECK("protected group input still returns ENOTTY",rc==-1&&errno==ENOTTY);
  errno=0;rc=ioctl(slave,_IO('z',117),NULL);CHECK("unknown command retains EIO",rc==-1&&errno==EIO);
  errno=0;rc=ioctl(alias,UINT32_MAX,0UL);CHECK("full unsigned command retains EIO",rc==-1&&errno==EIO);
  errno=0;rc=fcntl(alias,F_SETFL,flags|O_ASYNC);int async_error=errno;CHECK("async registration refuses after hangup",rc==-1&&async_error==ENOTTY);
  CHECK("registration refusal preserves shared flags",fcntl(slave,F_GETFL)==flags&&fcntl(alias,F_GETFL)==flags&&fcntl(slave,F_GETFD)==FD_CLOEXEC&&fcntl(alias,F_GETFD)==FD_CLOEXEC);
  CHECK("remove inaccessible data page",munmap(protected,4096)==0);CHECK("close original slave while alias remains",close(slave)==0);
  CHECK("alias retains EOF after original closes",read(alias,target,sizeof(target))==0&&!memcmp(target,canary,sizeof(target)));
  struct stat info;errno=0;rc=lstat(path,&info);int missing_error=errno;CHECK("master close removes PTY pathname",rc==-1&&missing_error==ENOENT);
  CHECK("close last held slave alias",close(alias)==0);
  printf("%u,%u,%u,16,%d,%d,%d,%d,%d,%d,%d,8\n",test,checks,errors,read_error,write_error,polled[0].revents,ioctl_error,group_error,async_error,missing_error);if(errors)return 6;
 }
 return 0;
}
