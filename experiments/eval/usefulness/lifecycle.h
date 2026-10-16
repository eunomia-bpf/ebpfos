// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <unistd.h>
#include <errno.h>
enum ev_lifecycle_phase {EV_LC_WARM,EV_LC_PRESSURE,EV_LC_AFTER_CODE_ACTION,EV_LC_SOURCE_REPAIR,EV_LC_RECOVERED,EV_LC_CLEANUP};
struct ev_lifecycle_sample {
 uint32_t phase;
 int32_t arena_before,arena_now,total_before,total_now,probe_errno,repair_errno,data_ok,remaining;
 uint64_t original_limit,current_limit,operation_ns;
};
static inline int ev_lifecycle_transfer(int fd,void *data,size_t size,int writing) {
 char *p=(char *)data;
 while(size){ssize_t n=writing?write(fd,p,size):read(fd,p,size);
  if(n<0&&errno==EINTR)continue;
  if(n<=0)return -1;
  p+=n;size-=(size_t)n;}
 return 0;
}
