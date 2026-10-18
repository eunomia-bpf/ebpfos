// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/resource.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdint.h>
int main(void){
 uint64_t before[2]={0,0};volatile uint64_t busy=0;
 for(unsigned i=0;i<100000;i++){
  for(unsigned j=0;j<64;j++)busy+=j;
  struct rusage r;if(syscall(SYS_getrusage,RUSAGE_SELF,&r))return 1;
  if(r.ru_utime.tv_sec<0||r.ru_stime.tv_sec<0||r.ru_utime.tv_usec<0||r.ru_stime.tv_usec<0||r.ru_utime.tv_usec>=1000000||r.ru_stime.tv_usec>=1000000)return 2;
  uint64_t now[2]={(uint64_t)r.ru_utime.tv_sec*1000000+r.ru_utime.tv_usec,(uint64_t)r.ru_stime.tv_sec*1000000+r.ru_stime.tv_usec};
  if(now[0]<before[0]||now[1]<before[1])return 3;before[0]=now[0];before[1]=now[1];
 }
 return busy==UINT64_C(201600000)?0:4;
}
