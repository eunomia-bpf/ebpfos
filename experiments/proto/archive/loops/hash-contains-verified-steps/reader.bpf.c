// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 value=0;
 if(width!=8 || read_kernel(&value,8,(void *)address))storage.control[0]++;
 U64 count=storage.control[1]++;
 if(count<TRACE_EVENTS) {
  storage.trace[count][0]=address-storage.frame[0];storage.trace[count][1]=pointer;
  storage.trace[count][2]=pointer && value ? value-storage.frame[0] : value;
 } else storage.control[0]++;
 return value;
}
char contains_license[] __attribute__((section("license")))="GPL";
