// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((always_inline)) inline void event(U64 offset,U64 width,U64 pointer,U64 value,U64 write) {
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=(width<<1)|(pointer?512:0)|(write?256:0);storage.trace[n][2]=value;}
 else storage.control[0]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,value=0;
 asm volatile("" : "+r"(offset));
 if(width==1 && offset<INPUT_BYTES)value=storage.input[offset];
 else if(width==8 && offset<=INPUT_BYTES-8) {
  #pragma unroll
  for(unsigned i=0;i<8;i++)value|=(U64)storage.input[offset+i]<<(i*8);
 }else storage.control[0]++;
 event(offset,width,pointer,value,0);return value;
}
__attribute__((noinline)) void probe_write(U64 address,U64 value,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE;
 if(width==1 && offset==CURSOR+18)storage.input[CURSOR+18]=value;
 else if(width==8 && offset==CURSOR+8)__builtin_memcpy(storage.input+CURSOR+8,&value,8);
 else if(width==8 && offset==CURSOR+24)__builtin_memcpy(storage.input+CURSOR+24,&value,8);
 else storage.control[0]++;
 event(offset,width,pointer,value,1);
}
char next_entry_license[] __attribute__((section("license")))="GPL";
