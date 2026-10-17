// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-ADDRESS_BASE,value=0;writer_before(storage.input,storage.control,off,width);
 if(off==TK_OFFSET && width==4)__builtin_memcpy(&value,storage.input+TK_OFFSET,4);
 else if(off==TK_OFFSET+TK_POINTER_OFFSET && width==8)__builtin_memcpy(&value,storage.input+TK_OFFSET+TK_POINTER_OFFSET,8);
 else if(off==CLOCK0_OFFSET+CLOCK_FLAGS_OFFSET && width==8)__builtin_memcpy(&value,storage.input+CLOCK0_OFFSET+CLOCK_FLAGS_OFFSET,8);
 else if(off==CLOCK1_OFFSET+CLOCK_FLAGS_OFFSET && width==8)__builtin_memcpy(&value,storage.input+CLOCK1_OFFSET+CLOCK_FLAGS_OFFSET,8);
 else storage.control[9]++;
 U64 count=storage.control[10]++;if(count<TRACE_EVENTS){storage.trace[count][0]=off;storage.trace[count][1]=(width<<1)|(pointer?512:0);storage.trace[count][2]=value;}else storage.control[9]++;
 return value;
}
char hres_license[] __attribute__((section("license")))="GPL";
