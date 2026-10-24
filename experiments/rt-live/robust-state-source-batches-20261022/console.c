// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"file initialization case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
int main(void){
 puts("case,checks,errors,independent_positions,shared_mapping,fork_readback,held_unlinked_bytes");
 for(unsigned index=0;index<64;index++){
  unsigned checks=0;unsigned char bytes[16384],readback[8192];for(unsigned i=0;i<sizeof(bytes);i++)bytes[i]=(i*17+index*13)%251;
  const char *path="/tmp/rt-file-initialization";int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);
  CHECK(write(fd,bytes,sizeof(bytes))==(ssize_t)sizeof(bytes));struct stat state;CHECK(fstat(fd,&state)==0&&state.st_size==(off_t)sizeof(bytes));
  int alias=open(path,O_RDWR|O_CLOEXEC);CHECK(alias>=0);CHECK(read(alias,readback,4096)==4096&&memcmp(readback,bytes,4096)==0);
  CHECK(lseek(alias,0,SEEK_CUR)==4096);CHECK(lseek(fd,0,SEEK_CUR)==(off_t)sizeof(bytes));
  CHECK(pread(fd,readback,sizeof(readback),4096)==(ssize_t)sizeof(readback)&&memcmp(readback,bytes+4096,sizeof(readback))==0);
  CHECK(lseek(alias,0,SEEK_CUR)==4096);CHECK(lseek(fd,0,SEEK_CUR)==(off_t)sizeof(bytes));
  errno=0;CHECK(lseek(alias,-1,SEEK_SET)==-1&&errno==EINVAL);CHECK(lseek(alias,0,SEEK_CUR)==4096);
  unsigned char *mapping=mmap(NULL,sizeof(bytes),PROT_READ,MAP_SHARED,fd,0);CHECK(mapping!=MAP_FAILED);CHECK(memcmp(mapping,bytes,sizeof(bytes))==0);
  unsigned char replacement=bytes[4096]^0xff;CHECK(pwrite(alias,&replacement,1,4096)==1);CHECK(mapping[4096]==replacement);bytes[4096]=replacement;
  CHECK(pread(fd,readback,sizeof(readback),4096)==(ssize_t)sizeof(readback)&&memcmp(readback,bytes+4096,sizeof(readback))==0);
  pid_t child=fork();CHECK(child>=0);
  if(child==0){int reader=open(path,O_RDONLY|O_CLOEXEC);unsigned char child_bytes[8192];int ok=reader>=0&&pread(reader,child_bytes,sizeof(child_bytes),4096)==(ssize_t)sizeof(child_bytes)&&memcmp(child_bytes,bytes+4096,sizeof(child_bytes))==0;if(reader>=0&&close(reader))ok=0;_exit(ok?0:3);}
  int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(lseek(alias,0,SEEK_CUR)==4096);CHECK(lseek(fd,0,SEEK_CUR)==(off_t)sizeof(bytes));
  CHECK(unlink(path)==0);CHECK(fstat(alias,&state)==0&&state.st_nlink==0&&state.st_size==(off_t)sizeof(bytes));
  CHECK(memcmp(mapping,bytes,sizeof(bytes))==0);CHECK(pread(alias,readback,sizeof(readback),4096)==(ssize_t)sizeof(readback)&&memcmp(readback,bytes+4096,sizeof(readback))==0);
  CHECK(munmap(mapping,sizeof(bytes))==0);CHECK(close(alias)==0);CHECK(close(fd)==0);
  printf("%u,%u,0,1,1,1,1\n",index,checks);
 }
 return 0;
}
