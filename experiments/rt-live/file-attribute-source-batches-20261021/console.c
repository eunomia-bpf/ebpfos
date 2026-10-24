// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"file attribute case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
int main(void) {
 int *guard=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(guard==MAP_FAILED)return 2;
 puts("case,checks,errors,requested_flags,requested_xflags,get_errno,set_errno,get_inaccessible_errno,set_fault,bytes,unlinked");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *path="/tmp/rt-file-attribute";int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);int alias=dup(fd);CHECK(alias>=0);
  unsigned char expected=index+1,actual=0;CHECK(write(fd,&expected,1)==1);int flags=-1;errno=0;int rc=ioctl(fd,FS_IOC_GETFLAGS,&flags),get_error=errno;CHECK(rc==-1&&get_error==ENOTTY&&flags==-1);
  int wanted=((index&1)?FS_NODUMP_FL:0)|((index&2)?FS_NOATIME_FL:0);errno=0;rc=ioctl(alias,FS_IOC_SETFLAGS,&wanted);int set_error=errno;CHECK(rc==-1&&set_error==ENOTTY);
  struct fsxattr xattr;memset(&xattr,0,sizeof(xattr));unsigned xflags=((index&1)?FS_XFLAG_NODUMP:0)|((index&2)?FS_XFLAG_NOATIME:0);xattr.fsx_xflags=xflags;
  errno=0;CHECK(ioctl(alias,FS_IOC_FSGETXATTR,&xattr)==-1&&errno==ENOTTY&&xattr.fsx_xflags==xflags);
  errno=0;CHECK(ioctl(fd,FS_IOC_FSSETXATTR,&xattr)==-1&&errno==ENOTTY);
  *guard=wanted;CHECK(mprotect(guard,4096,PROT_READ)==0);errno=0;CHECK(ioctl(fd,FS_IOC_GETFLAGS,guard)==-1&&errno==ENOTTY&&*guard==wanted);
  errno=0;CHECK(ioctl(alias,FS_IOC_SETFLAGS,guard)==-1&&errno==ENOTTY);
  CHECK(mprotect(guard,4096,PROT_NONE)==0);errno=0;rc=ioctl(fd,FS_IOC_GETFLAGS,guard);int inaccessible_error=errno;CHECK(rc==-1&&inaccessible_error==ENOTTY);
  errno=0;rc=ioctl(fd,FS_IOC_SETFLAGS,guard);int set_fault=errno;CHECK(rc==-1&&set_fault==EFAULT);
  errno=0;CHECK(ioctl(fd,FS_IOC_FSGETXATTR,guard)==-1&&errno==ENOTTY);errno=0;CHECK(ioctl(fd,FS_IOC_FSSETXATTR,guard)==-1&&errno==EFAULT);
  CHECK(pread(alias,&actual,1,0)==1&&actual==expected);CHECK(unlink(path)==0);struct stat st;CHECK(fstat(fd,&st)==0&&st.st_nlink==0&&st.st_size==1);
  errno=0;CHECK(ioctl(alias,FS_IOC_GETFLAGS,&flags)==-1&&errno==ENOTTY);CHECK(pread(fd,&actual,1,0)==1&&actual==expected);
  CHECK(close(alias)==0);CHECK(close(fd)==0);CHECK(mprotect(guard,4096,PROT_READ|PROT_WRITE)==0);
  printf("%u,%u,0,%d,%u,%d,%d,%d,%d,1,0\n",index,checks,wanted,xflags,get_error,set_error,inaccessible_error,set_fault);
 }
 return munmap(guard,4096)?3:0;
}
