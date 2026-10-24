// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"inode links case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,linked_count,held_count,directory_count,alias_bytes,link_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *root="/tmp/rt-inode-links",*first="/tmp/rt-inode-links/first",*second="/tmp/rt-inode-links/second",*third="/tmp/rt-inode-links/third",*sub="/tmp/rt-inode-links/sub";struct stat a,b;
  CHECK(mkdir(root,0700)==0);CHECK(stat(root,&a)==0&&a.st_nlink==2);CHECK(mkdir(sub,0700)==0);CHECK(stat(root,&a)==0&&a.st_nlink==3);
  int file=open(first,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(file>=0);unsigned char expected=index+1,byte=0;CHECK(write(file,&expected,1)==1);CHECK(fstat(file,&a)==0&&a.st_nlink==1);
  CHECK(link(first,second)==0);CHECK(fstat(file,&a)==0&&a.st_nlink==2);CHECK(stat(second,&b)==0&&a.st_ino==b.st_ino&&a.st_dev==b.st_dev&&b.st_nlink==2);
  CHECK(link(second,third)==0);CHECK(fstat(file,&a)==0&&a.st_nlink==3);CHECK(unlink(first)==0);CHECK(fstat(file,&a)==0&&a.st_nlink==2);
  CHECK(rename(second,first)==0);CHECK(stat(first,&b)==0&&b.st_ino==a.st_ino&&b.st_nlink==2);errno=0;CHECK(stat(second,&b)==-1&&errno==ENOENT);
  int other=open(third,O_RDONLY|O_CLOEXEC);CHECK(other>=0);CHECK(read(other,&byte,1)==1&&byte==expected);CHECK(unlink(third)==0);CHECK(fstat(other,&b)==0&&b.st_nlink==1);
  CHECK(unlink(first)==0);CHECK(fstat(file,&a)==0&&a.st_nlink==0&&a.st_size==1);CHECK(fstat(other,&b)==0&&b.st_nlink==0&&b.st_ino==a.st_ino);byte=0;CHECK(pread(file,&byte,1,0)==1&&byte==expected);
  errno=0;int rc=link(sub,first),error=errno;CHECK(rc==-1&&error==EPERM);CHECK(stat(root,&a)==0&&a.st_nlink==3);CHECK(rmdir(sub)==0);CHECK(stat(root,&a)==0&&a.st_nlink==2);
  CHECK(close(other)==0);CHECK(close(file)==0);
  char target[513],observed[515];for(unsigned i=0;i<sizeof(target)-1;i++)target[i]='a'+(i+index)%26;target[sizeof(target)-1]=0;
  CHECK(symlink(target,first)==0);CHECK(lstat(first,&a)==0&&S_ISLNK(a.st_mode)&&a.st_size==512&&a.st_nlink==1);
  memset(observed,0xa5,sizeof(observed));CHECK(readlink(first,observed+1,512)==512&&observed[0]==(char)0xa5&&observed[513]==(char)0xa5&&!memcmp(observed+1,target,512));
  CHECK(link(first,second)==0);CHECK(lstat(second,&b)==0&&S_ISLNK(b.st_mode)&&b.st_ino==a.st_ino&&b.st_nlink==2);CHECK(unlink(first)==0);
  CHECK(lstat(second,&b)==0&&b.st_nlink==1);memset(observed,0xa5,sizeof(observed));CHECK(readlink(second,observed+1,17)==17&&observed[0]==(char)0xa5&&observed[18]==(char)0xa5&&!memcmp(observed+1,target,17));
  CHECK(unlink(second)==0);CHECK(rmdir(root)==0);errno=0;CHECK(stat(root,&a)==-1&&errno==ENOENT);
  printf("%u,%u,0,3,0,2,1,%d\n",index,checks,error);
 }
 return 0;
}
