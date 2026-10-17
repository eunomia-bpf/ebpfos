// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdio.h>
#include <errno.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
int main(void){
 puts("interface,clock,result,errno,changed");
 for(unsigned i=0;i<2;++i){int clock=i?CLOCK_MONOTONIC_RAW:CLOCK_MONOTONIC;
  struct timespec t={-1,-1};errno=0;long r=syscall(SYS_clock_gettime,clock,&t);int e=errno;
  printf("syscall,%d,%ld,%d,%d\n",clock,r,e,t.tv_sec!=-1||t.tv_nsec!=-1);
  t=(struct timespec){-1,-1};errno=0;r=clock_gettime(clock,&t);e=errno;
  printf("libc,%d,%ld,%d,%d\n",clock,r,e,t.tv_sec!=-1||t.tv_nsec!=-1);
 }
 return 0;
}
