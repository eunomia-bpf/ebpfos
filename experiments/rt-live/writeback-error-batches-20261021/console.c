// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"writeback case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,bytes,position,readonly_errno,closed_fsync,closed_fdatasync,closed_syncfs,unlinked,first,last");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0; char path[96],alias[64]; snprintf(path,sizeof(path),"/tmp/rt-writeback-%u",index);
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); CHECK(fd>=0); CHECK(unlink(path)==0);
  unsigned char data[4096],again[4096]; for(unsigned j=0;j<sizeof(data);j++)data[j]=(index*11+j*7)&255;
  CHECK(write(fd,data,sizeof(data))==sizeof(data)); struct stat original,independent; CHECK(fstat(fd,&original)==0&&original.st_size==4096&&original.st_nlink==0);
  CHECK(lseek(fd,17,SEEK_SET)==17); int shared=dup(fd); CHECK(shared>=0);
  snprintf(alias,sizeof(alias),"/proc/self/fd/%d",fd); int readonly=open(alias,O_RDONLY|O_CLOEXEC); CHECK(readonly>=0);
  CHECK(fstat(readonly,&independent)==0&&independent.st_ino==original.st_ino&&independent.st_dev==original.st_dev&&independent.st_nlink==0);
  CHECK(lseek(readonly,0,SEEK_CUR)==0); CHECK(fsync(fd)==0); CHECK(fdatasync(shared)==0); CHECK(syncfs(fd)==0);
  CHECK(lseek(fd,0,SEEK_CUR)==17); CHECK(lseek(readonly,0,SEEK_CUR)==0);
  CHECK(pread(readonly,again,sizeof(again),0)==sizeof(again)); CHECK(memcmp(data,again,sizeof(data))==0);
  errno=0; ssize_t failed=pwrite(readonly,data,1,0); int readonly_error=errno; CHECK(failed==-1&&readonly_error==EBADF);
  CHECK(pread(fd,again,sizeof(again),0)==sizeof(again)&&memcmp(data,again,sizeof(data))==0);
  CHECK(fsync(readonly)==0); CHECK(fdatasync(readonly)==0); CHECK(syncfs(readonly)==0);
  CHECK(lseek(readonly,0,SEEK_CUR)==0); CHECK(lseek(shared,0,SEEK_CUR)==17);
  CHECK(close(readonly)==0); CHECK(close(shared)==0); CHECK(fsync(fd)==0); CHECK(close(fd)==0);
  errno=0; int rc=fsync(fd),closed_fsync=errno; CHECK(rc==-1&&closed_fsync==EBADF);
  errno=0; rc=fdatasync(fd); int closed_fdatasync=errno; CHECK(rc==-1&&closed_fdatasync==EBADF);
  errno=0; rc=syncfs(fd); int closed_syncfs=errno; CHECK(rc==-1&&closed_syncfs==EBADF);
  printf("%u,%u,0,4096,17,%d,%d,%d,%d,1,%u,%u\n",index,checks,readonly_error,closed_fsync,closed_fdatasync,closed_syncfs,data[0],data[4095]);
 }
 return 0;
}
