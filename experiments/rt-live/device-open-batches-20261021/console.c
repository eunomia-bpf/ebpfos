// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"device case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 const char *source="/tmp/rt-device-source",*alias="/tmp/rt-device-alias";
 const char *node="/tmp/rt-device-source/null",*other="/tmp/rt-device-alias/null";
 if(mkdir(source,0700)||mkdir(alias,0700)||mount("tmpfs",source,"tmpfs",0,"size=8m,mode=0700")) { perror("device mount setup"); return 1; }
 puts("case,checks,errors,same_inode,nodev_errno,retained_read,retained_write,unlinked,major,minor");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0; unsigned char byte=index+1; struct stat before,through;
  CHECK(mknod(node,S_IFCHR|0600,makedev(1,3))==0);
  CHECK(stat(node,&before)==0&&S_ISCHR(before.st_mode)&&before.st_rdev==makedev(1,3));
  int retained=open(node,O_RDWR|O_CLOEXEC); CHECK(retained>=0);
  CHECK(read(retained,&byte,1)==0); CHECK(write(retained,&byte,1)==1);
  CHECK(mount(source,alias,NULL,MS_BIND,NULL)==0);
  CHECK(stat(other,&through)==0&&through.st_dev==before.st_dev&&through.st_ino==before.st_ino);
  int first=open(other,O_RDWR|O_CLOEXEC); CHECK(first>=0); CHECK(close(first)==0);
  CHECK(mount(NULL,alias,NULL,MS_BIND|MS_REMOUNT|MS_NODEV,NULL)==0);
  errno=0; int denied=open(other,O_RDWR|O_CLOEXEC),denied_error=errno; CHECK(denied==-1&&denied_error==EACCES);
  CHECK(stat(other,&through)==0&&through.st_dev==before.st_dev&&through.st_ino==before.st_ino);
  CHECK(read(retained,&byte,1)==0); CHECK(write(retained,&byte,1)==1);
  int original=open(node,O_RDWR|O_CLOEXEC); CHECK(original>=0); CHECK(close(original)==0);
  CHECK(mount(NULL,alias,NULL,MS_BIND|MS_REMOUNT,NULL)==0);
  int restored=open(other,O_RDWR|O_CLOEXEC); CHECK(restored>=0); CHECK(close(restored)==0);
  CHECK(umount(alias)==0); CHECK(unlink(node)==0);
  CHECK(fstat(retained,&through)==0&&through.st_nlink==0&&through.st_rdev==makedev(1,3));
  ssize_t final_read=read(retained,&byte,1),final_write=write(retained,&byte,1);
  CHECK(final_read==0); CHECK(final_write==1); CHECK(close(retained)==0);
  printf("%u,%u,0,1,%d,%zd,%zd,1,1,3\n",index,checks,denied_error,final_read,final_write);
 }
 if(umount(source)||rmdir(alias)||rmdir(source)) { perror("device mount cleanup"); return 1; }
 return 0;
}
