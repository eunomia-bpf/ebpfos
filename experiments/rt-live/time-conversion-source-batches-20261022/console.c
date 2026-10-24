// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/times.h>
#include <time.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if(!(x)) {fprintf(stderr,"time conversion case %u check %u errno %d\n",index,checks,errno);return 1;} } while(0)
static int valid(struct timespec t) {return t.tv_sec>0&&t.tv_nsec>=0&&t.tv_nsec<1000000000;}
static int ordered(struct timespec a,struct timespec b) {return a.tv_sec<b.tv_sec||(a.tv_sec==b.tv_sec&&a.tv_nsec<=b.tv_nsec);}
static int between(struct timespec a,struct timespec t,struct timespec b) {a.tv_sec--;b.tv_sec++;return valid(t)&&ordered(a,t)&&ordered(t,b);}
int main(void) {
 puts("case,checks,errors,timestamp_bounds,ctime_order,mtime_order,interval_bounds,guarded_copy,held_bytes");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;struct timespec before,after,interval;const char *path="/tmp/rt-time-conversion";CHECK(clock_gettime(CLOCK_REALTIME,&before)==0);
  int file=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(file>=0);struct stat first,second;CHECK(fstat(file,&first)==0);CHECK(valid(first.st_ctim)&&valid(first.st_mtim));
  CHECK(clock_gettime(CLOCK_REALTIME,&after)==0);CHECK(between(before,first.st_ctim,after)&&between(before,first.st_mtim,after));
  unsigned char byte=index+1,observed=0;CHECK(write(file,&byte,1)==1);CHECK(fstat(file,&second)==0&&second.st_size==1);CHECK(ordered(first.st_ctim,second.st_ctim)&&ordered(first.st_mtim,second.st_mtim));
  first=second;CHECK(fchmod(file,0640)==0);CHECK(fstat(file,&second)==0&&(second.st_mode&0777)==0640);CHECK(ordered(first.st_ctim,second.st_ctim));
  CHECK(syscall(SYS_sched_rr_get_interval,0,&interval)==0);CHECK(interval.tv_sec>=0&&interval.tv_sec<10&&interval.tv_nsec>=0&&interval.tv_nsec<1000000000);
  struct {uint64_t first;struct timespec value;uint64_t last;} guarded={.first=0x1122334455667788ULL,.last=0x8877665544332211ULL};
  CHECK(syscall(SYS_clock_gettime,CLOCK_REALTIME,&guarded.value)==0);CHECK(guarded.first==0x1122334455667788ULL&&guarded.last==0x8877665544332211ULL&&valid(guarded.value));
  errno=0;CHECK(syscall(SYS_sched_rr_get_interval,0,(void*)1)==-1&&errno==EFAULT);
  struct tms ticks;CHECK(times(&ticks)!=(clock_t)-1);CHECK(ticks.tms_utime>=0&&ticks.tms_stime>=0&&ticks.tms_cutime>=0&&ticks.tms_cstime>=0);
  CHECK(unlink(path)==0);CHECK(fstat(file,&first)==0&&first.st_nlink==0&&first.st_size==1);CHECK(ordered(second.st_ctim,first.st_ctim));CHECK(pread(file,&observed,1,0)==1&&observed==byte);
  CHECK(clock_gettime(CLOCK_REALTIME,&after)==0);CHECK(between(before,first.st_ctim,after)&&between(before,first.st_mtim,after));CHECK(close(file)==0);
  printf("%u,%u,0,1,1,1,1,1,1\n",index,checks);
 }
 return 0;
}
