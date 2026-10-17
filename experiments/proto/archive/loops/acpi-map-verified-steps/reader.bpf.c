// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer,U64 isvolatile) {
 U64 offset=address-ADDRESS_BASE,value=0;
 asm volatile("" : "+r"(offset));
 if(width==1 && offset<INPUT_BYTES)value=storage.input[offset];
 else if((width==4 || width==8) && offset<=INPUT_BYTES-8) {
  #pragma unroll
  for(unsigned i=0;i<8;i++)if(i<width)value|=(U64)storage.input[offset+i]<<(i*8);
 }else storage.control[0]++;
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=(width<<1)|(pointer?512:0)|(isvolatile?1024:0);storage.trace[n][2]=value;}
 else storage.control[0]++;
 return value;
}
char acpi_map_license[] __attribute__((section("license")))="GPL";
