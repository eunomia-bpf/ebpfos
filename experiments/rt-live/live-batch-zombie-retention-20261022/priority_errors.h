// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_PRIORITY_ERRORS_H
#define RT_PRIORITY_ERRORS_H
#include <errno.h>
#include <limits.h>
#include <sched.h>
#include <sys/syscall.h>
#include <unistd.h>
#ifndef SCHED_EXT
#define SCHED_EXT 7
#endif
/* One policy per completed round; both entry methods must preserve errno on
 * success and report EINVAL for unsupported policies, including signed limits. */
static unsigned priority_errors(struct shared *s,unsigned slot,unsigned index)
{
 static const int policies[]={SCHED_OTHER,SCHED_FIFO,SCHED_RR,SCHED_BATCH,
  SCHED_IDLE,SCHED_DEADLINE,SCHED_EXT,4,-1,INT_MIN,INT_MAX,
  SCHED_OTHER|SCHED_RESET_ON_FORK,SCHED_FIFO|SCHED_RESET_ON_FORK,SCHED_RR|SCHED_RESET_ON_FORK};
 int policy=policies[index%14],minimum=-1,maximum=-1;unsigned checks=0;
 switch(policy){case SCHED_FIFO:case SCHED_RR:minimum=1;maximum=99;break;
  case SCHED_OTHER:case SCHED_BATCH:case SCHED_IDLE:case SCHED_DEADLINE:case SCHED_EXT:minimum=maximum=0;break;}
 errno=E2BIG;CHECK(syscall(SYS_sched_get_priority_min,policy)==minimum);CHECK(errno==(minimum<0?EINVAL:E2BIG));
 errno=E2BIG;CHECK(sched_get_priority_min(policy)==minimum);CHECK(errno==(minimum<0?EINVAL:E2BIG));
 errno=E2BIG;CHECK(syscall(SYS_sched_get_priority_max,policy)==maximum);CHECK(errno==(maximum<0?EINVAL:E2BIG));
 errno=E2BIG;CHECK(sched_get_priority_max(policy)==maximum);CHECK(errno==(maximum<0?EINVAL:E2BIG));
 return checks;
}
#endif
