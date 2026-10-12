// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 value=0;long rc;
 if(width==4)rc=read_kernel(&value,4,(void *)address);
 else if(width==8)rc=read_kernel(&value,8,(void *)address);
 else rc=-1;
 if(rc)storage.control[0]++;
 U64 count=storage.control[1]++;
 if(count<TRACE_EVENTS) {
  storage.trace[count][0]=address-storage.frame[0];
  storage.trace[count][1]=width|(pointer<<8);
  storage.trace[count][2]=pointer && value?value-storage.frame[0]:value;
 }
 return value;
}
char lookup_license[] __attribute__((section("license")))="GPL";
