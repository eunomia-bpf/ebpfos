// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <termios.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"terminal state case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 int *guard=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(guard==MAP_FAILED)return 2;
 puts("case,checks,errors,lock,packet,locked_errno,get_fault,set_fault,packet_bytes,plain_bytes,position,negative_errno,hangup_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;int master=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);CHECK(master>=0);CHECK(grantpt(master)==0);
  char name[128];CHECK(ptsname_r(master,name,sizeof(name))==0);int lock=-1,packet=-1;
  CHECK(ioctl(master,TIOCGPTLCK,&lock)==0&&lock==1);errno=0;int denied=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);int locked_error=errno;CHECK(denied==-1&&locked_error==EIO);
  CHECK(ioctl(master,TIOCGPKT,&packet)==0&&packet==0);*guard=0;CHECK(mprotect(guard,4096,PROT_READ)==0);
  errno=0;int rc=ioctl(master,TIOCGPTLCK,guard),get_error=errno;CHECK(rc==-1&&get_error==EFAULT);
  CHECK(ioctl(master,TIOCSPTLCK,guard)==0);CHECK(ioctl(master,TIOCGPTLCK,&lock)==0&&lock==0);
  int slave=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);CHECK(slave>=0);struct termios settings;CHECK(tcgetattr(slave,&settings)==0);cfmakeraw(&settings);CHECK(tcsetattr(slave,TCSANOW,&settings)==0);
  int alias=dup(master);CHECK(alias>=0);lock=1;CHECK(ioctl(alias,TIOCSPTLCK,&lock)==0);CHECK(ioctl(master,TIOCGPTLCK,&lock)==0&&lock==1);lock=0;CHECK(ioctl(alias,TIOCSPTLCK,&lock)==0);CHECK(ioctl(master,TIOCGPTLCK,&lock)==0&&lock==0);
  packet=1;CHECK(ioctl(master,TIOCPKT,&packet)==0);CHECK(ioctl(alias,TIOCPKT,&packet)==0);CHECK(ioctl(alias,TIOCGPKT,&packet)==0&&packet==1);
  CHECK(mprotect(guard,4096,PROT_NONE)==0);errno=0;rc=ioctl(master,TIOCSPTLCK,guard);int set_error=errno;CHECK(rc==-1&&set_error==EFAULT);
  errno=0;CHECK(ioctl(master,TIOCPKT,guard)==-1&&errno==EFAULT);errno=0;CHECK(ioctl(master,TIOCGPKT,guard)==-1&&errno==EFAULT);
  CHECK(ioctl(master,TIOCGPTLCK,&lock)==0&&lock==0);CHECK(ioctl(master,TIOCGPKT,&packet)==0&&packet==1);
  unsigned char data[4]={index+1,0x12,0x34,0x56},received[8];CHECK(write(slave,data,sizeof(data))==sizeof(data));ssize_t packet_bytes=read(master,received,sizeof(received));CHECK(packet_bytes==5&&received[0]==TIOCPKT_DATA&&!memcmp(received+1,data,sizeof(data)));
  packet=0;CHECK(ioctl(alias,TIOCPKT,&packet)==0);CHECK(ioctl(master,TIOCGPKT,&packet)==0&&packet==0);CHECK(write(slave,data,sizeof(data))==sizeof(data));ssize_t plain_bytes=read(master,received,sizeof(received));CHECK(plain_bytes==4&&!memcmp(received,data,sizeof(data)));
  CHECK(close(alias)==0);CHECK(close(master)==0);errno=0;rc=ioctl(slave,TIOCGPKT,&packet);int hangup_error=errno;CHECK(rc==-1&&hangup_error==EIO);CHECK(close(slave)==0);CHECK(mprotect(guard,4096,PROT_READ|PROT_WRITE)==0);
  const char *path="/tmp/rt-terminal-position";int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);CHECK(write(fd,data,sizeof(data))==sizeof(data));int shared=dup(fd);CHECK(shared>=0);CHECK(lseek(shared,2,SEEK_SET)==2);CHECK(lseek(fd,0,SEEK_CUR)==2);
  errno=0;off_t bad=lseek(fd,-1,SEEK_SET);int negative_error=errno;CHECK(bad==-1&&negative_error==EINVAL);CHECK(lseek(shared,0,SEEK_CUR)==2);CHECK(unlink(path)==0);CHECK(lseek(fd,0,SEEK_END)==4);CHECK(lseek(shared,0,SEEK_CUR)==4);CHECK(close(shared)==0);CHECK(close(fd)==0);
  printf("%u,%u,0,0,0,%d,%d,%d,%zd,%zd,4,%d,%d\n",index,checks,locked_error,get_error,set_error,packet_bytes,plain_bytes,negative_error,hangup_error);
 }
 return munmap(guard,4096)?3:0;
}
