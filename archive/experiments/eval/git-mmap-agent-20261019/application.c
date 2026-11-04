#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static unsigned present(void *pointer){
    int fd=open("/proc/self/pagemap",O_RDONLY);if(fd<0)exit(3);
    uint64_t words[16];off_t offset=(uintptr_t)pointer/4096*8;
    if(pread(fd,words,sizeof(words),offset)!=sizeof(words))exit(4);close(fd);
    unsigned n=0;for(unsigned i=0;i<16;i++)n+=words[i]>>63;return n;
}
int main(void){
    int fd=open("/mapping-data",O_RDONLY);if(fd<0)return 5;
    void *p=mmap(0,65536,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 6;
    unsigned resident=present(p);if(munmap(p,65536))return 7;
    uint64_t sum=0,start=now();
    for(unsigned i=0;i<256;i++){
        volatile unsigned char *q=mmap(0,65536,PROT_READ,MAP_PRIVATE,fd,0);
        if(q==MAP_FAILED)return 8;
        for(unsigned page=0;page<16;page++)sum+=q[page*4096];
        if(munmap((void*)q,65536))return 9;
    }
    uint64_t elapsed=now()-start;close(fd);
    if(sum!=256*16*65)return 10;
    printf("MAPPING 256 %llu %llu %u\n",(unsigned long long)elapsed,(unsigned long long)sum,resident);
}
