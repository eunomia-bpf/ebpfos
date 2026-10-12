// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 offset,U64 flags,U64 value) {
 U64 n=storage.control[0]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[1]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,value=0;
 if(offset<=sizeof(storage.input)-8 && !(offset&3) && (width==4 || width==8)) {
  value=storage.input[offset/4];if(width==8)value|=(U64)storage.input[offset/4+1]<<32;
 }else storage.control[1]++;
 event(offset,(width<<1)|(pointer?512:0),value);return value;
}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value) {
 U64 offset=address-ADDRESS_BASE,relative=offset-MD_OFFSET;
 // Keep the checked displacement as the diagnostic store's operand.
 // The empty compiler barrier is an identity; every bound stays visible.
 asm volatile("" : "+r"(relative));
 if(width==4 && relative<32 && !(relative&3))storage.input[MD_OFFSET/4+relative/4]=(U32)value;
 else storage.control[1]++;
 event(offset,(width<<1)|256,value);
}
char hint_license[] __attribute__((section("license")))="GPL";
