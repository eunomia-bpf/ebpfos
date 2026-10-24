// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"full device case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
static int zero(const unsigned char *p,unsigned size) { for(unsigned i=0;i<size;i++)if(p[i])return 0;return 1; }
int main(void) {
 const char *node="/tmp/rt-full-node";if(mknod(node,S_IFCHR|0600,makedev(1,7)))return 2;
 puts("case,checks,errors,write_errno,pwrite_errno,writev_errno,closed_errno,private_byte,shared_byte");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;int full=open(node,O_RDWR|O_CLOEXEC);CHECK(full>=0);unsigned char data[4096];memset(data,0x5a,sizeof(data));
  errno=0;ssize_t rc=write(full,data,7);int write_error=errno;CHECK(rc==-1&&write_error==ENOSPC);
  CHECK(lseek(full,17,SEEK_SET)==0);errno=0;rc=pwrite(full,data,9,31);int pwrite_error=errno;CHECK(rc==-1&&pwrite_error==ENOSPC);
  struct iovec parts[2]={{data,7},{data+7,9}};errno=0;rc=writev(full,parts,2);int vector_error=errno;CHECK(rc==-1&&vector_error==ENOSPC);
  CHECK(lseek(full,0,SEEK_CUR)==0);CHECK(read(full,data,sizeof(data))==sizeof(data)&&zero(data,sizeof(data)));
  CHECK(close(full)==0);errno=0;rc=write(full,data,1);int closed_error=errno;CHECK(rc==-1&&closed_error==EBADF);
  int fd=open("/dev/zero",O_RDWR|O_CLOEXEC);CHECK(fd>=0);
  unsigned char *private=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);CHECK(private!=MAP_FAILED);
  unsigned char *shared=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);CHECK(shared!=MAP_FAILED);
  CHECK(zero(private,8192)&&zero(shared,8192));private[0]=11;shared[0]=22;
  pid_t child=fork();CHECK(child>=0);
  if(!child){if(private[0]!=11||shared[0]!=22)_exit(3);private[0]=99;shared[0]=71+index;_exit(0);}
  int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(private[0]==11&&shared[0]==71+index);CHECK(close(fd)==0);
  CHECK(mprotect(private+4096,4096,PROT_READ)==0);CHECK(private[4096]==0&&shared[4096]==0);
  CHECK(munmap(private,8192)==0);CHECK(munmap(shared,8192)==0);
  printf("%u,%u,0,%d,%d,%d,%d,11,%u\n",index,checks,write_error,pwrite_error,vector_error,closed_error,71+index);
 }
 if(unlink(node))return 4;
 return 0;
}
