// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 role) {
 unsigned char value=0;if(read_kernel(&value,1,(void *)address))storage.control[0]++;U64 base=(role==0 || role==2)?storage.frame[2]:storage.frame[1];U64 index=address-base,n=storage.control[1]++;
 if(role>3 || index>=INPUT_BYTES)storage.control[0]++;
 if(n<TRACE_EVENTS)storage.trace[n]=(role<<32)|(index<<8)|value;else storage.control[0]++;
 storage.control[2]++;return value;
}
__attribute__((noinline)) U64 probe_call(U64 kind,U64 a,U64 b,U64 count) {
 U64 n=storage.call_count++;U64 x=a-(kind?storage.frame[1]:storage.frame[2]),y=kind?b-storage.frame[2]:0;
 if(kind>1 || x>=INPUT_BYTES || y>=INPUT_BYTES)storage.control[0]++;
 if(n<TRACE_CALLS){storage.call_trace[n][0]=kind;storage.call_trace[n][1]=x;storage.call_trace[n][2]=y;storage.call_trace[n][3]=count;}else storage.control[0]++;
 return 1;
}
char option_license[] __attribute__((section("license")))="GPL";
