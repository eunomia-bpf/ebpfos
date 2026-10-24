// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"inode case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,bytes,mode,linked,unlinked,fault_errno,missing_errno,closed_errno,position,checksum");
 for (unsigned index=0;index<64;index++) {
  unsigned checks=0; char path[96]; snprintf(path,sizeof(path),"/tmp/rt-bad-inode-%u",index);
  CHECK(mkdir(path,0700)==0); int dir=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC); CHECK(dir>=0);
  int fd=openat(dir,"file",O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); CHECK(fd>=0);
  unsigned char data[64],readback[64]; unsigned checksum=0;
  for (unsigned j=0;j<sizeof(data);j++) { data[j]=(index*13+j*7)&255; checksum+=data[j]; }
  CHECK(pwrite(fd,data,sizeof(data),0)==sizeof(data)); CHECK(pread(fd,readback,sizeof(readback),0)==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0);
  CHECK(fchmod(fd,0640)==0); struct stat metadata; CHECK(fstatat(dir,"file",&metadata,AT_SYMLINK_NOFOLLOW)==0); CHECK((metadata.st_mode&0777)==0640&&metadata.st_size==64&&metadata.st_nlink==1);
  CHECK(linkat(dir,"file",dir,"hard",0)==0); CHECK(symlinkat("hard",dir,"sym")==0);
  char target[16]={0}; CHECK(readlinkat(dir,"sym",target,sizeof(target))==4&&memcmp(target,"hard",4)==0);
  CHECK(renameat(dir,"file",dir,"renamed")==0); CHECK(fstat(fd,&metadata)==0&&metadata.st_nlink==2);
  int alias=openat(dir,"sym",O_RDONLY|O_CLOEXEC); CHECK(alias>=0); CHECK(read(alias,readback,sizeof(readback))==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0); CHECK(close(alias)==0);
  CHECK(unlinkat(dir,"hard",0)==0); CHECK(unlinkat(dir,"sym",0)==0); CHECK(unlinkat(dir,"renamed",0)==0);
  CHECK(fstat(fd,&metadata)==0&&metadata.st_nlink==0&&metadata.st_size==64&&(metadata.st_mode&0777)==0640);
  unsigned char *guard=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); CHECK(guard!=MAP_FAILED); CHECK(lseek(fd,7,SEEK_SET)==7);
  errno=0; long failed=syscall(SYS_read,fd,guard,1); int fault=errno; CHECK(failed==-1&&fault==EFAULT); CHECK(lseek(fd,0,SEEK_CUR)==7);
  CHECK(pread(fd,readback,sizeof(readback),0)==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0);
  errno=0; failed=fstatat(dir,"renamed",&metadata,0); int missing=errno; CHECK(failed==-1&&missing==ENOENT);
  CHECK(munmap(guard,4096)==0); CHECK(close(fd)==0); errno=0; failed=fstat(fd,&metadata); int closed=errno; CHECK(failed==-1&&closed==EBADF);
  CHECK(close(dir)==0); CHECK(rmdir(path)==0);
  printf("%u,%u,0,64,640,2,0,%d,%d,%d,7,%u\n",index,checks,fault,missing,closed,checksum);
 }
 return 0;
}
