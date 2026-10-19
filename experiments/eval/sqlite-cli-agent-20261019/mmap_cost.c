#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
static unsigned long long now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(102);return (unsigned long long)t.tv_sec*1000000000+t.tv_nsec;}
int main(void){
 int fd=open("/shared.db",O_RDONLY);if(fd<0)return 103;
 unsigned sum=0;unsigned long long b=now();
 for(unsigned i=0;i<128;i++){
  volatile unsigned char *p=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
  if(p==MAP_FAILED)return 104;sum+=p[0];if(munmap((void*)p,4096))return 105;
 }
 unsigned long long e=now();close(fd);
 if(sum!=128*'S')return 106;
 printf("calls,elapsed_ns,checksum,clock\n128,%llu,%u,CLOCK_MONOTONIC\n",e-b,sum);
 return 0;
}
