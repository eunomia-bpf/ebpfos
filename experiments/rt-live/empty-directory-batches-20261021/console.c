// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"dirty-folio case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
int main(void){
 puts("case,checks,errors,file_bytes,position,first,middle,last,tail_zero,fault_errno,advice_errno");
 for(unsigned index=0;index<64;index++){
  unsigned checks=0;char path[96];snprintf(path,sizeof(path),"/tmp/rt-dirty-folio-%u",index);
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);CHECK(unlink(path)==0);CHECK(ftruncate(fd,12288)==0);CHECK(lseek(fd,37,SEEK_SET)==37);
  unsigned char *map=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);CHECK(map!=MAP_FAILED);
  unsigned char zero=0;for(unsigned j=0;j<12288;j++)zero|=map[j];CHECK(!zero);
  unsigned char first=31+index,middle=117+index,last=201-index;
  memset(map,first,4096);CHECK(mprotect(map+4096,4096,PROT_NONE)==0);
  CHECK(pwrite(fd,&middle,1,4096)==1);CHECK(msync(map,12288,MS_SYNC)==0);
  unsigned char data[12288];CHECK(pread(fd,data,sizeof(data),0)==sizeof(data));
  for(unsigned j=0;j<4096;j++)CHECK(data[j]==first);
  CHECK(data[4096]==middle);zero=0;for(unsigned j=4097;j<12288;j++)zero|=data[j];CHECK(!zero);
  CHECK(mprotect(map+4096,4096,PROT_READ|PROT_WRITE)==0);CHECK(map[4096]==middle);
  unsigned char *alias=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,4096);CHECK(alias!=MAP_FAILED);CHECK(alias[0]==middle);
  pid_t child=fork();CHECK(child>=0);
  if(!child){alias[4096]=last;_exit(0);}
  int status=0;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);CHECK(map[8192]==last&&alias[4096]==last);
  errno=0;int advice=madvise(map,12288,MADV_DONTNEED),advice_error=errno;CHECK(advice==-1&&advice_error==ENOSYS);CHECK(map[0]==first&&map[4096]==middle&&map[8192]==last);
  CHECK(munmap(map,12288)==0);map=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);CHECK(map!=MAP_FAILED);CHECK(map[0]==first&&map[4096]==middle&&map[8192]==last);
  unsigned char *guard=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(guard!=MAP_FAILED);
  errno=0;long failed=syscall(SYS_pwrite64,fd,guard,1,0);int fault=errno;CHECK(failed==-1&&fault==EFAULT);CHECK(map[0]==first);
  CHECK(ftruncate(fd,8192)==0);CHECK(ftruncate(fd,12288)==0);zero=0;for(unsigned j=8192;j<12288;j++)zero|=map[j];CHECK(!zero);
  CHECK(map[0]==first&&map[4096]==middle&&alias[0]==middle);CHECK(lseek(fd,0,SEEK_CUR)==37);
  struct stat metadata;CHECK(fstat(fd,&metadata)==0&&metadata.st_size==12288&&metadata.st_nlink==0);
  CHECK(munmap(guard,4096)==0);CHECK(munmap(alias,8192)==0);CHECK(munmap(map,12288)==0);CHECK(close(fd)==0);
  printf("%u,%u,0,12288,37,%u,%u,%u,1,%d,%d\n",index,checks,first,middle,last,fault,advice_error);
 }
 return 0;
}
