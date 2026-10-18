// SPDX-License-Identifier: GPL-2.0-only
// Workload fixture for the shared named interface, not a publication controller.
#include <sys/mman.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <cstring>
#include <cstdint>
#include <time.h>
#include <sched.h>
static int failures=0,checks=0;
static void check(const char *name,long got,long expected){++checks;printf("%s,%ld,%ld,%d\n",name,got,expected,got==expected);failures+=got!=expected;}
int main(int argc,char **argv){
 if(argc!=5)return 2;int group=atoi(argv[1]),phase=atoi(argv[2]),native=atoi(argv[3]),eager=atoi(argv[4]);
 int fd=open("/tmp/named-shared",O_CREAT|O_RDWR,0600);if(fd<0)return 3;
 flock(fd,LOCK_EX);if(ftruncate(fd,16384)){return 4;}flock(fd,LOCK_UN);
 int alias=fcntl(fd,F_DUPFD_CLOEXEC,128);check("alias-open",alias>=128,1);struct stat a{},b{};fstat(fd,&a);fstat(alias,&b);check("alias-inode",a.st_ino==b.st_ino,1);
 auto *view=(unsigned char*)mmap(nullptr,16384,PROT_READ,MAP_SHARED|(native&&eager?MAP_POPULATE:0),fd,0);check("mapping",view!=MAP_FAILED,1);if(view==MAP_FAILED)return 5;
 int pagemap=open("/proc/self/pagemap",O_RDONLY);unsigned present=0;
 for(unsigned page=0;page<4;++page){uint64_t pte=0;if(pread(pagemap,&pte,8,((uintptr_t(view)>>12)+page)*8)!=8)return 6;present+=pte>>63;}
 check("initial-ptes",present,eager?4:0);close(pagemap);
 // A common inode is used by both groups; independent byte ownership makes
 // representation/lifetime obligations explicit. flock is the common lock.
 for(int round=0;round<16;++round){
  flock(fd,LOCK_EX);unsigned char value=phase*32+group*16+round;
  check("write-alias",pwrite(alias,&value,1,group*64+round),1);
  check("mapped-alias",view[group*64+round],value);
  unsigned char readback=0;check("read-original",pread(fd,&readback,1,group*64+round),1);check("shared-byte",readback,value);flock(fd,LOCK_UN);
 }
 int control=open("/tmp/named-control",O_CREAT|O_RDWR,0600);char ready=1;off_t offset=phase*4+group;check("barrier-publish",pwrite(control,&ready,1,offset),1);
 timespec start{},now{};clock_gettime(CLOCK_MONOTONIC,&start);char peer=0;
 do{pread(control,&peer,1,phase*4+1-group);clock_gettime(CLOCK_MONOTONIC,&now);if(now.tv_sec-start.tv_sec>30)return 7;usleep(1000);}while(!peer);
 check("peer-concurrent",peer,1);
 for(int round=0;round<16;++round)check("peer-shared-byte",view[(1-group)*64+round],phase*32+(1-group)*16+round);
 check("barrier-finish",pwrite(control,&ready,1,phase*4+2+group),1);
 peer=0;do{pread(control,&peer,1,phase*4+3-group);clock_gettime(CLOCK_MONOTONIC,&now);if(now.tv_sec-start.tv_sec>30)return 8;usleep(1000);}while(!peer);
 check("priority-max",syscall(SYS_sched_get_priority_max,SCHED_FIFO),99);
 check("priority-min",syscall(SYS_sched_get_priority_min,SCHED_FIFO),1);
 check("unmap",munmap(view,16384),0);check("close-alias",close(alias),0);check("close-original",close(fd),0);close(control);
 fprintf(stderr,"checks=%d failures=%d group=%d phase=%d\n",checks,failures,group,phase);return failures?1:0;
}
