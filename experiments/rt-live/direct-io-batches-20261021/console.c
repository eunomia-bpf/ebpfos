// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"truncate case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
static int zero(const unsigned char *p,unsigned count) {
 for(unsigned j=0;j<count;j++)if(p[j])return 0;
 return 1;
}
int main(void) {
 puts("case,checks,errors,shrink_bytes,regrown_bytes,zero_tail_bytes,marker,shared_byte,closed_errno,unlinked,position");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0; char path[96],alias[64]; snprintf(path,sizeof(path),"/tmp/rt-truncate-%u",index);
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); CHECK(fd>=0);
  unsigned char data[12288],again[12288]; for(unsigned j=0;j<sizeof(data);j++)data[j]=(index*13+j*7)&255;
  CHECK(write(fd,data,sizeof(data))==sizeof(data)); CHECK(lseek(fd,17,SEEK_SET)==17);
  int shared=dup(fd); CHECK(shared>=0);
  snprintf(alias,sizeof(alias),"/proc/self/fd/%d",fd); int independent=open(alias,O_RDONLY|O_CLOEXEC); CHECK(independent>=0);
  unsigned char *mapped=mmap(NULL,sizeof(data),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0); CHECK(mapped!=MAP_FAILED);
  CHECK(memcmp(mapped,data,sizeof(data))==0); CHECK(unlink(path)==0);
  struct stat state,other; CHECK(fstat(independent,&state)==0&&state.st_nlink==0&&state.st_size==12288);
  CHECK(fstat(shared,&other)==0&&other.st_ino==state.st_ino&&other.st_dev==state.st_dev);
  CHECK(ftruncate(shared,4097)==0); CHECK(fstat(independent,&state)==0&&state.st_size==4097);
  CHECK(memcmp(mapped,data,4097)==0); CHECK(zero(mapped+4097,4095));
  CHECK(pread(independent,again,1,4097)==0); CHECK(ftruncate(fd,12288)==0);
  CHECK(fstat(independent,&state)==0&&state.st_size==12288);
  CHECK(pread(independent,again,8191,4097)==8191&&zero(again,8191)); CHECK(zero(mapped+4097,8191));
  CHECK(lseek(shared,0,SEEK_CUR)==17&&lseek(independent,0,SEEK_CUR)==0);
  unsigned char marker=147+index,shared_byte=71+index; CHECK(pwrite(shared,&marker,1,8192)==1);
  CHECK(pread(independent,again,1,8192)==1&&again[0]==marker&&mapped[8192]==marker);
  mapped[0]=shared_byte; CHECK(msync(mapped,4096,MS_SYNC)==0);
  CHECK(pread(independent,again,1,0)==1&&again[0]==shared_byte);
  CHECK(ftruncate(shared,0)==0); CHECK(fstat(independent,&state)==0&&state.st_size==0);
  CHECK(ftruncate(fd,4096)==0); CHECK(zero(mapped,4096));
  CHECK(pread(independent,again,4096,0)==4096&&zero(again,4096));
  CHECK(close(independent)==0); CHECK(close(shared)==0); CHECK(close(fd)==0);
  CHECK(zero(mapped,4096)); CHECK(munmap(mapped,sizeof(data))==0);
  errno=0; ssize_t rc=pread(fd,again,1,0); int closed_error=errno; CHECK(rc==-1&&closed_error==EBADF);
  printf("%u,%u,0,4097,12288,8191,%u,%u,%d,1,17\n",index,checks,marker,shared_byte,closed_error);
 }
 return 0;
}
