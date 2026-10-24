// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <poll.h>
#include <time.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"inode time case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
static int same_time(struct timespec a, struct timespec b) {
 return a.tv_sec==b.tv_sec && a.tv_nsec==b.tv_nsec;
}
int main(void) {
 puts("case,checks,errors,atime_sec,atime_nsec,mtime_sec,mtime_nsec,invalid_errno,missing_errno,closed_errno,unlinked,position,timeout_lower_bound,invalid_sleep_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;struct timespec begin,end;
  CHECK(clock_gettime(CLOCK_MONOTONIC,&begin)==0);CHECK(poll(NULL,0,1)==0);CHECK(clock_gettime(CLOCK_MONOTONIC,&end)==0);
  CHECK((end.tv_sec-begin.tv_sec)*1000000000LL+end.tv_nsec-begin.tv_nsec>=1000000);
  struct timespec invalid_delay={0,1000000000};errno=0;int sleep_rc=nanosleep(&invalid_delay,NULL),sleep_error=errno;CHECK(sleep_rc==-1&&sleep_error==EINVAL);
  char path[96],alias[64]; snprintf(path,sizeof(path),"/tmp/rt-inode-time-%u",index);
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); CHECK(fd>=0);
  CHECK(write(fd,"timestamp",9)==9); CHECK(lseek(fd,3,SEEK_SET)==3);
  int shared=dup(fd); CHECK(shared>=0);
  snprintf(alias,sizeof(alias),"/proc/self/fd/%d",fd); int independent=open(alias,O_RDONLY|O_CLOEXEC); CHECK(independent>=0);
  struct timespec times[2]={{1700000000+index,111222333},{1700000100+index,444555666}};
  CHECK(futimens(fd,times)==0); struct stat first,other,after;
  CHECK(fstat(independent,&first)==0); CHECK(same_time(first.st_atim,times[0])&&same_time(first.st_mtim,times[1]));
  CHECK(fstat(shared,&other)==0&&other.st_ino==first.st_ino&&other.st_dev==first.st_dev);
  CHECK(same_time(other.st_atim,first.st_atim)&&same_time(other.st_mtim,first.st_mtim));
  struct timespec omitted[2]={{0,UTIME_OMIT},{0,UTIME_OMIT}};
  CHECK(utimensat(AT_FDCWD,path,omitted,0)==0); CHECK(fstat(fd,&after)==0);
  CHECK(same_time(after.st_atim,first.st_atim)&&same_time(after.st_mtim,first.st_mtim)&&same_time(after.st_ctim,first.st_ctim));
  times[0].tv_nsec=UTIME_OMIT; times[1].tv_sec+=7; times[1].tv_nsec=777888999;
  CHECK(futimens(shared,times)==0); CHECK(fstat(independent,&after)==0);
  CHECK(same_time(after.st_atim,first.st_atim)&&same_time(after.st_mtim,times[1]));
  CHECK(lseek(shared,0,SEEK_CUR)==3&&lseek(independent,0,SEEK_CUR)==0);
  CHECK(unlink(path)==0); CHECK(fstat(fd,&other)==0&&other.st_nlink==0&&other.st_size==9);
  times[0].tv_sec=1700000200+index; times[0].tv_nsec=123456789; times[1].tv_nsec=UTIME_OMIT;
  CHECK(futimens(fd,times)==0); CHECK(fstat(independent,&first)==0);
  CHECK(same_time(first.st_atim,times[0])&&same_time(first.st_mtim,after.st_mtim));
  struct timespec invalid[2]={{1,1000000000},{2,0}};
  errno=0; int rc=futimens(shared,invalid),invalid_error=errno; CHECK(rc==-1&&invalid_error==EINVAL);
  CHECK(fstat(fd,&other)==0&&same_time(other.st_atim,first.st_atim)&&same_time(other.st_mtim,first.st_mtim)&&same_time(other.st_ctim,first.st_ctim));
  errno=0; rc=utimensat(AT_FDCWD,path,times,0); int missing_error=errno; CHECK(rc==-1&&missing_error==ENOENT);
  CHECK(close(independent)==0); CHECK(close(shared)==0); CHECK(lseek(fd,0,SEEK_CUR)==3); CHECK(close(fd)==0);
  errno=0; rc=futimens(fd,times); int closed_error=errno; CHECK(rc==-1&&closed_error==EBADF);
  printf("%u,%u,0,%lld,%ld,%lld,%ld,%d,%d,%d,1,3,1,%d\n",index,checks,(long long)first.st_atim.tv_sec,first.st_atim.tv_nsec,(long long)first.st_mtim.tv_sec,first.st_mtim.tv_nsec,invalid_error,missing_error,closed_error,sleep_error);
 }
 return 0;
}
