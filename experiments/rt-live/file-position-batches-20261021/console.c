// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/xattr.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"inode case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 puts("case,checks,errors,bytes,mode,linked,unlinked,fault_errno,missing_errno,closed_errno,position,checksum,xattr_errno,fifo_bytes,extended_bytes,tail_zero,statx_size,statx_mode,statx_links,seek_checks,shared_seek,seek_errno,eof_read");
 for (unsigned index=0;index<64;index++) {
  unsigned checks=0; char path[96]; snprintf(path,sizeof(path),"/tmp/rt-file-position-%u",index);
  CHECK(mkdir(path,0700)==0); int dir=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC); CHECK(dir>=0);
  int fd=openat(dir,"file",O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); CHECK(fd>=0);
  unsigned char data[64],readback[64]; unsigned checksum=0; struct stat metadata;
  for (unsigned j=0;j<sizeof(data);j++) { data[j]=(index*13+j*7)&255; checksum+=data[j]; }
  CHECK(pwrite(fd,data,sizeof(data),0)==sizeof(data)); CHECK(pread(fd,readback,sizeof(readback),0)==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0);
  errno=0; long xattr=fsetxattr(fd,"user.rt-inode",data,16,0); int xattr_error=errno;
  CHECK(xattr==0||(xattr==-1&&xattr_error==EOPNOTSUPP));
  if(xattr==0) { CHECK(fgetxattr(fd,"user.rt-inode",readback,sizeof(readback))==16&&memcmp(data,readback,16)==0); CHECK(fremovexattr(fd,"user.rt-inode")==0); }
  else { errno=0; CHECK(fgetxattr(fd,"user.rt-inode",readback,sizeof(readback))==-1&&errno==EOPNOTSUPP); CHECK(memcmp(data,readback,sizeof(data))==0); }
  CHECK(mkfifoat(dir,"fifo",0600)==0); int fifo=openat(dir,"fifo",O_RDWR|O_NONBLOCK|O_CLOEXEC); CHECK(fifo>=0);
  CHECK(write(fifo,data,sizeof(data))==sizeof(data)); CHECK(read(fifo,readback,sizeof(readback))==sizeof(readback)&&memcmp(data,readback,sizeof(data))==0);
  CHECK(fstat(fifo,&metadata)==0&&S_ISFIFO(metadata.st_mode)); CHECK(unlinkat(dir,"fifo",0)==0); CHECK(fstat(fifo,&metadata)==0&&metadata.st_nlink==0); CHECK(close(fifo)==0);
  CHECK(ftruncate(fd,8192)==0); CHECK(fstat(fd,&metadata)==0&&metadata.st_size==8192);
  unsigned char tail[4096]; CHECK(pread(fd,tail,sizeof(tail),4096)==sizeof(tail)); unsigned char zero=0; for(unsigned j=0;j<sizeof(tail);j++)zero|=tail[j]; CHECK(!zero);
  CHECK(ftruncate(fd,64)==0); CHECK(fstat(fd,&metadata)==0&&metadata.st_size==64);
  CHECK(fchmod(fd,0640)==0); CHECK(fstatat(dir,"file",&metadata,AT_SYMLINK_NOFOLLOW)==0); CHECK((metadata.st_mode&0777)==0640&&metadata.st_size==64&&metadata.st_nlink==1);
  struct statx extended; CHECK(statx(dir,"file",AT_SYMLINK_NOFOLLOW,STATX_BASIC_STATS,&extended)==0);
  CHECK(extended.stx_size==64&&(extended.stx_mode&0777)==0640&&extended.stx_nlink==1&&(extended.stx_mask&(STATX_MODE|STATX_SIZE|STATX_NLINK))==(STATX_MODE|STATX_SIZE|STATX_NLINK));
  CHECK(linkat(dir,"file",dir,"hard",0)==0); CHECK(symlinkat("hard",dir,"sym")==0);
  char target[16]={0}; CHECK(readlinkat(dir,"sym",target,sizeof(target))==4&&memcmp(target,"hard",4)==0);
  CHECK(renameat(dir,"file",dir,"renamed")==0); CHECK(fstat(fd,&metadata)==0&&metadata.st_nlink==2);
  int alias=openat(dir,"sym",O_RDONLY|O_CLOEXEC); CHECK(alias>=0); CHECK(read(alias,readback,sizeof(readback))==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0); CHECK(close(alias)==0);
  CHECK(unlinkat(dir,"hard",0)==0); CHECK(unlinkat(dir,"sym",0)==0); CHECK(unlinkat(dir,"renamed",0)==0);
  CHECK(fstat(fd,&metadata)==0&&metadata.st_nlink==0&&metadata.st_size==64&&(metadata.st_mode&0777)==0640);
  unsigned seek_start=checks;
  CHECK(lseek(fd,17,SEEK_SET)==17); int sharedfd=dup(fd); CHECK(sharedfd>=0);
  CHECK(lseek(sharedfd,5,SEEK_CUR)==22); off_t shared_position=lseek(fd,0,SEEK_CUR); CHECK(shared_position==22);
  CHECK(read(sharedfd,readback,3)==3&&memcmp(data+22,readback,3)==0); CHECK(lseek(fd,0,SEEK_CUR)==25);
  CHECK(pread(fd,readback,3,29)==3&&memcmp(data+29,readback,3)==0); CHECK(lseek(sharedfd,0,SEEK_CUR)==25);
  errno=0; off_t bad_seek=lseek(fd,-1,SEEK_SET); int seek_error=errno; CHECK(bad_seek==-1&&seek_error==EINVAL); CHECK(lseek(sharedfd,0,SEEK_CUR)==25);
  CHECK(lseek(fd,-3,SEEK_END)==61); CHECK(read(sharedfd,readback,3)==3&&memcmp(data+61,readback,3)==0); CHECK(lseek(fd,0,SEEK_CUR)==64);
  CHECK(lseek(fd,8192,SEEK_SET)==8192); ssize_t eof=read(sharedfd,readback,1); CHECK(eof==0); CHECK(lseek(fd,0,SEEK_CUR)==8192);
  CHECK(lseek(sharedfd,0,SEEK_END)==64); errno=0; bad_seek=lseek(fd,-65,SEEK_END); CHECK(bad_seek==-1&&errno==EINVAL); CHECK(lseek(sharedfd,0,SEEK_CUR)==64); CHECK(close(sharedfd)==0);
  unsigned seek_checks=checks-seek_start;
  unsigned char *guard=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); CHECK(guard!=MAP_FAILED); CHECK(lseek(fd,7,SEEK_SET)==7);
  errno=0; long failed=syscall(SYS_read,fd,guard,1); int fault=errno; CHECK(failed==-1&&fault==EFAULT); CHECK(lseek(fd,0,SEEK_CUR)==7);
  CHECK(pread(fd,readback,sizeof(readback),0)==sizeof(readback)); CHECK(memcmp(data,readback,sizeof(data))==0);
  errno=0; failed=fstatat(dir,"renamed",&metadata,0); int missing=errno; CHECK(failed==-1&&missing==ENOENT);
  CHECK(munmap(guard,4096)==0); CHECK(close(fd)==0); errno=0; failed=fstat(fd,&metadata); int closed=errno; CHECK(failed==-1&&closed==EBADF);
  CHECK(close(dir)==0); CHECK(rmdir(path)==0);
  printf("%u,%u,0,64,640,2,0,%d,%d,%d,7,%u,%d,64,8192,1,64,640,1,%u,%lld,%d,%zd\n",index,checks,fault,missing,closed,checksum,xattr_error,seek_checks,(long long)shared_position,seek_error,eof);
 }
 return 0;
}
