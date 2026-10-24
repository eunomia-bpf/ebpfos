// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sync %s case %u %s errno %d\n",kind,test,label,errno);}}while(0)
static int filesystem(const char *kind)
{
 char root[128];snprintf(root,sizeof(root),"/output/rt-sync-%s",kind);
 if(mkdir(root,0700)||mount(kind,root,kind,MS_NOSUID|MS_NODEV|MS_NOEXEC,!strcmp(kind,"tmpfs")?"mode=0700,size=2m":"mode=0700")){perror("sync mount");return 1;}
 int directory=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(directory<0)return 2;
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;char name[64];snprintf(name,sizeof(name),"file-%u",test);
  int file=openat(directory,name,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0600);
  CHECK("create private file",file>=0);if(errors)return 3;
  uint64_t payload[16],actual[16];for(unsigned i=0;i<16;i++)payload[i]=UINT64_C(0x1234567800000000)+test*16+i;
  CHECK("write payload and select offset",write(file,payload,sizeof(payload))==sizeof(payload)&&lseek(file,37,SEEK_SET)==37);
  int alias=dup(file),reader=openat(directory,name,O_RDONLY|O_CLOEXEC),path=openat(directory,name,O_PATH|O_CLOEXEC);
  CHECK("open aliases with distinct permissions",alias>=0&&reader>=0&&path>=0);if(errors)return 4;
  int descriptor_flags=fcntl(file,F_GETFD),status_flags=fcntl(file,F_GETFL);
  CHECK("sync complete file",fsync(file)==0);CHECK("sync file data",fdatasync(file)==0);
  CHECK("sync read-only file",fsync(reader)==0);CHECK("sync read-only data",fdatasync(reader)==0);
  CHECK("sync containing directory",fsync(directory)==0);CHECK("sync directory data",fdatasync(directory)==0);
  CHECK("sync preserves shared offset",lseek(file,0,SEEK_CUR)==37&&lseek(alias,0,SEEK_CUR)==37&&lseek(reader,0,SEEK_CUR)==0);
  CHECK("sync preserves descriptor flags",fcntl(file,F_GETFD)==descriptor_flags&&fcntl(file,F_GETFL)==status_flags);
  struct stat info;CHECK("sync preserves file state",fstat(file,&info)==0&&info.st_size==128&&info.st_nlink==1&&(info.st_mode&0777)==0600);
  CHECK("sync preserves complete payload",pread(reader,actual,sizeof(actual),0)==sizeof(actual)&&!memcmp(actual,payload,sizeof(actual)));
  errno=0;int rc=fsync(path),error=errno;CHECK("path-only sync refuses",rc==-1&&error==EBADF);
  errno=0;rc=fdatasync(path);error=errno;CHECK("path-only data sync refuses",rc==-1&&error==EBADF);
  int pipes[2];CHECK("create pipe control",pipe2(pipes,O_CLOEXEC|O_NONBLOCK)==0);if(errors)return 5;
  errno=0;rc=fsync(pipes[1]);error=errno;CHECK("pipe sync refuses",rc==-1&&error==EINVAL);
  errno=0;rc=fdatasync(pipes[0]);error=errno;CHECK("pipe data sync refuses",rc==-1&&error==EINVAL);
  CHECK("close pipe control",close(pipes[0])==0&&close(pipes[1])==0);
  errno=0;rc=fsync(-1);error=errno;CHECK("invalid descriptor sync refuses",rc==-1&&error==EBADF);
  errno=0;rc=fdatasync(-1);error=errno;CHECK("invalid descriptor data sync refuses",rc==-1&&error==EBADF);
  CHECK("unlink file with descriptors held",unlinkat(directory,name,0)==0&&fstat(file,&info)==0&&info.st_nlink==0);
  CHECK("sync unlinked alias",fsync(alias)==0);CHECK("sync unlinked alias data",fdatasync(alias)==0);
  CHECK("unlinked inode retains payload",pread(reader,actual,sizeof(actual),0)==sizeof(actual)&&!memcmp(actual,payload,sizeof(actual)));
  CHECK("truncate unlinked inode",ftruncate(file,64)==0);
  CHECK("sync truncated file",fsync(file)==0);CHECK("sync truncated file data",fdatasync(file)==0);
  memset(actual,0xa5,sizeof(actual));unsigned char guard[sizeof(actual)];memset(guard,0xa5,sizeof(guard));
  CHECK("truncation preserves prefix and output guard",pread(reader,actual,sizeof(actual),0)==64&&!memcmp(actual,payload,64)&&!memcmp((char *)actual+64,guard+64,64));
  CHECK("sync preserves final inode and offset",fstat(reader,&info)==0&&info.st_size==64&&info.st_nlink==0&&lseek(alias,0,SEEK_CUR)==37);
  CHECK("close all file descriptions",close(path)==0&&close(reader)==0&&close(alias)==0&&close(file)==0);
  printf("%s,%u,%u,%u,10,128,64,37\n",kind,test,checks,errors);if(errors)return 6;
 }
 return close(directory)||umount(root)||rmdir(root)?7:0;
}
int main(void)
{
 puts("filesystem,case,checks,errors,sync_calls,initial_size,final_size,shared_offset");
 return filesystem("ramfs")||filesystem("tmpfs");
}
