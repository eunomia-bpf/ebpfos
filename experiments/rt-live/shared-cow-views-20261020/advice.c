// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>
int main(void)
{
 int fd=open("/tmp/advice-check",O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);
 if(fd<0||ftruncate(fd,16384))return 1;
 uint64_t *p=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,4096);
 if(p==MAP_FAILED)return 2;
 *p=42;errno=0;int rc=madvise(p,4096,MADV_DONTNEED),error=errno;
 printf("result,errno,after\n%d,%d,%llu\n",rc,error,(unsigned long long)*p);
 if(munmap(p,4096)||close(fd)||unlink("/tmp/advice-check"))return 3;
 return 0;
}
