// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { perror("mapping accounting");fprintf(stderr,"case %u check %u\n",index,checks);return 1; } } while (0)
static long pages(void) {
 int fd=open("/proc/self/statm",O_RDONLY|O_CLOEXEC);if(fd<0)return -1;char line[256];ssize_t got=read(fd,line,sizeof(line)-1);int error=close(fd);if(got<=0||error)return -1;line[got]=0;long size=-1;return sscanf(line,"%ld",&size)==1?size:-1;
}
int main(void) {
 puts("case,checks,errors,mapped_pages,hole_pages,restored_pages,shared_byte,private_byte,unlinked");
 if(pages()<0||pages()<0)return 2;
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *path="/tmp/rt-mapping-accounting";int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);CHECK(ftruncate(fd,8192)==0);int alias=dup(fd);CHECK(alias>=0);
  long before=pages();CHECK(before>0);unsigned char *shared=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);CHECK(shared!=MAP_FAILED);
  unsigned char *private=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE,alias,0);CHECK(private!=MAP_FAILED);
  unsigned char *anonymous=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(anonymous!=MAP_FAILED);
  CHECK(pages()-before==7);CHECK(shared[0]==0&&private[0]==0&&anonymous[0]==0);
  shared[0]=index+1;CHECK(private[0]==index+1);private[0]=index+2;CHECK(shared[0]==index+1&&private[0]==index+2);
  unsigned char byte=0;CHECK(pread(alias,&byte,1,0)==1&&byte==index+1);
  CHECK(mprotect(shared,8192,PROT_READ)==0);CHECK(shared[0]==index+1);CHECK(mprotect(shared,8192,PROT_READ|PROT_WRITE)==0);
  CHECK(mprotect(private+4096,4096,PROT_READ)==0);CHECK(private[4096]==0);CHECK(mprotect(private+4096,4096,PROT_READ|PROT_WRITE)==0);
  anonymous[0]=index+3;anonymous[8192]=index+4;CHECK(pages()-before==7);CHECK(munmap(anonymous+4096,4096)==0);CHECK(pages()-before==6);
  CHECK(anonymous[0]==index+3&&anonymous[8192]==index+4);CHECK(unlink(path)==0);struct stat st;CHECK(fstat(fd,&st)==0&&st.st_nlink==0&&st.st_size==8192);
  CHECK(munmap(anonymous,4096)==0);CHECK(munmap(anonymous+8192,4096)==0);CHECK(pages()-before==4);
  CHECK(munmap(shared,8192)==0);CHECK(private[0]==index+2);CHECK(munmap(private,8192)==0);CHECK(pages()==before);
  CHECK(close(alias)==0);CHECK(close(fd)==0);printf("%u,%u,0,7,6,0,%u,%u,0\n",index,checks,index+1,index+2);
 }
 return 0;
}
