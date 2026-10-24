// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { perror("owned file"); fprintf(stderr,"case %u check %u\n",index,checks); return 1; } } while (0)
int main(void) {
 const char *nodes[]={"/tmp/rt-owned-null","/tmp/rt-owned-full","/tmp/rt-owned-zero"};unsigned minors[]={3,7,5};
 for(unsigned i=0;i<3;i++)if(mknod(nodes[i],S_IFCHR|0600,makedev(1,minors[i])))return 2;
 puts("case,checks,errors,device_seeks,sparse_size,hole,tail,shared_position,unlinked,retained_tail");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0,seek_checks=0;
  for(unsigned device=0;device<3;device++) {
   int fd=open(nodes[device],O_RDWR|O_CLOEXEC);CHECK(fd>=0);CHECK(lseek(fd,43,SEEK_SET)==0);seek_checks++;
   CHECK(lseek(fd,-17,SEEK_END)==0);seek_checks++;int other=dup(fd);CHECK(other>=0);CHECK(lseek(other,0,SEEK_CUR)==0);seek_checks++;
   CHECK(close(fd)==0);CHECK(close(other)==0);
  }
  const char *path="/tmp/rt-owned-sparse";const off_t start=UINT64_C(1)<<32,size=start+8192;
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);CHECK(ftruncate(fd,size)==0);
  struct stat st;CHECK(fstat(fd,&st)==0&&st.st_size==size);unsigned char expected=index+1,byte=0;
  CHECK(pwrite(fd,&expected,1,size-1)==1);CHECK(pread(fd,&byte,1,start)==1&&byte==0);
  int alias=open(path,O_RDONLY|O_CLOEXEC);CHECK(alias>=0);CHECK(pread(alias,&byte,1,size-1)==1&&byte==expected);
  unsigned char *mapping=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,start);CHECK(mapping!=MAP_FAILED);CHECK(mapping[0]==0&&mapping[8191]==expected);
  int shared=dup(fd);CHECK(shared>=0);CHECK(lseek(shared,size-1,SEEK_SET)==size-1);CHECK(lseek(fd,0,SEEK_CUR)==size-1);
  CHECK(read(fd,&byte,1)==1&&byte==expected);CHECK(lseek(shared,0,SEEK_CUR)==size);CHECK(close(shared)==0);
  CHECK(unlink(path)==0);CHECK(fstat(fd,&st)==0&&st.st_nlink==0&&st.st_size==size);CHECK(close(alias)==0);
  CHECK(pread(fd,&byte,1,size-1)==1&&byte==expected);CHECK(close(fd)==0);CHECK(mapping[8191]==expected);
  mapping[0]=expected;CHECK(mapping[0]==expected);CHECK(munmap(mapping,8192)==0);
  printf("%u,%u,0,%u,%lld,0,%u,%lld,0,%u\n",index,checks,seek_checks,(long long)size,expected,(long long)size,expected);
 }
 for(unsigned i=0;i<3;i++)if(unlink(nodes[i]))return 3;
 return 0;
}
