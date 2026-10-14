// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 flags){U64 wide=address-ADDRESS_BASE,v=0;unsigned off=(unsigned)wide,width=(flags&255)/2;if(wide==off && off<=INPUT_BYTES-8 && width<=8){
#pragma unroll
for(unsigned i=0;i<8;i++)if(i<width)v|=(U64)storage.input[off+i]<<(i*8);
}else storage.control[0]++;event(&storage,wide,flags,v);return v;}
__attribute__((noinline)) void probe_write(U64 address,U64 flags,U64 value){U64 wide=address-ADDRESS_BASE;unsigned off=(unsigned)wide,width=(flags&255)/2;if(wide==off && off<=INPUT_BYTES-8 && width<=8){
#pragma unroll
for(unsigned i=0;i<8;i++)if(i<width)storage.input[off+i]=value>>(i*8);
}else storage.control[0]++;event(&storage,wide,flags,value);}
__attribute__((noinline)) void probe_clear(U64 address){U64 wide=address-ADDRESS_BASE;unsigned off=(unsigned)wide;if(wide==off && off<=INPUT_BYTES-9){
#pragma unroll
for(unsigned i=0;i<9;i++)storage.input[off+i]=0;
}else storage.control[0]++;event(&storage,wide,CLEAR_FLAG|256,0);}
__attribute__((noinline)) void probe_stack_event(void){event(&storage,0,256|512|16,OPAQUE_STACK);}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,phase,0,0);}
char acpi_name_license[] __attribute__((section("license")))="GPL";
