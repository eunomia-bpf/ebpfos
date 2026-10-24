// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"inode position case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,written_blocks,shrunk_blocks,empty_blocks,bytes,shared_position,independent_position,negative_errno,tail,unlinked");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *path="/tmp/rt-inode-position";unsigned char data[8192],got[8192];
  for(unsigned j=0;j<sizeof(data);j++)data[j]=(index*13+j*7)&255;
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);int shared=dup(fd);CHECK(shared>=0);
  int independent=open(path,O_RDONLY|O_CLOEXEC);CHECK(independent>=0);struct stat first,second;
  CHECK(write(fd,data,sizeof(data))==sizeof(data));CHECK(fstat(fd,&first)==0&&first.st_size==sizeof(data));
  CHECK(fstat(independent,&second)==0&&first.st_ino==second.st_ino&&first.st_blocks==second.st_blocks);
  long long written_blocks=first.st_blocks;CHECK(lseek(shared,0,SEEK_CUR)==8192);CHECK(lseek(independent,0,SEEK_CUR)==0);
  CHECK(lseek(shared,-4096,SEEK_CUR)==4096);CHECK(lseek(fd,0,SEEK_CUR)==4096);CHECK(read(fd,got,4096)==4096&&!memcmp(data+4096,got,4096));
  CHECK(lseek(shared,0,SEEK_CUR)==8192);CHECK(lseek(independent,4096,SEEK_SET)==4096);CHECK(lseek(fd,0,SEEK_CUR)==8192);
  errno=0;CHECK(lseek(shared,-8193,SEEK_END)==-1&&errno==EINVAL);int negative=errno;CHECK(lseek(fd,0,SEEK_CUR)==8192);
  CHECK(ftruncate(fd,4097)==0);CHECK(fstat(fd,&first)==0&&first.st_size==4097&&first.st_blocks<=written_blocks);long long shrunk_blocks=first.st_blocks;
  CHECK(lseek(shared,0,SEEK_END)==4097);CHECK(lseek(fd,0,SEEK_CUR)==4097);CHECK(lseek(independent,0,SEEK_CUR)==4096);
  CHECK(ftruncate(fd,8192)==0);CHECK(pread(independent,got,4095,4097)==4095);unsigned char zero=0;for(unsigned j=0;j<4095;j++)zero|=got[j];CHECK(!zero);
  CHECK(ftruncate(fd,0)==0);CHECK(fstat(fd,&first)==0&&first.st_size==0&&first.st_blocks<=shrunk_blocks);long long empty_blocks=first.st_blocks;
  CHECK(pwrite(fd,data,513,511)==513);CHECK(fstat(fd,&first)==0&&first.st_size==1024);CHECK(pread(independent,got,513,511)==513&&!memcmp(data,got,513));
  CHECK(unlink(path)==0);CHECK(fstat(shared,&second)==0&&second.st_nlink==0&&second.st_size==1024&&second.st_blocks==first.st_blocks);
  CHECK(lseek(shared,0,SEEK_END)==1024);CHECK(lseek(fd,0,SEEK_CUR)==1024);CHECK(lseek(independent,0,SEEK_CUR)==4096);
  CHECK(pread(independent,got,1,1023)==1&&got[0]==data[512]);CHECK(close(independent)==0);CHECK(close(shared)==0);CHECK(close(fd)==0);
  printf("%u,%u,0,%lld,%lld,%lld,1024,1024,4096,%d,%u,0\n",index,checks,written_blocks,shrunk_blocks,empty_blocks,negative,data[512]);
 }
 return 0;
}
