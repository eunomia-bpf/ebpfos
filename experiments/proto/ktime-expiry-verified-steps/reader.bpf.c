// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) void probe_event(U64 offset,U64 flags,U64 value) {
 U64 count=storage.control[13]++;
 if(count<TRACE_EVENTS){storage.trace[count][0]=offset;storage.trace[count][1]=flags;storage.trace[count][2]=value;}else storage.control[12]++;
}
__attribute__((noinline)) U64 probe_read(U64 offset,U64 width) {
 U64 value=0;writer_before(&storage,offset,width);
 if(offset>sizeof(storage.input)-8)storage.control[12]++;
 else if(width==4){if(read_kernel(&value,4,(void *)(storage.frame[3]+offset)))storage.control[12]++;}
 else if(width==8){if(read_kernel(&value,8,(void *)(storage.frame[3]+offset)))storage.control[12]++;}
 else storage.control[12]++;
 probe_event(offset,width<<1,value);return value;
}
char expiry_license[] __attribute__((section("license")))="GPL";
