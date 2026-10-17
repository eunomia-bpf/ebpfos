// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer,U64 is_volatile) {
 U64 value=0;
 if(width==4){if(read_kernel(&value,4,(void *)address))storage.control[0]++;}
 else if(width==8){if(read_kernel(&value,8,(void *)address))storage.control[0]++;}
 else storage.control[0]++;
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS) {
  storage.trace[n][0]=address-storage.frame[0];
  storage.trace[n][1]=width|(pointer?256:0)|(is_volatile?512:0);
  storage.trace[n][2]=pointer && value?value-storage.frame[0]:value;
  storage.trace[n][3]=0;
 }else storage.control[0]++;
 return value;
}
char lookup_license[] __attribute__((section("license")))="GPL";
