// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
int main(void)
{
 const uint64_t high=0xfeedULL<<32;
 uint64_t arguments[]={0,1,2,3,5,6,7,UINT32_MAX,4,8,0x40000001,INT_MAX,high,high|1,high|UINT32_MAX,high|6};
 puts("case,variant,argument,policy,minimum,minimum_errno,maximum,maximum_errno");
 for(unsigned i=0;i<128;i++){
  unsigned variant=i%16;uint64_t argument=arguments[variant];int policy=(int)(uint32_t)argument;
  int valid=policy==0||policy==1||policy==2||policy==3||policy==5||policy==6||policy==7;
  long expected_min=!valid?-1:policy==1||policy==2?1:0,expected_max=!valid?-1:policy==1||policy==2?99:0;int error=valid?0:EINVAL;
  errno=0;long minimum=syscall(SYS_sched_get_priority_min,argument);int minimum_errno=errno;
  errno=0;long maximum=syscall(SYS_sched_get_priority_max,argument);int maximum_errno=errno;
  if(minimum!=expected_min||maximum!=expected_max||minimum_errno!=error||maximum_errno!=error){fprintf(stderr,"priority case %u policy %d min %ld/%d max %ld/%d\n",i,policy,minimum,minimum_errno,maximum,maximum_errno);return 1;}
  printf("%u,%u,%llu,%d,%ld,%d,%ld,%d\n",i,variant,(unsigned long long)argument,policy,minimum,minimum_errno,maximum,maximum_errno);
 }
 return 0;
}
