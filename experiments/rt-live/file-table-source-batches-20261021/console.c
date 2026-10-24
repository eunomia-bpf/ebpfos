// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"file table case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
static int consistent_limits(void) {
 unsigned long long limit=0,allocated=0,unused=1,maximum=0;FILE *stream=fopen("/proc/sys/fs/file-max","r");if(!stream)return 0;
 int fields=fscanf(stream,"%llu",&limit);if(fclose(stream)||fields!=1||!limit)return 0;
 stream=fopen("/proc/sys/fs/file-nr","r");if(!stream)return 0;fields=fscanf(stream,"%llu %llu %llu",&allocated,&unused,&maximum);
 return !fclose(stream)&&fields==3&&allocated>0&&unused==0&&maximum==limit;
}
int main(void) {
 puts("case,checks,errors,limit_consistent,duplicate_cloexec,unlinked_bytes,pipe_bytes,closed_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *path="/tmp/rt-file-table";CHECK(consistent_limits());
  int file=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0640);CHECK(file>=0);CHECK(fcntl(file,F_GETFD)==FD_CLOEXEC);
  int other=fcntl(file,F_DUPFD_CLOEXEC,64);CHECK(other>=64);CHECK(fcntl(other,F_GETFD)==FD_CLOEXEC);CHECK(fcntl(other,F_SETFD,0)==0);CHECK(fcntl(other,F_GETFD)==0);CHECK(fcntl(file,F_GETFD)==FD_CLOEXEC);
  unsigned char expected=index+1,byte=0;CHECK(write(file,&expected,1)==1);struct stat first,second;CHECK(fstat(file,&first)==0&&S_ISREG(first.st_mode)&&first.st_size==1);
  CHECK(fstat(other,&second)==0&&first.st_ino==second.st_ino&&first.st_dev==second.st_dev);CHECK(unlink(path)==0);CHECK(fstat(file,&first)==0&&first.st_nlink==0&&first.st_size==1);
  CHECK(pread(other,&byte,1,0)==1&&byte==expected);int descriptors[2];CHECK(pipe2(descriptors,O_CLOEXEC|O_NONBLOCK)==0);CHECK(fstat(descriptors[0],&first)==0&&S_ISFIFO(first.st_mode));
  byte=0xa5;errno=0;CHECK(read(descriptors[0],&byte,1)==-1&&errno==EAGAIN&&byte==0xa5);CHECK(write(descriptors[1],&expected,1)==1);CHECK(read(descriptors[0],&byte,1)==1&&byte==expected);
  CHECK(consistent_limits());CHECK(close(descriptors[1])==0);CHECK(read(descriptors[0],&byte,1)==0);CHECK(close(descriptors[0])==0);CHECK(close(other)==0);CHECK(close(file)==0);
  errno=0;CHECK(fcntl(file,F_GETFD)==-1&&errno==EBADF);CHECK(consistent_limits());
  printf("%u,%u,0,1,0,1,1,9\n",index,checks);
 }
 return 0;
}
