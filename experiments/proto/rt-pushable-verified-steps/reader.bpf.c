// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 offset,U64 flags,U64 value) {
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=flags;storage.trace[n][2]=value;}
 else storage.control[0]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,value=0;
 if(width==1 && offset<sizeof(storage.input))value=((unsigned char *)storage.input)[offset];
 else if(offset<=sizeof(storage.input)-8 && !(offset&3) && (width==4 || width==8)) {
  value=storage.input[offset/4];if(width==8)value|=(U64)storage.input[offset/4+1]<<32;
 }else storage.control[0]++;
 event(offset,(width<<1)|(pointer<<9),value);return value;
}
__attribute__((noinline)) void observed_trap(void) {storage.control[2]++;}
char rt_pushable_license[] __attribute__((section("license")))="GPL";
