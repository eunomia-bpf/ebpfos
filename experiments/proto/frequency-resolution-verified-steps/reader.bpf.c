// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){
 U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){
 U64 off=address-ADDRESS_BASE,value=0;
 if(width==1 && off<sizeof(storage.input))value=((unsigned char *)storage.input)[off];
 else if((width==4 || width==8) && off<=sizeof(storage.input)-8 && !(off&3)){
  value=storage.input[off/4];if(width==8)value|=(U64)storage.input[off/4+1]<<32;
 }else storage.control[0]++;
 event(off,(width<<1)|(pointer<<9),value);return value;
}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer){
 U64 off=address-ADDRESS_BASE;
 if(!pointer && width==4 && (off==POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET || off==POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET))storage.input[off/4]=value;
 else storage.control[0]++;
 storage.control[2]++;event(off,(width<<1)|256|(pointer<<9),value);
}
char resolution_license[] __attribute__((section("license")))="GPL";
