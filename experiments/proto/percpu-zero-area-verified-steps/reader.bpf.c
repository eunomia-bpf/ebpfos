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
 if(offset<=sizeof(storage.input)-8 && !(offset&7) && width==8 && !pointer)
  value=storage.input[offset/4]|((U64)storage.input[offset/4+1]<<32);
 else storage.control[0]++;
 event(offset,width<<1,value);return value;
}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value) {
 U64 offset=address-ADDRESS_BASE;
 if(width==8 && (offset==OFF_OFFSET || offset==BITS_OFFSET)) {
  storage.input[offset/4]=value;storage.input[offset/4+1]=value>>32;
 }else storage.control[0]++;
 event(offset,(width<<1)|256,value);
}
char zero_area_license[] __attribute__((section("license")))="GPL";
